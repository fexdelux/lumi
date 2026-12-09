# LUMI Genesis - v0.5.0 Benchmarks

Validation date: 2026-11-28

Hardware:

- Raspberry Pi 3 Model B.
- 904 MiB usable physical RAM.
- 904 MiB zRAM.
- 2 GiB disk swap.
- Qwen 2.5 0.5B Q4_K_M.
- Piper pt_BR-faber-medium.

## CLI response latency

| Scenario | Seconds |
|---|---:|
| Cold model | 45.561 |
| Repeated question | 4.062 |
| Repeated question | 4.004 |
| Repeated question | 4.098 |
| Modified question | 6.431 |
| New related question | 7.417 |
| Offline restricted CLI, warm model | 4.023 |

Repeated-question average: approximately 4.055 seconds.

Latency reduction: approximately 91.1 percent.

## Ollama prompt cache

- Maximum observed reuse: 81 of 82 tokens.
- Maximum observed reuse ratio: 98.8 percent.
- Cold model loading: approximately 23 seconds.
- Warm model loading: approximately 0 seconds.

## Speech synthesis

| Scenario | Time to playback |
|---|---:|
| Cached audio | 0.035 seconds |
| Uncached short response | 19.233 seconds |
| Uncached longer response | 39.137 seconds |

The uncached measurements were collected with
Ollama remaining resident.

## Memory

After restricted-network validation:

- Available RAM: 250 MiB.
- Used swap: 252 MiB.
- Ollama model: 401 MB.
- Keep alive: Forever.

## Regression tests

115 automated tests passed in 1.433 seconds.

No failed systemd units were reported.

## Benchmark limitations

These are observed measurements, not guaranteed
performance targets.

Historical and intermittent undervoltage may affect
performance. Response length, memory pressure and
cache state also influence latency.

LLM response accuracy is not guaranteed.


## v0.6.0 — STT integration

Measurements collected on 2026-12-02.

Hardware: Raspberry Pi 3, ARM64, 904 MiB usable RAM.

| Metric | Observed result |
|---|---|
| Automated tests | 163 passed |
| Successful STT duration | 14.88–16.14 s |
| Vosk confidence | 92.97–100% |
| Cold LLM inference | 54.06 s |
| Warm LLM inference | 8.23 s |
| Cold model loading | 24.47 s |
| Warm model loading | 0.12 s |
| Available RAM after reboot | 524 MiB |
| Available RAM with resident LLM | 199 MiB |
| ZRAM usage with resident LLM | 231.9 MiB |
| Disk swap usage | 0 MiB |
| Ollama model size | 401 MB |
| Ollama context | 512 tokens |
| Cached error feedback startup | 396–435 ms |
| Cached feedback playback | 2.93–3.31 s |

These are prototype observations, not controlled
performance guarantees. Cold and warm inference
used different prompts. Vosk confidence is not
equivalent to measured word recognition accuracy.

## WW-12 — Controlled wake-word observations on the Pi

Date: 2026-12-06. Raspberry Pi 3 Model B ARM64, Debian 13, Vosk 0.3.45, `vosk-model-small-pt-0.3`, default alias `lume`. The notebook baseline was 0180839. The Pi used the equivalent synchronized runtime files on an older checkout base (e769002); WW-12 added a benchmark only.

### Service resource use

Paired runs on the same listening service process, with the current saved mode restored afterward. No speech was requested during these windows. Each run took 44 s and sampled the service's main-process `smaps_rollup` PSS every 2 s. CPU came from the systemd unit's `CPUUsageNSec` delta and includes child capture CPU. The `arecord` child was not included in the PSS series; a separate post-run sample showed about 1.09 MiB PSS for that child.

| Metric | Wake disabled | Continuous wake |
|---|---:|---:|
| Mean CPU, percent of one core | 0.030% | 4.028% |
| Median main-process PSS | 42.61 MiB | 118.62 MiB |
| Peak main-process PSS in sampled window | 42.61 MiB | 118.62 MiB |
| System disk-backed swap used during samples | 0 KiB | 0 KiB |

The median main-process increment was 76.01 MiB, above the initial 50 MiB target. CPU was below 10%. The enabled sample emitted two re-arm readiness events and zero detections. Enable-to-first-ready was 4.347 s, a startup measurement distinct from detection latency. zRAM remained in use; current `get_throttled` was `0x50000`, and a kernel USB transfer warning was recorded during the wider observation period.

### Synthetic controlled corpus

Run from the Pi checkout:

```bash
PYTHONPATH=. "$HOME/.venvs/lumi-stt/bin/python" benchmarks/wake-word-controlled.py
```

The script generates in-memory pt-BR eSpeak NG fixtures at three speeds and varies gain for positives. Audio is framed at 16 kHz and passed to the production detector. Audio-time latency is the number of PCM frames from the last VAD-active frame to emitted detection, without real-time ALSA or response playback.

| Metric | Observed |
|---|---:|
| Positive clips detected | 9/9 |
| Negative clips rejected | 17/18 |
| Audio-time latency, min/median/max | 300/300/300 ms |

One `volume alto` fixture at 145 words/min activated. These synthetic clips share one voice. Human speech accuracy, live end-to-end latency, and the daily false activation rate remain unmeasured. Neither the short idle window nor the synthetic corpus supports a daily extrapolation.

### Follow-up offline observation

The maintainer reported successful Ollama operation without network and a 701 MB RAM reading. The source and sampling method for that reading were not supplied. The subsequent SSH snapshot showed 711 MiB used and 9328 KiB in the disk-backed swap file. These observations were outside the paired WW-12 windows and do not establish incremental wake memory or zero disk swap over extended operation.

