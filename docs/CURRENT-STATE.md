# LUMI Genesis — Current state

Updated: 2026-12-06. Read with [project memory](PROJECT-MEMORY.md) and [agent instructions](../AGENTS.md).

## Release and branch

- VERSION: 0.6.0; v0.6.0 STT development release published.
- Target: v0.7.0 Wake Word, activation name "Lumi".
- Active branch: feature/wake-word.
- Last pre-governance baseline: e3782fd (microWakeWord selection, now superseded by ADR-WW-003). Use git rev-parse HEAD for actual current commit.
- WW-03.4 governance documentation prepared; WW-04 implementation next, not started in this changeset.

## Development access

- Codex runs on the notebook in WSL Ubuntu-24.04.
- Maintainer reports the SSH alias `ssh lumi` configured for direct Pi access as lumi_admin.
- Remote checkout: /home/lumi_admin/lumi.
- Use the read-only connection and revision check in [DEVELOPMENT.md](DEVELOPMENT.md#remote-development-via-ssh) before hardware work. Connection not independently tested in this documentation update.
- No Codex installation on the Raspberry Pi. Remote writes/deployment and service changes require explicit authorization.

## Last observed hardware state (maintainer terminal output)

- Python 3.12.16, Vosk 0.3.45, 34 installed STT packages compatible; NumPy not installed in STT and not required.
- Model: models/stt/vosk-model-small-pt-0.3.
- STT enabled, 16 kHz, capture 12 s, decode limit 60 s, diagnostic_log false.
- Listening Service active; no failed systemd units reported.
- Before shared-model test: RAM available 608 MiB; disk available 6.6 GiB; zRAM used 575.1 MiB, disk swap 0 B.
- Virtual environments: lumi-stt 31 MiB, lumi-tts 161 MiB, ovos 57 MiB, ovos312 451 MiB.
- microWakeWord, openWakeWord and empty PocketSphinx experimental environments removed. Training workspace on notebook is outside runtime scope.

## Selected engine and validation

ADR-WW-003: Vosk, shared acoustic model, restricted wake grammar plus VAD, no new dependencies. Default display name Lumi, initial alias lume; model vocabulary limits customization.

One Model and two independent KaldiRecognizer instances initialized successfully: load 5.446 s, RSS/HWM 129820 KiB, PSS 123772 KiB, process swap 0 KiB. Vocabulary: lumi=-1, lume=7466, luna=7478, [unk]=99090. This is an initialization test only; no audio, live recognition accuracy, incremental memory or concurrent inference performance was measured.

## Next task: WW-04

Implement thread-safe Vosk model ownership/provider and independent recognizer creation; retain existing STT behavior when shared mode is disabled. Inject provider explicitly, validate grammar vocabulary, ensure safe lifecycle across model changes and active recognizers, preserve cancellation/timeouts and resource locks. No continuous capture, UI, systemd changes or version bump in this step. Add tests for reuse, initialization concurrency, failures, grammar validation and lifecycle. Review diff and test results before hardware deployment.

## Subsequent work

WW-05 VAD wake detector; WW-06 MessageBus/STT integration; WW-07 ownership and concurrency; WW-08 beep; WW-09 LCD; WW-10 touchscreen config; WW-11 provisioning; WW-12 controlled benchmark; WW-13 offline validation; WW-14 release. Coordinate microphone release before STT/TTS/diagnostics; do not hold audio or inference locks indefinitely. Resolve necessary request correlation issues in the relevant scoped task.

## Pending validation

163 regression tests passed at v0.6.0 baseline; not rerun for this documentation change. Wake-word recognition accuracy, false alarms, CPU, incremental memory and activation latency remain unvalidated. Clean installation, extended stability and independent offline/network enforcement remain pending. Historical TD-005 investigation deferred until v1.0.0.
