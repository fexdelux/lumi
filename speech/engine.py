import subprocess
import tempfile
import wave
from pathlib import Path

from .providers.base import SpeechError


def synthesize(engine, text, output):

    if not isinstance(text, str) or not text.strip():
        raise SpeechError("Texto vazio ou invalido")

    if not engine.available():
        raise SpeechError(
            f"Motor indisponivel: {engine.name}"
        )

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix=".lumi-tts-",
        dir=output.parent
    ) as directory:

        temporary = Path(directory) / "speech.wav"

        try:
            subprocess.run(
                engine.command(temporary),
                input=text.strip() + "\n",
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=engine.timeout,
                check=True
            )

            with wave.open(str(temporary), "rb") as wav:

                if wav.getnframes() <= 0:
                    raise SpeechError("Audio vazio")

                if wav.getsampwidth() != 2:
                    raise SpeechError(
                        "Formato PCM invalido"
                    )

                result = {
                    "engine": engine.name,
                    "sample_rate": wav.getframerate(),
                    "channels": wav.getnchannels(),
                    "duration": (
                        wav.getnframes()
                        / wav.getframerate()
                    )
                }

            temporary.replace(output)

            return result

        except (
            subprocess.SubprocessError,
            OSError,
            wave.Error,
            EOFError
        ) as exc:
            raise SpeechError(
                f"{engine.name}: {exc}"
            ) from exc