## v0.8.0 feasibility — reference Raspberry Pi 3

The checkout was e769002 with the existing v0.7.0 overlays. The core services kept running. These probes used generated data and the existing interpreters.

| Probe | Actual result |
|---|---|
| SQLite (ovos312) | SQLite 3.54.1; FTS5 available; 10,000 synthetic rows used 2,965,504 bytes, inserted in one batch in 163.911 ms. An indexed scoped query over 200 samples measured p50 0.131 ms and p95 0.154 ms. |
| Speaker control (lumi-stt) | The separate acoustic decoder ran out of the intended memory headroom before the candidate was loaded. Available RAM fell to 35 MiB; file swap rose from 2,564 to 34,996 KiB. Stopped the probe and removed its temporary artifacts. Available RAM afterward was 161 MiB. No paired latency, PSS or accuracy result is available. |

Commands: stream `benchmarks/memory-context-storage.py` to the existing Python interpreter via SSH. For speech, use `benchmarks/memory-context-speaker.py <acoustic-model> <speaker-model-or-dash>` in the application checkout with the existing STT environment. Repeat the speaker comparison with a single acoustic instance in a controlled window before adopting the candidate.

### SPK-02 retry with wake temporarily paused

The runtime wake mode was disabled through its existing CLI, without changing saved preferences. The listening unit stayed active. Its sampled swap fell to 73,260 KiB, and file swap was 7,060 KiB before starting the isolated decoder. The control stopped at 64,432 KiB of available RAM with +88 KiB file swap. It did not reach the speaker candidate. The wake mode was restored from saved configuration and acknowledged over MessageBus. A maintenance run with the listening unit stopped is required for a cleaner comparison.

### SPK-02 controlled maintenance comparison

Stopped only `lumi-listening.service` for the authorized window and pre-armed a systemd timer to restore it. Tested on e769002 with existing v0.7.0 overlays; each run loaded one acoustic instance in its own process, with the same existing Vosk environment. The first four-clip control timed out after 105 s and produced no summary. The service was restored. A second window ran `benchmarks/memory-context-speaker.py --quick` over the same two short synthetic samples in both modes.

| Metric | STT only | STT + speaker model |
|---|---:|---:|
| Sampled peak PSS | 181,445 KiB | 194,564 KiB |
| Median elapsed per clip | 15,581.2 ms | 15,939.2 ms |
| Median process CPU per clip | 15,573.3 ms | 15,914.2 ms |
| Available RAM at end | 88,728 KiB | 72,368 KiB |
| Process swap at end | 0 KiB | 0 KiB |

The candidate loaded in 59.6 ms. The measured PSS increment was 13,119 KiB (12.81 MiB) with +358.0 ms median wall time. File swap stayed at 6,028 KiB across the comparison. The two short clips produced zero speaker vectors. This isolates decoder overhead and excludes live capture, Ollama inference and playback. It is not evidence of enrollment or usable recognition accuracy. The listening service was restored and the temporary candidate removed.

The isolated candidate was also run with `--vector` on one longer continuous synthetic utterance. The guard stopped decoding at 62,748 KiB of available RAM with 0 KiB of file-swap growth, before a completed vector result. The listening service was restored. This prevents accepting speaker feasibility for the current memory envelope.

## BT-AUDIO-01 — baseline Bluetooth no Pi 3, 2026-12-09

Dados fornecidos pelo mantenedor. Raspberry Pi 3 Model B Rev 1.2, ARM64, Debian 13, BlueZ 5.82, ALSA Utils 1.2.14, BlueALSA, AL-8181 via A2DP/SBC, S16_LE a 48 kHz, mono e estéreo.

| Métrica | Resultado |
|---|---:|
| RSS bluetoothd / bluealsa / combinado | 3.736 KiB / 8.948 KiB / 12,39 MiB |
| CPU média bluetoothd / bluealsa (`ps`) | 0,0% / 0,3% |
| `aplay` real / user / sys | 1,861 s / 0,021 s / 0,015 s |
| RAM total / usada / disponível | 904 MiB / 662 MiB / 241 MiB |
| Swap usada global | 954 MiB |
| Indicador histórico de throttling | 0x50000 |

O tempo real incluiu a duração do áudio. O `ps` registrou médias. A swap é do sistema inteiro. O indicador de subtensão histórica segue em TD-005. Comandos e roteiro no [guia Bluetooth](BLUETOOTH-AUDIO.md).

### Reprodução do candidato em cópia temporária no Pi

Execução como `lumi_admin` com os mesmos serviços BlueZ e BlueALSA, sem mudança no checkout ativo. `aplay` completou os tons de 16 kHz mono e 48 kHz estéreo e os WAVs dos dois motores, ambos S16_LE mono a 22.050 Hz. A entrada resolvida foi a USB UACDemoV10.

| WAV | Tempo total no player | RSS máximo observado bluetoothd / bluealsa / aplay | Maior %CPU observado no `ps` |
|---|---:|---|---|
| eSpeak NG | 3,326 s | 3.736 / 8.964 / 3.568 KiB | 0,0 / 0,1 / 10,0 |
| Piper | 3,276 s | 3.652 / 7.896 / 3.572 KiB | 0,0 / 0,1 / 6,2 |

Amostras a cada 200 ms. Tempos incluem sondagem, duração do WAV e cauda de 300 ms. O `%CPU` do `ps` é uma média acumulada de cada processo na hora da amostra. Antes da reprodução, havia 216 MiB de RAM disponíveis e 943 MiB de swap usada pelo sistema. Os processos concluíram com sucesso, sem confirmação auditiva ou medição da latência acústica.
