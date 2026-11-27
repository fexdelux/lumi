import sys
import time
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from ui.providers.audio import AudioProvider

audio = AudioProvider()

preference = audio.selector.config.get("input")

if preference["mode"] != "manual":
    sys.exit("Selecione um microfone manualmente.")

card = preference["card"]


def check(stage, expected):

    preference = audio.selector.config.get("input")
    selected = audio.selector.resolve("input")
    mixer = audio.microphone()

    resolved = selected["id"] if selected else None

    print(f"\n===== {stage} =====")
    print("Preferencia:", preference["card"])
    print("Selecionado:", resolved)
    print("Mixer disponivel:", mixer["available"])

    ok = (
        preference["card"] == card
        and resolved == expected
        and mixer["available"] == (expected is not None)
    )

    print("Resultado:", "PASS" if ok else "FAIL")

    return ok


results = []

results.append(check("CONECTADO", card))

input("\nDesconecte o microfone e pressione ENTER: ")
time.sleep(2)

results.append(check("DESCONECTADO", None))

input("\nReconecte o microfone e pressione ENTER: ")
time.sleep(3)

results.append(check("RECONECTADO", card))

print(f"\nTOTAL: {sum(results)}/{len(results)} testes aprovados")

sys.exit(0 if all(results) else 1)
