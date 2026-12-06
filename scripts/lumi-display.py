#!/usr/bin/env python3

import os
import sqlite3
import sys
import signal

from datetime import datetime
from pathlib import Path
from queue import Queue, Empty
from time import monotonic

from ovos_bus_client import MessageBusClient
from ovos_bus_client.message import Message


HOME = Path.home()

sys.path.insert(0, str(HOME / "lumi"))
sys.path.insert(0, str(HOME / "LCD-show/lumi-lcd"))

from framebuffer import Framebuffer
from ui.controller import UIController, MIC_BUTTON
from ui.components import contains
from common.feedback import stt_feedback
from common.correlation import (
    new_request_id,
    request_context,
    request_id,
)
from ui.framebuffer_device import find_lcd
from ui.touch import TouchReader
from ui.wake_status import WakeStatus
from ui.providers.audio_monitor import AudioMonitor


VERSION = "0.5.0"


TTS_TIMEOUT = 240.0
ERROR_DURATION = 5.0
STATE_TIMEOUT = 160.0

def local_memory_profiles():
    candidate = os.environ.get("LUMI_MEMORY_DATABASE")
    if not candidate:
        return None
    from lumi_memory.profiles import Profiles
    from lumi_memory.storage import Storage

    try:
        path = Path(candidate).expanduser()
        if not path.is_absolute() or path.resolve().is_relative_to(HOME / "lumi"):
            raise ValueError("invalid database location")
        return Profiles(Storage(path))
    except (OSError, ValueError, RuntimeError, sqlite3.Error):
        print("LCD: memória local indisponível", flush=True)
        return None


events = Queue()
controller = UIController(memory_profiles=local_memory_profiles())

controller.skills.cache.notify = (
    lambda: events.put(("skills_updated",))
)
touch_reader = TouchReader(events)
audio_monitor = AudioMonitor(events)
bus = MessageBusClient()

def request_feedback(code, value):

    if bus.connected_event.is_set():

        bus.emit(Message(
            "lumi.tts.feedback",
            {"code": code},
            request_context(value, "lumi-display"),
        ))


def request_voice_test():

    if not bus.connected_event.is_set():
        from speech.providers.base import SpeechError
        raise SpeechError("MessageBus indisponivel")

    bus.emit(
        Message(
            "lumi.tts.test",
            {},
            {"source": "lumi-display"}
        )
    )


def request_wake_reload():
    if not bus.connected_event.is_set():
        return False
    bus.emit(Message(
        "lumi.wake.reload", {},
        request_context(new_request_id(), "lumi-display"),
    ))
    return True


controller.voice.request_test = request_voice_test
controller.stt.apply_wake = request_wake_reload



EVENTS = {
    "recognizer_loop:record_begin": "escutando",
    "recognizer_loop:record_end": "processando",
    "recognizer_loop:utterance": "intent_start",
    "lumi.processing.ollama": "ollama_start",
    "speak": "tts_pending",
    "recognizer_loop:audio_output_start": "audio_start",
    "recognizer_loop:audio_output_end": "aguardando",
    "ovos.utterance.handled": "handled",
    "lumi.display.error": "erro"
}


def create_handler(state):

    def handler(message):
        events.put(state)

    return handler


def handle_tts_state(message):

    state = message.data.get("state")

    if state in ("processing", "speaking", "idle"):
        events.put(("tts_state", state))


WAKE_EVENTS = (
    "lumi.wake.ready", "lumi.wake.paused", "lumi.wake.mode",
    "lumi.wake.state", "lumi.wake.detected", "lumi.wake.error",
)


def handle_stt_event(message):

    events.put((
        "stt_event",
        message.msg_type,
        request_id(message),
        message.data,
    ))


def seconds_until_next_minute():

    now = datetime.now()

    return max(
        0.05,
        60 - now.second - now.microsecond / 1000000
    )


def stop(*args):
    events.put("shutdown")


