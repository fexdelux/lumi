import json
import subprocess
import sys
import time
import resource

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vosk import Model, KaldiRecognizer, SetLogLevel
from ui.providers.audio_selector import AudioSelector
from speech.resources import resource_lock

SetLogLevel(-1)

RATE = 16000
DURATION = 60
GRAMMAR = ["lume", "[unk]"]

print("Carregando modelo...", flush=True)

model = Model(
    str(ROOT / "models/stt/vosk-model-small-pt-0.3")
)

recognizer = KaldiRecognizer(
    model,
    RATE,
    json.dumps(GRAMMAR),
)

recognizer.SetWords(True)

device = AudioSelector().resolve("input")

print("Microfone:", device["pcm"])
print("Gramatica:", GRAMMAR)
print("Duracao:", DURATION, "segundos")

detections = 0
results = 0
total_bytes = 0

with resource_lock("audio", timeout=10):

    process = subprocess.Popen(
        [
            "arecord",
            "-q",
            "-D", device["pcm"],
            "-t", "raw",
            "-f", "S16_LE",
            "-c", "1",
            "-r", str(RATE),
            "-d", str(DURATION),
        ],
        stdout=subprocess.PIPE,
    )

    start = time.monotonic()
    cpu_start = time.process_time()

    print("\nFALE AGORA!", flush=True)

    try:

        while True:

            data = process.stdout.read(2560)

            if not data:
                break

            total_bytes += len(data)

            if recognizer.AcceptWaveform(data):

                result = json.loads(
                    recognizer.Result()
                )

                text = result.get("text", "")
                results += 1

                if text == "lume":

                    detections += 1

                    print(
                        f"DETECTADO LUMI "
                        f"t={time.monotonic()-start:.2f}s "
                        f"total={detections} "
                        f"resultado={result}",
                        flush=True,
                    )

                elif text:

                    print("REJEITADO:", text, flush=True)

    finally:

        if process.poll() is None:
            process.terminate()

        process.wait()

    result = json.loads(recognizer.FinalResult())

    if result.get("text") == "lume":
        detections += 1
        print("DETECTADO LUMI (final)", result)

    elapsed = time.monotonic() - start
    cpu = time.process_time() - cpu_start

print("\n===== RESULTADO =====")
print(f"Tempo total: {elapsed:.2f}s")
print(f"Audio recebido: {total_bytes / 32000:.2f}s")
print(f"CPU media: {cpu / elapsed * 100:.2f}% de um nucleo")
print(f"RAM pico: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.2f} MiB")
print(f"Segmentos: {results}")
print(f"Deteccoes: {detections}")
print(f"Arecord exit: {process.returncode}")

with open("/proc/self/status") as file:

    for line in file:

        if line.startswith(("VmRSS:", "VmSwap:")):
            print(line.strip())
