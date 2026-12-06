# LUMI Genesis — Continuous project memory

Mandatory engineering journal for all development agents. Read at task start; append dated entries at meaningful checkpoints and before every authorized task handoff, even if blocked. Update CURRENT-STATE.md alongside it. Follow [AGENTS.md](../AGENTS.md) and the [entry template](DEVELOPMENT.md#memory-entry-template). Preserve history; corrections are new entries. Read-only requests are exempt from writes. No secrets, personal conversations or raw ambient audio.

## 2026-12-02/03 — v0.6.0 STT baseline

- Status: released development milestone; not production stability certification.
- Activities: local Vosk STT, VAD, manual touchscreen activation, correlated events and deterministic error feedback integrated. Physical voice tests and automatic startup exercised.
- Verification: 163 regression tests passed at release baseline; observations in BENCHMARKS.md. STT accuracy and full event isolation remain limited.
- Pending: technical debt TD-001 through TD-006, clean installation, long-duration testing, independent disconnected boot/network enforcement.
- Reference: v0.6.0 release and ARCHITECTURE.md.

## 2026-12-03/06 — WW-03 — Engine evaluation and final selection

- Status: maintainer accepted Vosk for v0.7.0.
- Activities: benchmarked Vosk, openWakeWord and microWakeWord. Historical results in WAKE-WORD.md used different audio workloads and are not controlled comparisons.
- Decisions: openWakeWord rejected for resource use; microWakeWord rejected for training and customization complexity (not because its runtime was too slow). Experimental notebook training environment and synthetic positive dataset were prepared, but no custom lumi.tflite was completed. PocketSphinx binary-only installation on ARM64 Python 3.12 failed; alternative versions were not pursued, no performance benchmark or acoustic model validation completed.
- Vosk selected to reuse existing runtime, simplify customization and installation; limited by available vocabulary. ADR-WW-003 supersedes ADR-WW-002.
- Activities: removed experimental microWakeWord and PocketSphinx environments; existing STT remained active. No new runtime dependencies.
- Pending: implement shared model and validate real detection. Do not reopen engine selection in v0.7.0.

## 2026-12-06 — WW-03.3 — Shared-model feasibility

- Status: initialization validated on physical Pi by maintainer terminal output.
- Command: existing lumi-stt Python, load STTConfig().load(), Model configured path, create KaldiRecognizer(model, 16000, JSON grammar ["lume", "[unk]"]) and KaldiRecognizer(model, 16000).
- Results: one model, two recognizers; load 5.446 s; RSS/HWM 129820 KiB; PSS 123772 KiB; process swap zero. Vocabulary lumi=-1, lume=7466, luna=7478, [unk]=99090. uv pip check: 34 compatible packages. Earlier swap check: disk 0 B, zRAM 575.1 MiB.
- Corrections: NumPy absent in STT by design; earlier diagnostic incorrectly assumed it. STTConfig.load is an instance method.
- Limits: initialization only; no live accuracy, streaming latency or concurrent inference measurement.
- Approved deferral: historical throttled=0x50000 investigation (TD-005) until v1.0.0; not a routine feature blocker.
- Next: WW-04 after agent governance.

## 2026-12-06 — WW-03.4 — Agent context and development governance

- Status: documentation prepared on feature/wake-word; no runtime changes.
- Scope: persistent agent instructions, continuous engineering memory, project context, current state, workflow, ADR-WW-003 and consistency updates to existing documentation.
- Decision: maintainer approved repository-based context and mandatory memory updates for agents including Codex. Use English for new agent documents; preserve historical documents and ADRs.
- Files: AGENTS.md; docs/PROJECT-MEMORY.md, PROJECT-CONTEXT.md, CURRENT-STATE.md, DEVELOPMENT.md, WAKE-WORD.md, ROADMAP.md, LIMITATIONS.md, technical-debt.md; README.md.
- Verification: reviewed existing documentation at baseline e3782fd; runtime tests not run for documentation-only changes. No claim of hardware changes or WW-04 implementation.
- Next: synchronize local branch, review Codex understanding read-only, then implement WW-04 within approved scope.

## 2026-12-06 — WW-03.4 — Remote development access

- Status: maintainer-reported SSH setup documented; independent connection validation pending.
- Activity: maintainer configured direct Raspberry Pi access from WSL Ubuntu-24.04 using `ssh lumi` as lumi_admin. Remote project checkout: /home/lumi_admin/lumi.
- Decision: keep Codex on the notebook and use authorized SSH for hardware checks, avoiding agent installation on the constrained Pi. Runtime remains autonomous; SSH is not a runtime dependency.
- Files: AGENTS.md; docs/DEVELOPMENT.md, CURRENT-STATE.md, PROJECT-CONTEXT.md, PROJECT-MEMORY.md.
- Verification: documentation-only update based on maintainer report; no SSH connection or runtime tests executed by this agent.
- Risks and pending checks: verify identity, branch, revision and working tree remotely before use; protect credentials and existing services; remote deployment requires explicit approval.
- Next: synchronize documentation locally, perform read-only Codex context review and SSH preflight, then WW-04 after approval.
- Baseline: cf31ecf.
