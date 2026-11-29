from time import monotonic


class ProcessingStatus:

    LABELS = {
        "stt_loading": "Preparando microfone...",
        "stt_recognized": "Interpretando voz...",
        "intent": "Interpretando solicitação...",
        "ollama": "Gerando resposta com IA...",
        "audio": "Preparando áudio...",
        "tts": "Sintetizando voz..."
    }

    def __init__(self):
        self.started_at = None
        self.stage = "intent"

    def start(self, stage="intent"):
        self.started_at = monotonic()
        self.stage = stage

    def update(self, stage):

        if stage not in self.LABELS:
            return

        if self.started_at is None:
            self.start(stage)
        else:
            self.stage = stage

    def reset(self):
        self.started_at = None
        self.stage = "intent"

    @property
    def elapsed(self):

        if self.started_at is None:
            return 0

        return max(
            0, int(monotonic() - self.started_at)
        )

    @property
    def formatted(self):

        hours, remainder = divmod(
            self.elapsed, 3600
        )

        minutes, seconds = divmod(
            remainder, 60
        )

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    @property
    def description(self):
        return self.LABELS[self.stage]

    def snapshot(self):
        return self.description, self.formatted
