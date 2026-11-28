import os
from pathlib import Path

from .base import SpeechEngine


class PiperEngine(SpeechEngine):

    name = "piper"

    def __init__(
        self,
        model="pt_BR-faber-medium",
        length_scale=1.0,
        timeout=90,
        python=None,
        model_dir=None
    ):
        self.python = Path(
            python or
            Path.home() / ".venvs/lumi-tts/bin/python"
        )

        self.model_dir = Path(
            model_dir or
            Path.home() / "lumi/models/tts"
        )

        self.model = self.model_dir / f"{model}.onnx"
        self.config = Path(str(self.model) + ".json")

        self.length_scale = length_scale
        self.timeout = timeout

    def available(self):
        return (
            os.access(self.python, os.X_OK)
            and self.model.is_file()
            and self.config.is_file()
        )

    def command(self, output: Path):
        return [
            str(self.python),
            "-m", "piper",
            "-m", str(self.model),
            "-f", str(output),
            "--length-scale", str(self.length_scale)
        ]
