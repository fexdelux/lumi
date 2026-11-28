from threading import Lock
from ovos_bus_client.message import Message
from time import monotonic

from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.skills.fallback import FallbackSkill

from .ollama_client import OllamaClient


class LumiFallbackSkill(FallbackSkill):

    @classproperty
    def runtime_requirements(cls):
        return RuntimeRequirements(
            internet_before_load=False,
            network_before_load=False,
            gui_before_load=False,
            requires_internet=False,
            requires_network=False,
            requires_gui=False,
            no_internet_fallback=True,
            no_network_fallback=True,
            no_gui_fallback=True
        )

    def initialize(self):
        self.client = OllamaClient()
        self.inference_lock = Lock()

        self.register_fallback(
            self.handle_fallback,
            priority=100
        )

        self.log.info("LUMI Fallback initialized")

    def can_answer(self, utterances, lang):
        return bool(
            utterances
            and (lang or "").lower().startswith("pt")
        )

    def handle_fallback(self, message):

        utterances = message.data.get("utterances", [])

        if not utterances:
            return False

        prompt = utterances[0].strip()

        if not prompt:
            return False

        if not self.inference_lock.acquire(blocking=False):
            self.speak(
                "Ainda estou processando outra pergunta."
            )
            return True

        started_at = monotonic()

        try:
            self.log.info("LUMI: Starting local inference")

            try:
                self.bus.emit(
                    Message("lumi.processing.ollama")
                )
            except Exception:
                self.log.warning("Processing notification failed")

            result = self.client.generate(prompt)

            elapsed = monotonic() - started_at

            self.log.info(
                f"LUMI inference completed: {elapsed:.2f}s"
            )

            self.log.info(
                f"Model: {result['model']} | "
                f"Tokens: {result['tokens']} | "
                f"Load: {result['load_seconds']:.2f}s | "
                f"Generation: "
                f"{result['generation_seconds']:.2f}s"
            )

            self.log.info(
                f"Prompt tokens: {result['prompt_tokens']} | "
                f"Cached tokens: {result['cached_tokens']} | "
                f"Prompt time: {result['prompt_seconds']:.2f}s"
            )

            self.speak(result["answer"])

            return True

        except Exception:
            self.log.exception("LUMI inference failed")

            self.speak(
                "Desculpe, nao consegui processar "
                "essa pergunta neste momento."
            )

            return True

        finally:
            self.inference_lock.release()