def main():

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    for event, state in EVENTS.items():
        bus.on(event, create_handler(state))

    bus.on("lumi.tts.state", handle_tts_state)

    for name in (
        "lumi.stt.state",
        "lumi.stt.error",
        "lumi.stt.completed",
        "lumi.tts.completed",
        "lumi.tts.error",
        "lumi.tts.cancelled",
        "lumi.tts.feedback.completed",
        "lumi.tts.feedback.error",
        "complete_intent_failure",
        *WAKE_EVENTS,
    ):
        bus.on(name, handle_stt_event)

    bus.run_in_thread()

    try:

        if not bus.connected_event.wait(timeout=10):
            print("ERRO: MessageBus indisponivel.")
            return 1

        print(
            f"LUMI Display v{VERSION} conectado.",
            flush=True
        )

        touch_reader.start()
        audio_monitor.start()

        with Framebuffer(find_lcd()) as fb:

            state = "aguardando"
            deadline = None
            last_frame = None
            tts_active = False
            voice_request = None
            feedback_request = None
            wake_status = WakeStatus()

            while True:

                now = monotonic()

                if deadline is not None and now >= deadline:
                    if voice_request is not None:
                        bus.emit(Message(
                            "lumi.stt.stop",
                            {},
                            request_context(
                                voice_request,
                                "lumi-display",
                            ),
                        ))
                        voice_request = None

                    feedback_request = None
                    state = "aguardando"
                    deadline = None
                    tts_active = False
                    controller.processing.reset()

                # Redesenha somente quando o estado
                # ou o minuto mudar.
                clock = datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                )

                system_active = (
                    state == "aguardando"
                    and controller.page == "system"
                    and not controller.pending_power
                )

                network_active = (
                    state == "aguardando"
                    and controller.page in (
                        "network",
                        "network_details"
                    )
                )

                weather_active = (
                    state == "aguardando"
                    and controller.page == "weather"
                )

                refresh = (
                    int(monotonic() / 3)
                    if system_active else None
                )

                if network_active:
                    refresh = int(monotonic() / 10)

                if weather_active:
                    refresh = int(monotonic() / 5)

                audio_test_active = (
                    state == "aguardando"
                    and controller.page in (
                        "audio_test_input",
                        "audio_test_output"
                    )
                )

                if audio_test_active:

                    test = controller.audio.audio_test

                    refresh = (
                        ("running", int(monotonic() * 4))
                        if test.busy
                        else ("finished", test.snapshot()["revision"])
                    )

                memory_active = state == "aguardando" and controller.page == "memory"
                if memory_active:
                    refresh = int(monotonic())

                if state == "processando":
                    refresh = controller.processing.snapshot()

                wake_remaining = wake_status.remaining(now)
                controller.wake_label = wake_status.label(now)
                wake_label = (
                    controller.wake_label
                    if state == "aguardando" and controller.page == "home" else None
                )

                frame = (
                    state,
                    clock,
                    controller.page,
                    refresh,
                    controller.revision,
                    wake_label,
                )

                if frame != last_frame:

                    controller.draw(fb, state)

                    if (
                        last_frame is None
                        or last_frame[0] != state
                    ):
                        print(f"LCD: {state}", flush=True)

                    last_frame = frame

                timeout = seconds_until_next_minute()

                if wake_label:
                    timeout = min(timeout, wake_remaining)

                if memory_active:
                    timeout = min(timeout, 1.0)

                if state == "processando":
                    timeout = min(timeout, 1.0)

                if weather_active:
                    timeout = min(
                        timeout,
                        5 - monotonic() % 5
                    )

                if network_active:
                    timeout = min(
                        timeout,
                        10 - monotonic() % 10
                    )

                if system_active:
                    timeout = min(
                        timeout,
                        3 - monotonic() % 3
                    )

                if (
                    audio_test_active
                    and refresh is not None
                    and refresh[0] == "running"
                ):
                    timeout = min(timeout, 0.25)

                if deadline is not None:
                    timeout = min(
                        timeout,
                        max(0, deadline - monotonic())
                    )

                try:
                    event = events.get(timeout=timeout)

                except Empty:
                    continue

                if (
                    isinstance(event, tuple)
                    and event[0] == "tts_state"
                ):

                    tts_state = event[1]

                    if state in ("erro", "nao_entendi"):
                        continue

                    if tts_state == "processing":

                        tts_active = True
                        event = "tts_synthesis"

                    elif tts_state == "speaking":

                        tts_active = True
                        event = "audio_start"

                    elif tts_state == "idle":

                        tts_active = False

                        if state in ("erro", "nao_entendi"):
                            continue

                        event = "aguardando"

                if isinstance(event, tuple):

                    if event[0] == "stt_event":

                        _, kind, value, data = event

                        if kind in WAKE_EVENTS:
                            wake_status.update(kind, value, data, monotonic())
                            if (
                                kind == "lumi.wake.detected"
                                and value is not None
                                and state == "aguardando"
                                and voice_request is None
                                and feedback_request is None
                                and not tts_active
                            ):
                                voice_request = value
                                state = "ativado"
                                deadline = monotonic() + STATE_TIMEOUT
                            continue

                        if kind == "complete_intent_failure":
                            if feedback_request is None and (
                                voice_request is None or value == voice_request
                            ):
                                voice_request = None
                                tts_active = False
                                controller.processing.reset()
                                state = "erro"
                                deadline = monotonic() + ERROR_DURATION
                            continue

                        if kind in (
                            "lumi.tts.feedback.completed",
                            "lumi.tts.feedback.error",
                        ):

                            if (
                                feedback_request is not None
                                and value == feedback_request
                            ):
                                feedback_request = None
                                deadline = monotonic() + 1

                            continue

                        if voice_request is None or value != voice_request:
                            continue

                        if kind == "lumi.stt.state":

                            phase = data.get("state")

                            if phase == "loading":
                                controller.processing.update("stt_loading")
                                if state != "ativado":
                                    state = "processando"

                            elif phase == "listening":
                                state = "escutando"

                            elif phase == "recognized":
                                controller.processing.update("stt_recognized")
                                state = "processando"

                            elif phase == "cancelled":
                                voice_request = None
                                controller.processing.reset()
                                state = "aguardando"
                                deadline = None

                        elif kind == "lumi.stt.completed":

                            controller.processing.update("intent")
                            state = "processando"

                        elif kind in (
                            "lumi.stt.error",
                            "lumi.tts.error",
                            "lumi.tts.cancelled",
                        ):

                            voice_request = None
                            tts_active = False
                            controller.processing.reset()

                            if kind == "lumi.stt.error":
                                feedback_request = new_request_id()

                                request_feedback(
                                    stt_feedback(
                                        str(data.get("error", ""))
                                    ),
                                    feedback_request,
                                )

                            state = (
                                "nao_entendi"
                                if kind == "lumi.stt.error"
                                and data.get("error") == "Transcricao vazia"
                                else "erro"
                            )

                            deadline = monotonic() + (
                                TTS_TIMEOUT
                                if feedback_request is not None
                                else ERROR_DURATION
                            )

                        elif kind == "lumi.tts.completed":

                            voice_request = None
                            tts_active = False
                            controller.processing.reset()

                            if data.get("status") == "completed":
                                state = "aguardando"
                                deadline = None
                            else:
                                state = "erro"
                                deadline = monotonic() + ERROR_DURATION

                        continue

                    if event[0] == "skills_updated":

                        controller.skills.updated()

                        if controller.page in controller.skills.PAGES:

                            controller.revision += 1

                        continue

                    if event[0] == "audio_changed":

                        audio = controller.audio

                        if controller.page in audio.selection.PAGES:

                            try:

                                audio.selection.refresh()

                            except (OSError, ValueError) as exc:

                                audio.message = "Falha ao atualizar dispositivos"

                                print(
                                    f"AUDIO: refresh error {exc}",
                                    flush=True
                                )

                        if controller.page in (
                            "audio",
                            "audio_output",
                            "audio_microphone",
                            "audio_select_input",
                            "audio_select_output"
                        ):

                            controller.revision += 1

                            print(
                                f"AUDIO: tela atualizada {controller.page}",
                                flush=True
                            )

                        continue

                    if event[0] == "touch":

                        _, x, y = event

                        if (
                            state == "aguardando"
                            and controller.page == "home"
                            and voice_request is None
                            and feedback_request is None
                            and not tts_active
                            and contains(MIC_BUTTON, x, y)
                        ):

                            if not bus.connected_event.is_set():
                                state = "erro"
                                deadline = monotonic() + ERROR_DURATION
                                continue

                            if not controller.stt_enabled():
                                feedback_request = new_request_id()
                                state = "erro"
                                deadline = monotonic() + TTS_TIMEOUT

                                request_feedback(
                                    "stt_disabled",
                                    feedback_request,
                                )
                                continue

                            voice_request = new_request_id()

                            controller.processing.start("stt_loading")
                            state = "processando"
                            deadline = monotonic() + 480

                            bus.emit(Message(
                                "lumi.stt.start",
                                {},
                                request_context(
                                    voice_request,
                                    "lumi-display",
                                ),
                            ))

                            continue

                        if controller.handle_touch(
                            x, y, state
                        ):

                            print(
                                f"UI: {controller.page}",
                                flush=True
                            )

                    continue

                if event == "shutdown":
                    break

                if feedback_request is not None:
                    continue

                if voice_request is not None and event in (
                    "handled", "aguardando"
                ):
                    continue

                if state in ("erro", "nao_entendi") and event in (
                    "audio_start", "aguardando", "handled",
                    "tts_pending", "tts_synthesis",
                ):
                    continue

                if event == "handled":
                    if tts_active or state in ("falando", "erro"):
                        continue

                    event = "aguardando"

                if event != "aguardando":
                    if controller.audio.audio_test.busy:
                        controller.audio.audio_test.cancel()

                if event == "intent_start":

                    controller.processing.start("intent")
                    state = "processando"
                    deadline = monotonic() + STATE_TIMEOUT

                elif event == "ollama_start":

                    controller.processing.update("ollama")
                    state = "processando"
                    deadline = monotonic() + STATE_TIMEOUT

                elif event == "audio_start":

                    state = "falando"
                    deadline = monotonic() + STATE_TIMEOUT

                elif event in ("tts_pending", "tts_synthesis"):

                    tts_active = True

                    controller.processing.update(
                        "tts" if event == "tts_synthesis" else "audio"
                    )

                    state = "processando"
                    deadline = monotonic() + TTS_TIMEOUT

                elif event == "erro":

                    tts_active = False
                    state = "erro"
                    deadline = monotonic() + ERROR_DURATION

                elif event == "aguardando":

                    controller.processing.reset()
                    state = "aguardando"
                    deadline = None

                else:

                    state = event
                    deadline = monotonic() + STATE_TIMEOUT

            fb.draw(controller.render("aguardando"))

    finally:

        controller.skills.cache.close()

        audio_monitor.stop()

        if audio_monitor.is_alive():
            audio_monitor.join(timeout=3)

        controller.audio.audio_test.close()

        touch_reader.stop()

        if touch_reader.is_alive():
            touch_reader.join(timeout=2)

        bus.close()

        print("LUMI Display encerrado.", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
