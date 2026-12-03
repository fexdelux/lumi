import time
import resource
import statistics

from importlib.metadata import version

from pymicro_wakeword import (
    MicroWakeWord,
    MicroWakeWordFeatures,
    Model,
)

def memory():
    with open("/proc/self/status") as file:
        for line in file:
            if line.startswith((
                "VmRSS:",
                "VmHWM:",
                "VmSwap:",
            )):
                print(line.strip())

    with open("/proc/self/smaps_rollup") as file:
        for line in file:
            if line.startswith((
                "Pss:",
                "Private_Clean:",
                "Private_Dirty:",
            )):
                print(line.strip())

print("===== AMBIENTE =====")
print("microWakeWord:", version("pymicro-wakeword"))

print("\n===== ANTES DO MODELO =====")
memory()

start = time.monotonic()

model = MicroWakeWord.from_builtin(
    Model.OKAY_NABU
)

features = MicroWakeWordFeatures()

print("\n===== MODELO CARREGADO =====")
print(f"Tempo de carga: {time.monotonic()-start:.3f}s")
memory()

duration = 30
block_seconds = 0.01
blocks = int(duration / block_seconds)

# PCM S16_LE, mono, 16 kHz, 10 ms
audio = bytes(320)

latencies = []
detections = 0
feature_count = 0

print("\n===== INICIANDO BENCHMARK =====", flush=True)

start = time.monotonic()
cpu_start = time.process_time()

for index in range(blocks):

    begin = time.monotonic()

    for feature in features.process_streaming(audio):

        feature_count += 1

        if model.process_streaming(feature):
            detections += 1

    latencies.append(time.monotonic() - begin)

    deadline = start + (index + 1) * block_seconds

    time.sleep(max(0, deadline - time.monotonic()))

elapsed = time.monotonic() - start
cpu = time.process_time() - cpu_start

p95 = sorted(latencies)[int(len(latencies)*0.95)-1]

print("\n===== RESULTADO =====")

print(f"Tempo total: {elapsed:.2f}s")
print(f"Audio simulado: {blocks * block_seconds:.2f}s")
print(f"Blocos processados: {blocks}")
print(f"Features processadas: {feature_count}")
print(f"CPU media: {100 * cpu / elapsed:.2f}% de um nucleo")
print(f"Latencia media: {statistics.mean(latencies)*1000:.2f}ms")
print(f"Latencia P95: {p95*1000:.2f}ms")
print(f"Latencia maxima: {max(latencies)*1000:.2f}ms")
print(f"RAM pico: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.2f} MiB")
print(f"Deteccoes: {detections}")

memory()

print("\n===== FIM =====")
