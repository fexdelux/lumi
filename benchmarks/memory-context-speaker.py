"""Compare the same native Vosk decoder with and without a speaker model."""
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
from time import perf_counter, process_time

from vosk import KaldiRecognizer, Model, SetLogLevel, SpkModel


def metrics(path, fields):
    return {
        key: int(logical.split()[0])
        for line in Path(path).read_text().splitlines()
        for key, _, logical in [line.partition(":")]
        if key in fields
    }


def disk_swap_kib():
    entries = Path("/proc/swaps").read_text().splitlines()[1:]
    return sum(int(fields[3]) for entry in entries for fields in [entry.split()]
               if fields[1] == "file")


def check_headroom(swap_at_start):
    available = metrics("/proc/meminfo", {"MemAvailable"})["MemAvailable"]
    swap_growth = disk_swap_kib() - swap_at_start
    if available < 64 * 1024 or swap_growth > 16 * 1024:
        raise SystemExit(
            f"speaker probe stopped: available={available} KiB, file swap growth={swap_growth} KiB"
        )


def main():
    model_path, speaker_path = sys.argv[1:]
    wake_probe = run_path("benchmarks/wake-word-controlled.py")
    samples = [
        wake_probe["fixture"](phrase, speed, 100)
        for phrase in (
            "hoje de manhã eu preparei o café e depois fui caminhar no parque",
            "a lâmpada da cozinha está ligada e a janela da sala está aberta",
        )
        for speed in (130, 160)
    ]
    SetLogLevel(-1)
    swap_at_start = disk_swap_kib()
    check_headroom(swap_at_start)
    model = Model(model_path)
    check_headroom(swap_at_start)
    started = perf_counter()
    speaker = SpkModel(speaker_path) if speaker_path != "-" else None
    speaker_load_ms = (perf_counter() - started) * 1000
    check_headroom(swap_at_start)
    elapsed = []
    cpu = []
    vectors = 0
    frames = []
    peak_pss = 0
    for audio in samples:
        start, cpu_start = perf_counter(), process_time()
        decoder = KaldiRecognizer(model, 16000)
        if speaker is not None:
            decoder.SetSpkModel(speaker)
        results = []
        for index, frame in enumerate(audio):
            if index % 50 == 0:
                check_headroom(swap_at_start)
            if decoder.AcceptWaveform(frame):
                results.append(json.loads(decoder.Result()))
        results.append(json.loads(decoder.FinalResult()))
        elapsed.append((perf_counter() - start) * 1000)
        cpu.append((process_time() - cpu_start) * 1000)
        for result in results:
            if result.get("spk"):
                vectors += 1
                frames.append(result["spk_frames"])
        memory = metrics("/proc/self/smaps_rollup", {"Pss", "Swap"})
        peak_pss = max(peak_pss, memory["Pss"])
        del decoder
    print(json.dumps({
        "speaker": speaker is not None, "load_ms": round(speaker_load_ms, 1),
        "clips": len(samples), "vector_count": vectors, "speaker_frames": frames,
        "elapsed_p50_ms": round(median(elapsed), 1),
        "cpu_p50_ms": round(median(cpu), 1), "peak_sampled_pss_kib": peak_pss,
        "process_end": metrics("/proc/self/smaps_rollup", {"Pss", "Swap"}),
        "system_end": metrics("/proc/meminfo", {"MemAvailable", "SwapFree"}),
    }))


if __name__ == "__main__":
    main()
