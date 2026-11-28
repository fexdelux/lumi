import json

import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "lumi"))

from speech.resources import resource_lock


from threading import Lock
from urllib.request import Request, build_opener, ProxyHandler

from .config import (
    OLLAMA_URL,
    MODEL,
    HTTP_TIMEOUT,
    SYSTEM_PROMPT,
    MODEL_OPTIONS
)


class OllamaClient:

    def __init__(self):
        self._lock = Lock()
        self._opener = build_opener(ProxyHandler({}))

    def generate(self, prompt):

        payload = {
            "model": MODEL,
            "system": SYSTEM_PROMPT,
            "prompt": prompt,
            "stream": False,
            "keep_alive": -1,
            "options": MODEL_OPTIONS
        }

        request = Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with self._lock, resource_lock(
            "inference", timeout=30
        ):

            with self._opener.open(
                request,
                timeout=HTTP_TIMEOUT
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

        if result.get("error"):
            raise RuntimeError(result["error"])

        answer = result.get("response", "").strip()

        if not answer:
            raise RuntimeError("Ollama retornou resposta vazia")

        return {
            "answer": answer,
            "model": result.get("model"),
            "total_seconds": (
                result.get("total_duration", 0) / 1e9
            ),
            "load_seconds": (
                result.get("load_duration", 0) / 1e9
            ),
            "generation_seconds": (
                result.get("eval_duration", 0) / 1e9
            ),
            "tokens": result.get("eval_count", 0),
            "prompt_tokens": result.get("prompt_eval_count", 0),
            "cached_tokens": result.get("prompt_eval_cached_count", 0),
            "prompt_seconds": (
                result.get("prompt_eval_duration", 0) / 1e9
            )
        }
