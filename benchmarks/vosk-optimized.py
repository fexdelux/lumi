import array
import json
import math
import resource
import subprocess
import time
from pathlib import Path

from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)

MODEL = Path.home() / (
    "lumi/models/stt/vosk-model-small-pt-0.3"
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


def preprocess(pcm):
    samples = array.array("h", pcm)

    if not samples:
        return pcm

    frame_size = RATE // 50  # 20 ms
    threshold = 32768 * 10 ** (-45 / 20)

    active = []

    for start in range(0, len(samples), frame_size):
        frame = samples[start:start + frame_size]

        rms = math.sqrt(
            sum(s*s for s in frame) / max(1, len(frame))
        )

        if rms >= threshold:
            active.append(start)

    if not active:
        print("Nenhuma atividade sonora detectada.")
        return pcm

    padding = int(RATE * 0.35)

    begin = max(0, active[0] - padding)

    end = min(
        len(samples),
        active[-1] + frame_size + padding
    )

    trimmed = samples[begin:end]

    peak = max((abs(s) for s in trimmed), default=0)

    if peak:
        gain = min(4.0, (32768 * 0.75) / peak)

        trimmed = array.array(
            "h",
            (
                max(-32768, min(32767, int(s * gain)))
                for s in trimmed
            )
        )
    else:
        gain = 1.0

    print(f"Audio original: {len(samples)/RATE:.3f}s")
    print(f"Audio filtrado: {len(trimmed)/RATE:.3f}s")
    print(f"Ganho digital:  {gain:.2f}x")

    return trimmed.tobytes()


print("Carregando Vosk...", flush=True)
start = time.perf_counter()

model = Model(str(MODEL))

print(f"Modelo carregado: {time.perf_counter()-start:.3f}s")

for index, expected in enumerate(PHRASES, 1):

    print(f"\n===== TESTE {index}/{len(PHRASES)} =====")
    print(f"Frase: {expected}")

    input("Pressione ENTER quando estiver pronto...")

    start = time.perf_counter()

    print("FALE AGORA!", flush=True)

    capture = subprocess.run(
        [
            "arecord", "-q",
            "-D", DEVICE,
            "-f", "S16_LE",
            "-r", str(RATE),
            "-c", "1",
            "-t", "raw",
            "-d", str(DURATION),
        ],
        capture_output=True,
        timeout=15,
        check=True,
    )

    pcm = capture.stdout
    capture_time = time.perf_counter() - start

    if capture.stderr:
        print(capture.stderr.decode(errors="replace"))

    samples = array.array("h", pcm)

    peak = max((abs(s) for s in samples), default=0)

    rms = math.sqrt(
        sum(s*s for s in samples) / max(1, len(samples))
    )

    rms_dbfs = 20 * math.log10(
        max(rms, 0.000001) / 32768
    )

    clipping = 100 * sum(
        abs(s) >= 32767 for s in samples
    ) / max(1, len(samples))

    audio_duration = len(samples) / RATE

    pcm = preprocess(pcm)
    audio_duration = len(pcm) / (2 * RATE)

    print("PROCESSANDO...", flush=True)

    start = time.perf_counter()
    cpu_start = time.process_time()

    recognizer = KaldiRecognizer(model, RATE)

    recognizer.SetWords(True)

    segments = []
    words = []

    for offset in range(0, len(pcm), 4000):
        if recognizer.AcceptWaveform(pcm[offset:offset+4000]):
            result = json.loads(recognizer.Result())
            segments.append(result.get("text", ""))
            words.extend(result.get("result", []))

    result = json.loads(recognizer.FinalResult())

    segments.append(result.get("text", ""))
    words.extend(result.get("result", []))

    elapsed = time.perf_counter() - start
    cpu_time = time.process_time() - cpu_start

    text = " ".join(s for s in segments if s).strip()

    confidence = (
        sum(w.get("conf", 0) for w in words) / len(words)
        if words else 0
    )

    rss = resource.getrusage(
        resource.RUSAGE_SELF
    ).ru_maxrss / 1024

    print(f"Esperado:      {expected}")
    print(f"Reconhecido:   {text or '[VAZIO]'}")
    print(f"Confianca:     {confidence:.2%}")
    print(f"Audio:         {audio_duration:.3f}s")
    print(f"Captura:       {capture_time:.3f}s")
    print(f"Decodificacao: {elapsed:.3f}s")
    print(f"Pico audio:    {100*peak/32768:.2f}%")
    print(f"RMS:           {rms_dbfs:.2f} dBFS")
    print(f"Clipping:      {clipping:.3f}%")
    print(f"CPU:           {100*cpu_time/elapsed:.1f}%")
    print(f"Pico RSS:      {rss:.2f} MiB")

    if audio_duration:
        print(f"RTF:           {elapsed/audio_duration:.3f}")

print("\n===== MEMORIA =====")
subprocess.run(["free", "-h"])
subprocess.run(["swapon", "--show"])

print("\n===== OLLAMA =====")
subprocess.run(["ollama", "ps"])
