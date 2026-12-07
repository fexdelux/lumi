# ADR-SPK-001 — Optional Vosk speaker model

Deferred pending comparable physical evidence. Manual profiles are independent of this candidate.

The existing Vosk 0.3.45 API supports attaching a SpkModel to the foreground KaldiRecognizer. The official catalog identifies vosk-model-spk-0.4 as Apache-2.0 with accuracy unspecified. The archive used for evaluation had SHA-256 a74d8f51144484813e16af689bb0f916b7a111e2347f467c4933c1166097b5a7.

The first attempt used a second temporary acoustic Model to replay a synthetic corpus while the baseline services kept running. The control alone increased swap pressure, so the probe was stopped before loading the candidate. This is a limitation of the probe setup. The model's incremental cost remains unknown.

Repeat with a representative single-model runtime during a controlled maintenance window. Record paired PSS, CPU, elapsed time and disk/zRAM swap before setting the resource budget and proceeding to consented acoustic calibration. Keep one microphone owner and no additional continuous recognizer. Speaker candidates never authorize private context. Until an accepted decision follows measured feasibility, no provider, enrollment or provisioning is enabled.

Source: [official Vosk model catalog](https://alphacephei.com/vosk/models).

## Single-model maintenance result

The short paired benchmark with the listening service stopped measured +13,119 KiB of sampled PSS and +358.0 ms median elapsed time, with no file-swap growth and no vectors on either short candidate clip. A longer candidate clip crossed the probe's 64 MiB RAM guard before completing. This leaves the candidate gated for runtime integration and human accuracy testing. See [benchmarks](../BENCHMARKS.md#spk-02-controlled-maintenance-comparison).
