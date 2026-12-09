import os
import signal
import subprocess
import time

from .providers.base import SpeechError


class SpeechCancelled(SpeechError):
    pass


def run_process(command, timeout, cancel, text=None, *, env=None):

    if cancel.is_set():
        raise SpeechCancelled("Operacao cancelada")

    deadline = time.monotonic() + timeout

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE if text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        start_new_session=True
    )

    try:

        pending_input = text

        while True:

            if cancel.is_set():
                raise SpeechCancelled("Operacao cancelada")

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise SpeechError("Tempo limite excedido")

            try:

                stdout, stderr = process.communicate(
                    input=pending_input,
                    timeout=min(0.2, remaining)
                )

            except subprocess.TimeoutExpired:

                pending_input = None
                continue

            if cancel.is_set():
                raise SpeechCancelled("Operacao cancelada")

            if process.returncode != 0:
                raise SpeechError(
                    f"Processo falhou: {process.returncode}"
                )

            return stdout

    finally:

        if process.poll() is None:

            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:

                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

                process.communicate()
