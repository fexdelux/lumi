import logging
import os
import shutil
import subprocess
import time
from pathlib import Path
from threading import Event

from ui.providers.audio_selector import AudioSelector

from .process import SpeechCancelled, run_process
from .providers.base import SpeechError


logger = logging.getLogger(__name__)
A2DP_SINK = "0000110b-0000-1000-8000-00805f9b34fb"


class AudioPlayback:

    def __init__(self, selector=None):
        self.selector = selector or AudioSelector()

    def _bluetooth(self):
        try:
            return self.selector.config.load()["bluetooth"]
        except (OSError, ValueError) as exc:
            raise SpeechError(f"Configuracao de audio invalida: {exc}") from exc

    def _conventional_pcm(self):
        try:
            device = self.selector.resolve("output")
        except (OSError, ValueError) as exc:
            raise SpeechError(f"Configuracao de audio invalida: {exc}") from exc

        if device is None:
            raise SpeechError("Dispositivo de audio indisponivel")

        return device["pcm"]

    def resolve(self):
        bluetooth = self._bluetooth()
        if bluetooth["enabled"]:
            return bluetooth["pcm"]
        return self._conventional_pcm()

    @staticmethod
    def _probe(command, deadline, cancel, limit=2):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SpeechError("Tempo limite da saida Bluetooth excedido")
        try:
            return run_process(command, min(remaining, limit), cancel,
                               env={**os.environ, "LC_ALL": "C"})
        except (OSError, subprocess.SubprocessError) as exc:
            raise SpeechError(f"{command[0]} indisponivel: {exc}") from exc
        except SpeechCancelled:
            raise
        except SpeechError as exc:
            raise SpeechError(f"{command[0]}: {exc}") from exc

    def _bluetooth_state(self, bluetooth, deadline, cancel):
        address = bluetooth["address"].upper()
        info = self._probe(["bluetoothctl", "info", address], deadline, cancel)
        fields = {line.strip() for line in info.splitlines()}
        if not {"Paired: yes", "Trusted: yes"} <= fields:
            raise SpeechError("Caixa Bluetooth deve estar pareada e confiavel")

        if "Connected: yes" not in fields:
            return "caixa desconectada"

        paths = self._probe(["bluealsa-cli", "list-pcms"], deadline, cancel)
        endpoint = f"/dev_{address.replace(':', '_')}/a2dpsrc/sink"
        if not any(path.endswith(endpoint) for path in paths.splitlines()):
            return "perfil A2DP indisponivel"

        return None

    def _prepare_bluetooth(self, bluetooth, deadline, cancel, reconnect):
        pcms = self._probe(["aplay", "-L"], deadline, cancel)
        if bluetooth["pcm"] not in pcms.splitlines():
            raise SpeechError(f"PCM ALSA {bluetooth['pcm']} ausente em aplay -L")

        problem = self._bluetooth_state(bluetooth, deadline, cancel)
        attempts = bluetooth.get("reconnect_attempts", 2) if reconnect else 0
        for attempt in range(attempts):
            if problem is None or time.monotonic() >= deadline:
                break
            logger.info("Bluetooth: %s. Reconexao A2DP %d/%d",
                        problem, attempt + 1, attempts)
            try:
                self._probe(["bluetoothctl", "connect", bluetooth["address"].upper(),
                             A2DP_SINK], deadline, cancel, limit=5)
            except SpeechCancelled:
                raise
            except SpeechError as exc:
                logger.warning("Falha na reconexao Bluetooth: %s", exc)

            if cancel.wait(max(0, min(0.5, deadline - time.monotonic()))):
                raise SpeechCancelled("Operacao cancelada")
            problem = self._bluetooth_state(bluetooth, deadline, cancel)

        if problem is not None:
            raise SpeechError(f"Bluetooth: {problem}")

    def diagnose(self):
        """Check the configured route without connecting or playing audio."""
        bluetooth = self._bluetooth()
        if bluetooth["enabled"]:
            self._prepare_bluetooth(bluetooth, time.monotonic() + 6, Event(), False)
            return bluetooth["pcm"]
        if shutil.which("aplay") is None:
            raise SpeechError("ALSA aplay indisponivel")
        return self._conventional_pcm()

    def command(self, filename, pcm=None):
        filename = Path(filename)
        if not filename.is_file():
            raise SpeechError("Arquivo de audio inexistente")

        if shutil.which("aplay") is None:
            raise SpeechError("ALSA aplay indisponivel")

        return ["aplay", "-q", "-D", pcm or self.resolve(), str(filename)]

    def play(self, filename, timeout=120, cancel=None, *, reconnect=True):
        cancel = cancel if cancel is not None else Event()
        deadline = time.monotonic() + timeout
        bluetooth = self._bluetooth()

        if bluetooth["enabled"]:
            pcm = bluetooth["pcm"]
            try:
                self._prepare_bluetooth(bluetooth, min(deadline, time.monotonic() + 20),
                                        cancel, reconnect)
            except SpeechCancelled:
                raise
            except SpeechError as exc:
                logger.warning("Saida Bluetooth %s indisponivel: %s", pcm, exc)
                if not bluetooth.get("fallback_to_alsa", False):
                    raise
                pcm = self._conventional_pcm()
                logger.info("Usando fallback ALSA configurado: %s", pcm)
        else:
            pcm = self._conventional_pcm()

        tail = bluetooth.get("tail_ms", 300) / 1000 if (
            bluetooth["enabled"] and pcm == bluetooth["pcm"]
        ) else 0
        command = self.command(filename, pcm)
        if cancel.is_set():
            raise SpeechCancelled("Operacao cancelada")
        remaining = deadline - time.monotonic() - tail
        if remaining <= 0:
            raise SpeechError("Tempo limite da reproducao excedido")
        try:
            run_process(command, timeout=remaining, cancel=cancel)
        except SpeechCancelled:
            raise
        except (SpeechError, subprocess.SubprocessError, OSError) as exc:
            raise SpeechError(f"Falha na reproducao em {pcm}: {exc}") from exc
        finally:
            if tail:
                # Keep the caller's audio lock while the speaker drains its buffer.
                time.sleep(tail)
