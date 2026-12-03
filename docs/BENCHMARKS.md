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
