import json
import resource
import subprocess
import time
from pathlib import Path

from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)

MODEL = (
    Path.home()
    / "lumi/models/stt/vosk-model-small-pt-0.3"
)

DEVICE = "plughw:CARD=UACDemoV10,DEV=0"
RATE = 16000
DURATION = 6

PHRASES = [
    "Quem é você?",
    "Quantos dias tem uma semana?",
    "Qual é a temperatura do equipamento?",
    "Aumente o volume para oitenta por cento",
    "Hoje eu vou trabalhar de manhã",
    "Olá, Lumi!",
]

print("Carregando modelo Vosk...", flush=True)

start = time.perf_counter()
model = Model(str(MODEL))

print(f"Modelo carregado: {time.perf_counter()-start:.3f}s")

for index, expected in enumerate(PHRASES, 1):
    recognizer = KaldiRecognizer(model, RATE)
    recognizer.SetWords(True)

    print(f"\n===== TESTE {index}/{len(PHRASES)} =====")
    print(f"Frase: {expected}")

    input("Pressione ENTER quando estiver pronto...")

    print("FALE AGORA!", flush=True)

    segments = []
    frames = 0
    decode_time = 0.0

    start = time.perf_counter()
    cpu_start = time.process_time()

    process = subprocess.Popen(
        [
            "arecord",
            "-q",
            "-D", DEVICE,
            "-f", "S16_LE",
            "-r", str(RATE),
            "-c", "1",
            "-t", "raw",
            "-d", str(DURATION),
        ],
        stdout=subprocess.PIPE,
    )

    try:
        while True:
            data = process.stdout.read(4000)

            if not data:
                break

            frames += len(data) // 2
            decode_start = time.perf_counter()

            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                segments.append(result.get("text", ""))

            decode_time += time.perf_counter() - decode_start

        if process.wait(timeout=5) != 0:
            raise RuntimeError("Falha na captura ALSA")

        final_start = time.perf_counter()
        result = json.loads(recognizer.FinalResult())
        final_time = time.perf_counter() - final_start

        segments.append(result.get("text", ""))

    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)

    elapsed = time.perf_counter() - start
    cpu_time = time.process_time() - cpu_start
    audio_duration = frames / RATE

    text = " ".join(s for s in segments if s).strip()

    peak_rss = resource.getrusage(
        resource.RUSAGE_SELF
    ).ru_maxrss / 1024

    print(f"Esperado:    {expected}")
    print(f"Reconhecido: {text or '[VAZIO]'}")
    print(f"Audio:       {audio_duration:.3f}s")
    print(f"Decodificacao: {decode_time:.3f}s")
    print(f"Finalizacao: {final_time:.3f}s")
    print(f"Tempo total: {elapsed:.3f}s")
    print(f"CPU:         {100*cpu_time/elapsed:.1f}%")
    print(f"Pico RSS:    {peak_rss:.2f} MiB")

    if audio_duration:
        rtf = (decode_time + final_time) / audio_duration
        print(f"RTF:         {rtf:.3f}")

print("\n===== MEMORIA COM MODELO RESIDENTE =====")
subprocess.run(["free", "-h"])
subprocess.run(["swapon", "--show"])

print("\n===== OLLAMA =====")
subprocess.run(["ollama", "ps"])

print("\n===== BENCHMARK ENCERRADO =====")
