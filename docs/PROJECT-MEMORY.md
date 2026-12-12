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

## 2026-12-06 — WW-04 — Implementation started

- Status: maintainer approved WW-04 implementation in the notebook checkout.
- Baseline: e769002, feature/wake-word, clean and synchronized with origin. The preceding read-only SSH check found the Pi clean at e3782fd.
- Scope: add explicit Vosk model sharing and independent recognizers under ADR-WW-003, keeping default STT ownership and the existing capture lifecycle.
- Verification: code and existing tests inspected. Tests and hardware runtime validation pending.

## 2026-12-06 — WW-04 — Shared model provider implemented

- Status: implemented with maintainer authorization; focused WSL checks passed. Maintainer acceptance and Pi runtime validation pending.
- Decisions: implemented ADR-WW-003 using explicit factory injection and a single cached model per provider to limit resident memory. A successful load can replace the cache entry; failed loads preserve it. Active streams retain their model. Default STT ownership, cancellation, timeouts and resource locks are preserved.
- Files: stt/engine.py, stt/providers/vosk.py, stt/providers/vosk_model.py, tests/test_vosk_model.py, docs/CURRENT-STATE.md and this journal.
- WSL verification: `python3 -m unittest discover -s tests -p test_vosk_model.py` passed 7 mocked tests; `python3 -m unittest discover -s tests -p test_stt.py` passed 11 existing tests. `python3 -m unittest discover -s tests` ran 126 tests with 7 environment errors. The same command on a temporary archive of e769002 ran 119 tests with the same 7 errors (missing Pillow, ovos_bus_client, native touch module and provisioned config/speech.json). `git diff --check` passed.
- Hardware evidence: read-only SSH verified the Pi clean at e3782fd, feature/wake-word. The WW-04 revision has no new native Vosk or hardware test results.
- Risks and next action: a model change can briefly retain both models while an earlier decoder is active. Review the diff and validate regression and native Vosk behavior on the Pi after explicit synchronization approval. WW-05 follows WW-04 review.

## 2026-12-06 — WW-04 — Pi synchronization authorized

- Status: maintainer approved synchronization and execution of WW-04 checks on the Pi using the existing SSH workflow.
- Preflight: notebook HEAD e769002 with the six WW-04 files; `ssh lumi` verified lumi_admin, aarch64, /home/lumi_admin/lumi, clean feature/wake-word at e3782fd and the existing ovos and lumi-stt interpreters.
- Hardware test results pending. Preserve the Pi configuration and running services.

## 2026-12-06 — WW-04 — Pi synchronization and validation

- Status: authorized synchronization completed. Pi regression and native Vosk smoke tests passed. Maintainer acceptance pending.
- Revision: transferred existing Git objects from the notebook and fast-forwarded the clean Pi checkout from e3782fd to e769002 on feature/wake-word. Transferred the six WW-04 working-tree files via rsync. No new commit, push or service restart.
- Regression: `PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests` on the Pi passed 170 tests in 1.814 s.
- Native Vosk: executed a Python smoke test through SSH with `"$HOME/.venvs/lumi-stt/bin/python" -`. Vosk 0.3.45 loaded vosk-model-small-pt-0.3, shared the same model for open and restricted decoding at 16 kHz, rejected "lumi" as out of vocabulary and processed one second of generated silence with the restricted recognizer after closing STT.
- Limits and next action: speech detection, false alarms, resource use and live audio remain for later milestones. Review and accept WW-04 before WW-05.

## 2026-12-06 — WW-04 — Manual acceptance workflow

- Status: manual acceptance pending. The maintainer approved restarting affected services and rebooting the Pi if needed, and authorized committing and pushing accepted increments on the active feature branch through the current roadmap version.
- Decision: use the sequence development, synchronization, service update, manual acceptance and maintainer feedback. Commit and push after the maintainer accepts the behavior. Documented in DEVELOPMENT.md and reflected in CURRENT-STATE.md.
- Verification: the Pi at e769002 matched the four synchronized WW-04 code and test files by rsync checksum. lumi-listening.service points to the project checkout. `sudo -n systemctl restart lumi-listening.service` required a password, and `systemctl --no-ask-password restart lumi-listening.service` required interactive authentication. The unit remained active with its original PID 1028. The earlier 170 Pi regression tests and native Vosk smoke test still apply to the synchronized code.
- Next action: obtain an authenticated service restart, verify the new process and collect the maintainer's manual test result. No commit or push before acceptance.

## 2026-12-06 — WW-04 — Authenticated restart still pending

- The maintainer authorized a root authentication attempt over the existing SSH session. `su root` rejected authentication. A separate status check found lumi-listening.service active with the original PID 1028 and MessageBus, LCD and speech services active.
- No service restart occurred. Next action: authenticate `sudo systemctl restart lumi-listening.service` in the maintainer's terminal, verify the new process and collect manual touchscreen acceptance.

## 2026-12-06 — WW-04 — Listening service restarted

- Status: ready for manual acceptance. Restarted lumi-listening.service with authorized sudo authentication over SSH with a PTY. The unit returned active/running with PID 15235 (previously 1028), Result=success, and NRestarts=0. MessageBus, display and speech remained active.
- Next action: maintainer tests touchscreen push-to-talk, response playback and return to idle. Record feedback and commit/push after acceptance.

## 2026-12-06 — WW-04 — Manual acceptance feedback

- Status: acceptance pending. The maintainer reported that speech was not understood during touchscreen testing.
- Evidence: read-only journalctl review on the Pi recorded one VAD no-speech error and two empty-recognition paths at 08:44–08:45 local time. No successful utterance was sent to OpenVoiceOS for those attempts. TTS error feedback played and returned to idle. ALSA listed the USB microphone and AudioCapture resolved its PCM. STT diagnostics remain disabled.
- Pending: compare a controlled repeated phrase on the WW-04 and pre-WW-04 revisions to distinguish a regression from known TD-001 behavior or capture conditions. No runtime or configuration changes were made during the log review.

## 2026-12-06 — WW-04 — Restart before manual retest

- Restarted MessageBus, Core, Listening, Speech and Display on the maintainer's request. Core reached its 30-second stop timeout during the restart. Systemd brought all five units back active/running. Listening reconnected to MessageBus and reported ready at 08:49:34 local time (PID 17466).
- Next action: repeat touchscreen push-to-talk and review the new attempt in the journal. Manual acceptance remains pending.

## 2026-12-06 — WW-04 — Post-restart manual retest

- Status: manual acceptance remains pending. Read-only journal review found one partial STT result delivered to OVOS at 08:50:14. Local fallback inference took 58.49 s and speech completed at 08:51:16.
- The next two requests reached recognition and returned empty transcripts at 08:51:42 and 08:52:05. Standard not-understood feedback played and returned to idle on both. No recognizer exception was visible for those requests.
- Next action: compare controlled push-to-talk attempts against the pre-WW-04 baseline with the same microphone and speaking conditions. No runtime changes during this review.

## 2026-12-06 — WW-04 — Retest after microphone selection correction

- The maintainer identified and corrected an incorrect microphone selection. The Pi resolved the configured input to plughw:CARD=UACDemoV10,DEV=0 before restart.
- Restarted MessageBus, Core, Listening, Speech and Display on request. All five were active and successful. Listening reconnected and reported ready at 08:55:03 local time with PID 19229.
- Next action: repeat touchscreen push-to-talk with the corrected input. Manual acceptance remains pending.

## 2026-12-06 — WW-04 — Playback issue during manual acceptance

- Status: acceptance pending. Two corrected-input attempts completed STT and generated responses through the local Ollama fallback and the Identity skill. Both failed at ALSA playback with aplay exit 1. The speech subprocess wrapper did not expose stderr in the journal.
- Read-only Pi verification: AudioPlayback resolved plughw:CARD=vc4hdmi,DEV=0, while DRM reported HDMI disconnected. ALSA listed the analog Headphones PCM as another output. This makes the selected output the leading explanation.
- Hardware evidence: kernel logged three undervoltage events between 09:31 and 09:32, each followed by normalization; one coincided with a USB transfer warning. Later get_throttled returned 0x50000. Causality for playback was not established.
- Next action: confirm and select the physically connected output, then repeat manual push-to-talk. No runtime or configuration changes during this review.

## 2026-12-06 — WW-04 — Manual acceptance

- Status: maintainer accepted WW-04 after correcting audio input and output selections and repeating touchscreen push-to-talk on the Pi.
- Verification: the Pi journal shows completed STT at 09:35:48 and successful cached Piper playback followed by idle at 09:35:55. The earlier full Pi suite passed 170 tests and the native Vosk smoke test passed on the same WW-04 runtime files. No further code changes were needed for acceptance.
- Delivery: commit and push the accepted WW-04 changes to feature/wake-word under the approved workflow. Next milestone: WW-05 VAD wake detector.

## 2026-12-06 — WW-05 — Detector implementation started

- Status: maintainer authorized WW-05.
- Baseline: notebook clean at 15e7900. Pi still has the accepted WW-04 files in its working tree on e769002.
- Scope: implement a frame-fed Vosk wake detector using the existing provider and VAD with pre-roll, plus a bounded manual probe. MessageBus/STT integration remains WW-06; the probe uses the existing audio lock and keeps audio in memory.
- Verification pending.

## 2026-12-06 — WW-05 — Detector implemented and synchronized

- Status: implemented and synchronized to the Pi with maintainer authorization. Manual acceptance pending.
- Scope and decisions: stt/wake_word.py reuses the existing acoustic provider/VAD, matches complete segments, uses 300 ms trailing silence and rejects segments over 3 s including pre-roll. A standalone bounded probe exercises the same code under existing inference and audio locks. WW-06 owns MessageBus integration. No service restart was needed because installed entry points do not yet invoke the detector.
- Files: stt/wake_word.py, scripts/lumi-wake-word-probe.py, tests/test_wake_word.py, docs/CURRENT-STATE.md and this journal.
- Verification: `python3 -m unittest discover -s tests -p test_wake_word.py` and `-p test_vosk_model.py` passed 9 and 7 tests in WSL. The standard Pi regression command passed 179 tests in 2.107 s. The probe with `--seconds 2` completed native ALSA capture with zero detections. Native Vosk smoke testing used eSpeak NG generated PCM in memory: synthetic pt-BR “Lumi” matched `lume`, while “bom dia” and several synthetic “lume” variants did not activate. No live accuracy measurements.
- Revision: notebook baseline 15e7900. Pi HEAD e769002 with WW-04 runtime files checked byte-for-byte against the notebook and WW-05 files overlaid. No unrelated Pi files were overwritten.
- Next action: maintainer performs the 25 s manual probe, confirms wake-word and negative phrase behavior, and provides acceptance before commit and push.

## 2026-12-06 — WW-05 — Manual acceptance

- Status: the maintainer reported a successful manual probe and explicitly accepted WW-05. No activation count was reported.
- Verification: verified the Pi copies of the detector, probe and tests against the notebook by rsync checksum. The previous Pi suite passed 179 tests on those runtime files. No code changes after acceptance.
- Delivery: commit and push the accepted WW-05 changes to feature/wake-word. Next milestone: WW-06 MessageBus/STT integration.

## 2026-12-06 — WW-06 — Integration started

- Status: maintainer authorized WW-06 on clean feature/wake-word at b7542d8.
- Scope: explicitly arm a bounded wake attempt via MessageBus and hand a detected alias to the existing correlated STT worker after releasing wake capture. Share the model within the attempt. Leave continuous re-arming and resource arbitration to WW-07, presentation and provisioning to their roadmap steps.

## 2026-12-06 — WW-06 — Integrated wake handoff synchronized

- Status: implemented and deployed to the Pi under the approved workflow; manual acceptance pending.
- Scope: opt-in bounded MessageBus arm, explicit detected/timeout/cancel/error events, and handoff to existing STT with one request ID and model provider. Wake locks and the capture stream are released before STT. The existing one-request policy applies during a wake arm. Continuous arming, broader microphone arbitration and UI remain subsequent milestones.
- Files: stt/service.py, stt/manager.py, scripts/lumi-voice-cli.py, tests/test_stt_service.py, docs/CURRENT-STATE.md and this journal.
- Verification: WSL listening and wake suites passed 9 tests each. The Pi's `PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests` passed 183 tests in 2.133 s. After restarting lumi-listening.service, PID 24736 was active/running. A live MessageBus smoke test on the Pi armed a one-second wake window and received correlated listening/timeout events. Positive voice handoff, response and touchscreen regression await manual confirmation.
- Baseline: notebook b7542d8. Pi HEAD e769002 with verified prior feature files and WW-06 working-tree updates. The four overwritten files matched the notebook baseline checksums before synchronization.
- Next action: maintainer runs `scripts/lumi-voice-cli.py --wake` and repeats the normal touchscreen path before acceptance, commit and push.

## 2026-12-06 — WW-06 — Manual acceptance

- Status: the maintainer reported successful manual operation on the Pi and explicitly accepted WW-06. No per-step measurements were supplied.
- Verification: the Pi copies of the four WW-06 runtime and test files matched the notebook by checksum. The previous Pi suite passed 183 tests and the live MessageBus smoke test verified the correlated timeout path. No code changes after acceptance.
- Delivery: commit and push the accepted changes to feature/wake-word under the approved workflow. Next milestone: WW-07 ownership and concurrency.

## 2026-12-06 — WW-07 — Ownership implementation started

- Status: maintainer authorized WW-07 on clean feature/wake-word at 2aabdad.
- Scope: re-arm the detector while an explicit runtime mode is enabled, yield to foreground audio and inference users, and preserve the shared-model handoff. Persistent enablement, beep, LCD and provisioning remain in their scoped milestones.

## 2026-12-06 — WW-07 — Continuous wake and preemption deployed

- Status: implemented and deployed under the approved workflow; manual acceptance pending.
- Decision: continuous wake is an opt-in MessageBus runtime mode. The same cached Vosk model is reused across bounded capture windows and wake-triggered STT. Foreground intent markers let wake release the existing exclusive audio/inference locks before manual STT, inference, playback or diagnostics proceed. Global TTS state and correlated terminal reply events suppress re-arming during a response; missing terminal events expire after 300 s.
- Files: speech/resources.py, stt/service.py, stt/wake_capture.py, scripts/lumi-voice-cli.py, tests/test_speech.py, tests/test_stt_service.py, docs/CURRENT-STATE.md and this journal.
- Verification: WSL lock tests (3) and wake detector tests (9) passed. The first Pi suite exposed a test that asserted the old callback identity; changed it to verify cancellation behavior. The Pi regression command passed all 187 tests in 2.671 s. Core, Listening, Speech and Display were restarted and verified active. A live MessageBus/ALSA smoke test measured approximately 0.102 s to acquire each foreground resource from active wake capture; capture remained paused while held and re-armed after release. Continuous mode was disabled at the end of the smoke test.
- Baseline: notebook 2aabdad. Pi HEAD e769002 with prior accepted feature files and WW-07 working-tree updates. All tracked files updated on the Pi matched their notebook baseline before transfer.
- Next action: maintainer tests wake, response, push-to-talk preemption and re-arming before acceptance, commit and push. WW-08 covers the activation beep.

## 2026-12-06 — WW-07 — Manual acceptance

- Status: maintainer reported successful manual operation and explicitly accepted WW-07.
- Verification: Pi checksums matched all six WW-07 code and test files. Journal review recorded completed wake-triggered STT/TTS interactions after detections at 10:21:35 and 10:22:15, an intervening wake with an STT error, another STT/TTS completion at 10:23, and continuous mode disabled at 10:24. The journal alone does not establish whether the intervening activation was intentional.
- Delivery: commit and push accepted changes to feature/wake-word under the approved workflow. Next milestone: WW-08 activation beep.

## 2026-12-06 — WW-08 — Activation cue implementation started

- Status: maintainer authorized WW-08 on clean feature/wake-word at 8502894.
- Scope: play a short local signal after wake detection and before STT capture in both armed modes. Reuse the selected ALSA output and existing audio lock; leave touchscreen STT, LCD and provisioning outside the change.

## 2026-12-06 — WW-08 — Activation beep deployed

- Status: implemented and deployed under the approved workflow; manual acceptance pending.
- Decision: generate a 120 ms faded 880 Hz tone in a temporary WAV and reuse AudioPlayback and the bounded audio lock. Both wake paths play it after releasing wake capture and before normal STT. Cue failure is logged without aborting STT; cancellation skips recognition. Touchscreen push-to-talk remains unchanged.
- Files: speech/cue.py, stt/service.py, tests/test_activation_cue.py, tests/test_stt_service.py, docs/CURRENT-STATE.md and this journal.
- Verification: WSL activation cue and wake detector suites passed 1 and 9 tests. The Pi regression command passed 191 tests in 2.911 s. Restarted only lumi-listening.service, which reported ready at 10:26:56 with PID 28435. Native playback of the generated cue through Headphones returned success in 0.158 s including setup. The full wake-to-beep-to-STT sequence awaits manual verification.
- Baseline: notebook 8502894. Pi HEAD e769002 with previously synchronized feature files and WW-08 updates. Existing files overwritten on the Pi matched the notebook baseline checksums.
- Next action: maintainer checks one audible cue before STT, response playback and no cue on manual push-to-talk, then accepts before commit/push.

## 2026-12-06 — WW-08 — Manual acceptance

- Status: maintainer explicitly accepted WW-08 after manual testing on the Pi.
- Evidence: all four Pi runtime and test files matched the notebook by checksum. The Pi journal recorded three completed cue playbacks and a subsequent STT completion for the third wake request. The prior regression suite passed 191 tests.
- Delivery: commit and push WW-08 to feature/wake-word before starting WW-09.

## 2026-12-06 — WW-09 — LCD implementation started

- Status: maintainer authorized WW-09 after accepting WW-08, now published at 53b8a01.
- Scope: show when wake recognition is listening, adopt the detected request into the existing correlated display lifecycle, and leave configuration controls for WW-10.

## 2026-12-06 — WW-09 — LCD wake status deployed

- Status: implemented and synchronized under the approved workflow; manual visual acceptance pending.
- Decision: project continuous and bounded wake readiness onto the existing home screen with expiry and pause handling. Route detected wake requests through the current correlated STT/TTS display flow with a separate activation screen, preserving active manual requests and navigation. No persistent settings added.
- Files: scripts/lumi-display.py, stt/service.py, ui/controller.py, ui/renderer.py, ui/wake_status.py, tests/test_wake_display.py, docs/CURRENT-STATE.md and this journal.
- Verification: 4 focused readiness tests passed in WSL. Pi regression passed 195 tests in 2.808 s. Listening and Display restarted and were active. A first synthetic MessageBus smoke assertion read the journal before the last LCD write; subsequent journal output showed the return to idle. Repeated with a bounded journal wait and verified activated, listening, processing, speaking and idle in order, including unrelated request IDs. Visual/manual acceptance remains pending.
- Baseline: notebook 53b8a01. Pi HEAD e769002 with prior verified feature overlays and WW-09 files. All overwritten tracked files matched the notebook baseline before synchronization.
- Next action: maintainer verifies live LCD states, idle hint, disable behavior and touchscreen push-to-talk before acceptance, commit and push. WW-10 is touchscreen configuration.

## 2026-12-06 — WW-09 — Manual retest unblocked

- The maintainer reported that the wake-ready prompt did not arrive. The listening service acknowledged enable but had no capture process or resource wait. The previous synthetic LCD test had emitted global TTS speaking without its matching idle transition, leaving the wake worker paused.
- Restored idle with a local MessageBus event after confirming no active playback. A separate subscriber received the correlated wake-ready event within its 25 s verification window. No runtime code changes were needed.
- Next action: continue visual/manual acceptance with the capture already enabled.

## 2026-12-06 — WW-09 — Manual acceptance

- Status: maintainer reported successful visual/manual testing and explicitly accepted WW-09.
- Evidence: the six runtime and test files on the Pi matched the notebook by checksum. LCD logs included a complete live activation, listening, processing, speaking and idle sequence. The prior regression suite passed 195 tests.
- Delivery: commit and push the accepted WW-09 changes before implementation of WW-10.

## 2026-12-06 — WW-10 — Touchscreen configuration started

- Status: maintainer authorized WW-10 on clean feature/wake-word at 7df1f50.
- Baseline reconciliation: publishing WW-09 first encountered remote commit fa86746, which adds post-Genesis roadmap documentation. Rebased the unpublished WW-09 commit over it and verified the push without overwriting the remote change.
- Scope: persist wake enablement and a supported alias in existing STT preferences, apply changes live from the touchscreen, and restore the preference when the listening process starts. Keep default activation off for older configurations.

## 2026-12-06 — WW-10 — Touchscreen configuration deployed

- Status: implemented and synchronized under the approved workflow; manual acceptance pending.
- Decision: extend STT configuration with backward-compatible wake_enabled=false and wake_alias=lume defaults. Offer Lumi and Luna as controlled touchscreen choices and use the existing atomic writer. The local service reloads saved preferences on MessageBus notification and startup. Mode changes cancel the previous capture session before starting the new one. CLI mode overrides are runtime-only.
- Files: config/stt.example.json, scripts/lumi-display.py, scripts/lumi-listening-service.py, scripts/lumi-voice-cli.py, scripts/lumi-wake-word-probe.py, stt/config.py, stt/service.py, stt/wake_capture.py, ui/controller.py, ui/screens/stt.py, ui/stt_controller.py, ui/wake_status.py, tests/test_stt_config.py, tests/test_stt_service.py, tests/test_wake_display.py, tests/test_wake_settings.py, docs/CURRENT-STATE.md and this journal.
- Verification: WSL passed 7 STT config and 5 wake display tests. Standard Pi suite passed 201 tests in 3.108 s, covering touchscreen saves and serialized live alias changes. Listening and Display restarted and reached ready. Native Vosk built both grammars. A first standalone render command lacked the system Pillow path; retry with PYTHONPATH=/usr/lib/python3/dist-packages rendered at 480×320 and verified the correlated reload applied the Pi's existing disabled preference. No personal device preferences were edited by the agent.
- Baseline: notebook 7df1f50. Pi HEAD e769002 with prior verified overlays, and 15 updated tracked paths checked byte-for-byte against the notebook baseline before transfer.
- Next action: maintainer tests touchscreen enable/disable, alias selection, push-to-talk and saved-mode startup behavior before acceptance, commit and push. WW-11 follows.

## 2026-12-06 — WW-10 — Manual acceptance

- Status: maintainer reported expected touchscreen and wake behavior and explicitly accepted WW-10.
- Evidence: the Pi journal showed live mode changes, successful wake-triggered STT and manual STT. The prior Pi suite passed 201 tests; no runtime changes were needed for acceptance.
- Delivery: commit and push the accepted changes before starting WW-11 provisioning.

## 2026-12-06 — WW-11 — Provisioning started

- Status: maintainer authorized WW-11 after accepting WW-10, published at 1c61112.
- Baselines: LUMI feature/wake-word at 1c61112. Found the alpha.8 STT installer in the separate lumi-config repository at a51197b (origin/feature/provisioning-baseline), not in its main branch.
- Scope: pin the accepted LUMI candidate, reuse the existing Vosk and listening unit, verify both wake grammars, and preserve local preferences and the power/installation safeguards. Test provisioning without applying it over the active Pi.

## 2026-12-06 — WW-11 — Provisioning candidate staged

- Status: implemented in lumi-config on feature/ww-11-wake-provisioning starting at a51197b. Manual acceptance pending. Staged on the Pi in /home/lumi_admin/lumi-config-ww11 without applying the installer to its active installation.
- Decision: pin the WW-10-accepted LUMI SHA 1c61112. Reuse the alpha.8 Vosk dependencies, model, hashes and existing listening unit. Verify native wake grammars and preserve local STT preferences; create mode-0600 defaults atomically only when absent. Preserve power preflight and deployment safeguards.
- Files: lumi-config installers/stt.sh, manifests/versions.env.example, scripts/verify-stt-runtime.py, tests/smoke.sh, tests/test_verify_stt_runtime.py, README.md, docs/installation.md, docs/stt.md and docs/validation.md; LUMI docs/CURRENT-STATE.md and this journal.
- Verification: LUMI STT constraints SHA-256 matches the pinned artifact manifest. The initial lumi-config smoke was blocked by a stale step-order assertion from before STT was added; updated the assertion. `bash tests/smoke.sh` passed on WSL and Pi, including three atomic-seeding tests. A native Pi fixture run of verify-stt-runtime.py --seed-config created disabled Lumi defaults and retained enabled Luna fixture bytes on replay. The live STT configuration checksum remained identical.
- Hardware evidence: systemctl reported the existing listening unit enabled/active. After authorized restart it restored saved wake enabled with alias lume, PID 35661 had an arecord child and the USB capture device resolved. A previous ALSA error was present before restart; the new process opened capture. vcgencmd returned throttled=0x50000; no full installation was attempted. Clean-media validation remains pending.
- Next action: maintainer verifies hands-free activation and spoken response after restart without the CLI, then accepts before commit/push. WW-12 follows.

## 2026-12-06 — WW-09-LCD — Home wake hint position

- Status: maintainer authorized a targeted home-screen layout adjustment while WW-11 acceptance remains pending.
- Scope: align the existing wake-ready hint below the LUMI title on the 480×320 home screen. Preserve the readiness condition, selected name and touch controls. Notebook baseline 1c61112; the Pi copy of ui/controller.py matched before synchronization.

## 2026-12-06 — WW-09-LCD — Home layout deployed

- Changed ui/controller.py to anchor the wake hint at (24, 51), below the LUMI title. Existing wake readiness and STT gating remain in effect.
- Verification: 23 navigation/wake display tests passed on the Pi. A render comparison confined the changed pixels to (25, 45, 102, 59) and found no hint when STT was disabled. Synchronized the layout and restarted only lumi-display.service.
- Next action: maintainer confirms the physical screen layout. WW-11 retains its separate manual acceptance.

## 2026-12-06 — WW-09-LCD — Visual acceptance

- Status: maintainer confirmed the repositioned home-screen wake prompt is visible and accepted the layout.
- Delivery: commit and push the accepted LCD adjustment. WW-11 remains pending its own acceptance.

## 2026-12-06 — WW-12 / WW-13 — Validation started

- Status: maintainer authorized both validation activities. Notebook baseline 0180839. WW-11 remains provisioned for its own acceptance.
- Scope: measure real idle/wake resource use, exercise a reproducible native Vosk corpus, check per-service network restrictions, and verify as much of offline operation as possible over SSH. Physical disconnection requires maintainer participation because SSH is currently on Wi-Fi.

## 2026-12-06 — WW-12 — Controlled benchmark measured

- Status: first controlled Pi resource and synthetic corpus measurements complete. Manual acceptance and live performance qualification pending.
- Verification: 44 s per mode, 23 PSS samples per mode. CPU from systemd unit accounting was 0.030% with wake off and 4.028% with wake on. Median main-process PSS was 43634 and 121468 KiB, a 76.01 MiB increase. Disk swap was zero during both windows; zRAM was in use. Enable-to-ready was 4.347 s. A separate capture process sample was 1114 KiB PSS.
- Reproducible native corpus: benchmarks/wake-word-controlled.py ran under the Pi STT interpreter with Vosk 0.3.45 and generated eSpeak NG audio in memory. Detected 9/9 synthetic positives, rejected 17/18 negatives, and produced 300 ms audio-time latency. One synthetic negative activated. Daily false alarms, natural speech accuracy and live latency remain pending. Memory exceeds the initial 50 MiB target.
- Files: benchmarks/wake-word-controlled.py, docs/BENCHMARKS.md, docs/CURRENT-STATE.md and this journal. No runtime changes.

## 2026-12-06 — WW-13 — Network boundary and local services checked

- Status: connected validation complete; physical offline boot and microphone acceptance pending.
- Evidence: systemctl showed MessageBus, Core, Listening, Speech, Display and Ollama active and configured with localhost allow and any deny. A transient systemd unit with equivalent policy reached the controlled loopback TCP endpoint and failed to reach the controlled non-loopback IPv4 endpoint; unrestricted control reached both. Removed the temporary probe. No network interfaces or installed units were changed.
- Verification: injected two correlated fixed test utterances over loopback. The Identity and local Ollama paths reached successful TTS completion in 7.724 s and 28.164 s. Verified 28 synchronized runtime and test files against notebook commit 0180839. Standard Pi regression command passed 201 tests in 3.276 s.
- Next action: maintainer boots the Pi physically disconnected and tries wake, a local fallback, playback and push-to-talk before reconnecting for journal review. No WW-12 or WW-13 acceptance or release advanced.

## 2026-12-06 — LCD pre-release — Icon-only microphone control

- Status: maintainer authorized a home-layout adjustment before WW-14.
- Scope: replace the labeled Falar control with a microphone icon, move it immediately left of settings and keep the visible button and push-to-talk hitbox aligned. Notebook baseline 0180839; the Pi controller matched before transfer. Pending WW-11/12/13 acceptance remains separate.

## 2026-12-06 — LCD pre-release — Icon-only control deployed

- Status: implemented, synchronized and ready for visual/manual acceptance. Updated ui/controller.py and CURRENT-STATE.md.
- Verification: 23 Pi navigation and wake display tests passed. A Pi render and touch-zone check confirmed the microphone icon/idle colors, distinct settings hitbox and removal of the old central touch target. Restarted Display only and verified it active.
- Next action: maintainer confirms icon placement and push-to-talk on the LCD before publishing the layout update.

## 2026-12-06 — WW-14 — Release preflight and draft notes

- Status: maintainer requested WW-14. Prepared unreleased notes and checked release readiness. Publication awaits unresolved manual acceptance and offline/performance disposition.
- Baseline: notebook published feature/wake-word at 0180839, with the pending LCD adjustment and benchmark working files. Remote main 45a1348; no v0.7.0 tag. VERSION 0.6.0.
- Verification: Pi standard regression suite passed 201 tests in 3.121 s on the current candidate. WSL lumi-config smoke passed, including three configuration seeding tests. Read-only SSH confirmed six active core units and the unchanged boot since 2026-12-02. Journal showed a wake/STT completion after the WW-11 service restart. No new physical disconnected test or manual acceptance was supplied.
- Files: CHANGELOG.md, docs/CURRENT-STATE.md and this journal. No version bump, merge, tag or publication.
- Next action: collect the physical acceptance of the microphone control and provisioning, complete the disconnected boot check, and agree on disposition of the observed RAM excess and remaining performance gaps before release.

## 2026-12-06 — WW-14 — Publication audit blocked

- Status: maintainer authorized the complete v0.7.0 release and instructed that publication stop for unresolved homologation. Updated candidate README, changelog, roadmap status, limitations and current state. Future milestones and the TD-005 v1.0.0 deferral were preserved.
- Refs: LUMI local and origin feature/wake-word at 0180839, remote main at 45a1348, no v0.7.0 tag; main is an ancestor of feature/wake-word. lumi-config local WW-11 branch based on a51197b with unpublished files; remote provisioning baseline at a51197b and main at c71acb3. The local installer pins 1c61112 and the remote baseline pins 1685b83. Verified the local STT constraints checksum and the published LCD driver ref.
- Verification: standard Pi regression passed 201 tests in 3.083 s. Pi and notebook matched the checksums of 29 changed runtime, test and benchmark files. `bash tests/smoke.sh` passed on WSL and Pi, and native `verify-stt-runtime.py --lumi-root` passed both grammars on the Pi. Targeted candidate/history scan returned no secret, private-address or temporary artifact hits. The Pi remains in its December 2 boot; no new disconnected evidence.
- Blockers: WW-01/WW-02 have historical decision records rather than standalone acceptance records. WW-04–WW-10 acceptance is documented. WW-11 and the later icon-only layout await explicit acceptance. WW-12 RAM exceeds target, and live metrics/disposition are pending. WW-13 physical offline validation remains pending.
- Next action: collect manual and offline evidence, resolve the benchmark disposition, and align lumi-config with the final candidate SHA. VERSION, main, tags and GitHub Release were held.

## 2026-12-06 — WW-13 / WW-14 — Maintainer offline result

- Status: maintainer reported successful Ollama operation without network and a 701 MB RAM reading. Functional offline operation is maintainer-reported. Disconnected boot remains unverified.
- Read-only verification: the Pi journal showed completed wake, STT, Ollama inference and TTS cycles, but `uptime -s` and `journalctl --list-boots` still showed the December 2 boot. The post-reconnection `free -m` reported 711 MiB in use; `/proc/swaps` reported 9328 KiB on disk, outside the WW-12 controlled windows. No raw utterances recorded.
- Next action: confirm whether the reported test included a reboot with both network paths down and resolve the benchmark memory disposition before publishing. No release refs changed.

## 2026-12-06 — WW-13 LCD — Wi-Fi control started

- Status: maintainer requested a touchscreen Wi-Fi control because the display has no terminal. Pi boot advanced to 13:53, but NetworkManager connected during that boot. A fully disconnected boot is still pending.
- Scope: use the existing NetworkManager provider and the current Wi-Fi radio state, with an LCD affordance to turn it off and back on. An SSH permission query reported enable-disable-wifi=no. A narrow Polkit rule was prepared for review; installing the rule on the Pi requires explicit approval. Existing SSH access is left enabled during code deployment.

## 2026-12-06 — WW-13 LCD — Wi-Fi control deployed

- Status: touchscreen control implemented and synchronized. The maintainer explicitly authorized installing its Polkit rule on the Pi. Physical toggle/boot acceptance is pending.
- Files: ui/controller.py, ui/providers/network.py, ui/screens/network.py, tests/test_network.py, deploy/polkit/49-lumi-wifi.rules.in, docs/CURRENT-STATE.md and this journal.
- Decision: use NetworkManager radio state and a bounded nmcli toggle. Authorize only enable-disable-wifi for the display account in the protected lumi-display.service. The installed Polkit returned an empty system-unit attribute, so the rule verifies the kernel service cgroup and NoNewPrivs bit when this attribute is unavailable. The rule is installed on the Pi; no automatic provisioning change was made.
- Verification: after correcting an incomplete unit-test fixture, Pi regression passed all 205 tests in 3.121 s. Restarted Display and verified Polkit authorization with pkcheck for the actual Display PID, and denial for the SSH session. Display and NetworkManager remained active and Wi-Fi enabled. No reboot or radio transition was triggered remotely.
- Next action: maintainer turns Wi-Fi off and back on using the LCD, then boots with Wi-Fi off and verifies voice operations before reconnecting for logs.

## 2026-12-06 — WW-13 LCD — Offline manual test reported successful

- Status: maintainer reported the test passed with Wi-Fi off and accepted the touchscreen network control. Runtime boot evidence awaits reconnection.
- Verification: the post-test read-only SSH probe returned no route to host. There is no newly verified boot ID or service timeline. Updated CURRENT-STATE.md and this journal locally; Pi sync is pending connectivity.
- Next action: collect the boot, NetworkManager and correlated voice timestamps after Wi-Fi is restored, then resolve the remaining WW-14 acceptance and performance disposition.

## 2026-12-06 — WW-13 — Offline voice verified after reconnection

- Status: physical voice interaction with Wi-Fi disabled verified on the reference Pi. Cold boot with Wi-Fi already off remains pending.
- Journal evidence: boot at 13:53 with Wi-Fi enabled. NetworkManager disabled Wi-Fi at 14:26:45. Wake detected at 14:27:01, STT completed at 14:27:14, local Ollama inference completed at 14:28:04, and TTS completed at 14:28:19. Wi-Fi was enabled at 14:29:26. All timestamps are Pi local time. No raw utterances recorded.
- Next action: turn off Wi-Fi and reboot before reconnecting, then test one wake-driven response. Review the new boot chronology and benchmark disposition before publication.

## 2026-12-06 — WW-13 — Disconnected boot accepted

- Status: maintainer confirmed the reboot test and expected operation. Verified against the current Pi boot journal after restoring Wi-Fi.
- Evidence: first boot entry 14:32:18 local time; NetworkManager started with Wi-Fi disabled at 14:32:29. Listening was ready at 14:32:55. Wake at 14:35:54, STT at 14:36:07, local Ollama completion at 14:36:54, and TTS at 14:36:56 all preceded Wi-Fi enable at 14:37:09 and connectivity at 14:37:17. No utterance text recorded.
- Next action: resolve the WW-12 performance disposition and outstanding LCD/provisioning acceptance before the version bump and publication. No release refs advanced.

## 2026-12-06 — Feature branch synchronization

- Status: maintainer explicitly asked to commit the current LUMI changes and pull upstream to unblock a local README merge. This commit preserves the candidate and validation work; release approval remains a separate decision.
- Baseline: local feature/wake-word at 0180839, upstream at 8de5c3f. The two upstream commits add and resize the approved logo. The local README changes document the development candidate under Current version.
- Verification: git diff --check passed. The latest recorded Pi regression remains 205 tests because upstream changes are limited to the README and logo. Replay the local commit over upstream and verify both edits are present.

## 2026-12-06 — WW-11 — Acceptance and provisioning publication

- Status: maintainer explicitly confirmed testing and acceptance and authorized publication. Published the lumi-config branch feature/ww-11-wake-provisioning at 5f6a98d. Its candidate pin is the published WW-10 LUMI commit 1c61112; the final v0.7.0 pin remains a release task.
- Verification: `bash tests/smoke.sh` passed again on WSL, including three seeding tests. The prior Pi native checker and isolated configuration preservation checks passed, and the disconnected boot demonstrated recovery of the saved wake preference. Clean install on separate media remains unverified.
- Files: lumi-config provisioning implementation and validation documentation, plus LUMI CURRENT-STATE.md, CHANGELOG.md and this journal. LUMI release refs remain unchanged.

## 2026-12-06 — Artwork variants published

- Status: maintainer authorized publishing three untracked artwork files. Published them on feature/wake-word at 000ee21. Windows download sidecars were excluded and are ignored under assets/.
- Verification: inspected file types and dimensions, checked the staged diff, and verified the remote ref. Used an isolated worktree to publish artwork without pushing the unpublished runtime candidate. Rebased the two existing local commits onto the updated branch. No runtime changes or regression rerun.
- Next action: retain the existing release acceptance gates.

## 2026-12-06 — WW-14 — Final development release authorized

- Status: maintainer authorized closing v0.7.0 after the WW-11 acceptance, verified offline boot and prior disclosure of memory and live performance limits. Publish as a development milestone.
- Verification: final Pi regression passed 205 tests in 3.295 s. Earlier audits verified the two wake grammars, provisioning smoke tests, controlled benchmark and disconnected wake-to-TTS operation. No new runtime implementation in the version bump.
- Delivery: advance VERSION, align lumi-config to the exact application commit, fast-forward main without overwriting remote history, and publish the annotated v0.7.0 tag and GitHub Release. Preserve future roadmap milestones and the TD-005 deferral.

## 2026-12-06 — WW-14 — Release published

- Status: GitHub Release v0.7.0 published as a development pre-release. GitHub reports isDraft=false and isPrerelease=true.
- Delivery: fast-forwarded application main and published the annotated tag atomically. Both resolve to LUMI commit 91774485b47742b592bcaa33853872dc69e7ade1. The published lumi-config branch pins that SHA at commit 7207690bcf8aee38fdecbf8505243845bf0efd8c.
- Evidence: 205 Pi tests in 3.295 s, successful physically disconnected boot and voice response, and passing lumi-config smoke and pinned checksum verification. Known benchmark limitations, separate-media clean installation and the TD-005 deferral remain documented.
- Next roadmap milestone: v0.8.0 Memory & Context.

## 2026-12-06 — v0.8.0 — expanded planning

- Status: maintainer approved documenting user profiles, personal/shared memory and speaker identification alongside original memory scope.
- Scope: 55 planned tasks and acceptance criteria in MEMORY-CONTEXT.md. Harness, tools and MCP remain v0.9.0; identity/context contracts in v0.8.0.
- Decisions: local autonomy mandatory; voice match is not authentication; SQLite and Vosk speaker model remain candidates requiring ADR/benchmark approval. Manual profile fallback mandatory.
- Files: MEMORY-CONTEXT.md, ROADMAP.md, ARCHITECTURE.md, AGENTS.md, CURRENT-STATE.md and this journal.
- Verification: documentation only; no runtime tests, hardware changes or release. Next: read-only MEM-01/USR-01/SPK-01 review, baseline and ADR proposal.
- Baseline: e14f284bd08211ffeb8556f4b4213644a0634227.

## 2026-12-06 — MEM-01/02, USR-01, SPK-01 — v0.8.0 kickoff

- Status: maintainer authorized sequential implementation and incremental commits/push. SQLite and the Vosk candidate are conditional on hardware viability. Product acceptance and release remain separate.
- Git: fetched origin and created feature/memory-context at a6de964 from the synchronized feature/wake-word with a clean notebook tree. Pi checkout e769002 has existing v0.7.0 overlays; preserved.
- Decisions: ADR-MEM-001 and ADR-USR-001 define SQLite storage, scoped history and the local authentication boundary. No runtime integration or service changes in this increment. Vosk 0.3.45 supports attaching the Apache-2.0 vosk-model-spk-0.4 candidate to the existing recognizer. Synthetic speaker evaluation is separate from accuracy validation.
- Verification: Pi `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests` passed 205 tests in 3.367 s. An initial run using ovos312 with system PYTHONPATH yielded four incompatible Pillow imports; the documented ovos environment resolved them. Pi `benchmarks/memory-context-storage.py`: SQLite 3.54.1 with FTS5 available, 10,000 rows in 2,965,504 bytes, one batch in 163.911 ms, 200 indexed scoped queries at p50 0.131 ms and p95 0.154 ms. Synthetic storage probe only.
- Files: ADR-MEM-001, ADR-USR-001, storage benchmark, CURRENT-STATE.md and this journal.
- Next: paired speaker probe and versioned storage/profile foundations.

## 2026-12-06 — SPK-02/03 — Initial benchmark stopped

- Status: blocked pending a comparable single-model physical run. Candidate Vosk speaker model was authorized conditionally and never loaded by this benchmark.
- Verification: `benchmarks/memory-context-speaker.py` with the existing Vosk environment, e769002 with v0.7.0 overlays and live services. The baseline subprocess duplicated the acoustic model. File swap rose from 2,564 to 34,996 KiB and available RAM dropped to 35 MiB. Only the benchmark process was terminated; 161 MiB available afterward. Removed temporary model and script. No accuracy, incremental PSS or latency recorded.
- Decision: ADR-SPK-001 defers engine selection. Continue independent profile and memory work. Next speaker action: compare baseline and candidate with a single resident acoustic model in a controlled run.

## 2026-12-06 — USR-02/04/05/08, MEM-03–06 — Storage and profile foundations

- Status: isolated implementation and automated regression validated. The administrator guard is present; local CLI and LCD transport are pending. No deployment or manual acceptance.
- Decisions: versioned SQLite schema under mode-0700/0600 paths, foreign keys, transactional migrations, hashed expiring channel sessions and stable IDs. History is opt-in, binds conversation to the authenticated session, scopes reads and writes, deduplicates by request and role, and removes retained data when consent is withdrawn. Guest cannot create durable records.
- Files: lumi_memory/storage.py, profiles.py, history.py and tests/test_memory_storage.py.
- Verification: notebook `python3 -m unittest discover -s tests -p test_memory_storage.py` passed 7 tests. Pi ran the 205 existing tests plus the 7 isolated candidate tests against the existing v0.7.0 overlays using the documented ovos environment: 212 passed in 5.808 s. No active runtime files changed.
- Next: scoped durable facts, household grants, bounded context and trusted profile interfaces.

## 2026-12-06 — USR-03/07/09/10/12/13, MEM-07–13/18–21 — Scoped memory and local controls

- Status: incremental implementation and isolated automated verification. Product integration, interactive validation and acceptance are pending.
- Added explicit typed facts/preferences with provenance, indexed scoped retrieval, bilateral household membership and per-record grants, grant invalidation on correction, revocation, record/profile/history deletion, bounded in-memory turns and a conservative 160-byte optional context budget. No automatic extraction or model-based summary is enabled. The local terminal command separates OS-backed profile administration via sudo validation from password-authenticated private operations and requires confirmation for destructive commands.
- Files: lumi_memory/profiles.py, history.py, memory.py, context.py, scripts/lumi-user, test_memory_storage.py, test_memory_context.py and the version documentation.
- Verification: WSL `python3 -m unittest discover -s tests -p 'test_memory*.py'` passed 12 tests; `scripts/lumi-user --help` succeeded. Pi discovered the 205 baseline regressions with the same installed ovos interpreter and added the 12 candidate tests from a temporary isolated directory: 217 passed in 9.406 s. No interactive sudo validation or service changes.
- Blocker for private integration: existing fallback emits response text onto shared MessageBus and the speech path caches generated audio; UUIDs do not authorize observers or replay. Display uses NoNewPrivileges; authenticated administration cannot use the CLI's sudo path from inside that service. Preserve current services until a trusted transport and enrollment flow are agreed. Retention purges on accesses that write; backups and inactive-device retention need separate treatment.
- Next: secure local handoff and display enrollment design, paired single-model speaker feasibility, then physical acceptance and provisioning.

## 2026-12-06 — USR-06/11, MEM-17 — Local LCD controls

- Status: added opt-in LCD candidate using `LUMI_MEMORY_DATABASE`; physical touch and live units not exercised. Added single-use enrollment issued via the existing administrator CLI. Login, secret masking, expiry, context clearing during voice interaction and confirmed record deletion stay local to the display and never use MessageBus. No unit or provisioning modifications.
- Decisions: preserve NoNewPrivileges, use schema migration 2, require consent before retaining history or sharing. ADR-MEM-002 separately proposes an authorized private interaction path. No personal data sent through OVOS/TTS.
- Files: profiles.py, storage.py, scripts/lumi-user, scripts/lumi-display.py, ui/controller.py, ui/memory_controller.py, ui/screens/memory.py, regression tests and design/state docs. The speaker probe now stops at low available memory or material file-swap growth.
- Verification: 12 storage and 3 context tests passed on the notebook. Physical Pi in a temporary candidate checkout, with its existing speech config linked and its ovos environment, ran `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests`: 222 passed in 11.382 s. Includes two simulated touch tests and 480×320 rendering. Initial fixture mistakes (module resolution against the installed checkout, and the network test's controller constructed without initialization) were corrected. No live LCD device I/O in this test.
- Next: get authorization for controlled reference-Pi validation of the display candidate and approve the private transport ADR. Arrange a speaker comparison with one acoustic model and consenting participants. Release and provisioning are pending.

## 2026-12-06 — MEM-15/16, USR-08/09 — Automatic selection and protected handoff boundary

- Status: maintainer clarified and authorized continued implementation of automatic selection. Tested policy and pre-publication STT hook are isolated; the installed units retain the existing route.
- Decisions: match a calibrated speaker candidate against the authenticated LCD session; ask for local authentication if the candidate has no matching session. Route unrecognized utterances to guest and clear previous context. Only an explicit guest classification releases text to OVOS when the local dispatcher is configured. Reject duplicate and stale requests, revalidate authorization before accessing or presenting memory, and suppress sensitive errors on private dispatch.
- Files: ADR-MEM-002, MEMORY-CONTEXT.md, stt/service.py, lumi_memory/voice.py, voice and listening tests, and current state.
- Verification: four isolated voice-policy tests passed on the notebook. The physical Pi ARM64 ovos interpreter ran 229 tests in 14.234 s against the temporary complete candidate, including guest dispatch, suppressed private events, redacted errors, stale turns and revocation. Neither automatic identification nor physical private LCD output was exercised.
- Remaining: protected IPC, integration with verified playback/display, consented speaker calibration, and physical acceptance. The maintainer authorized a short listening-service maintenance window for the paired feasibility probe.

## 2026-12-06 — SPK-02/03, MEM-16 — Maintenance benchmark and protected local dispatch

- Status: authorized listening-service maintenance completed. Short paired resource measurements obtained, long-vector probe stopped by RAM guard. Speaker adoption remains gated in ADR-SPK-001. Protected socket client and IPC framing are tested in isolation; no runtime deployment.
- Hardware evidence: disabling runtime wake alone left STT control below the headroom threshold. Restored configured wake. With the listening unit stopped, the full synthetic control timed out after 105 s. The subsequent `--quick` comparison loaded one acoustic model per process, measured 181,445 vs 194,564 KiB PSS and 15,581.2 vs 15,939.2 ms median elapsed, with unchanged 6,028 KiB file swap. The candidate produced no vectors on two short clips. A separate `--vector` run stopped at 62,748 KiB available, with zero file-swap growth, before finishing the longer clip. The listening unit was confirmed active after each window. Temporary candidate archives and models removed from the Pi.
- Decisions: bounded Linux packet socket with private directory/socket permissions and same-UID peer verification on both ends. Request and phase must match before classified guest text can reach OVOS. No same-UID sandbox guarantee. Keep the receiving coordinator and runtime activation pending until the identity and private-output gates can be verified.
- Files: benchmarks/memory-context-speaker.py, lumi_memory/voice_ipc.py, voice_dispatch.py, tests/test_memory_voice_ipc.py and benchmark/ADR/state documentation.
- Verification: eight voice-policy and socket tests passed on the notebook. Pi `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests` in the isolated candidate passed 233 tests in 14.364 s. This did not exercise live private interactions or calibrated speakers.
- Next: decide if the current Pi memory envelope supports another controlled speaker configuration. Keep manual profile controls available and complete coordinator/physical private-output validation independently of automatic recognition.

## 2026-12-07 — USR-06/11, MEM-17 — LCD candidate enabled for physical acceptance

- Status: maintainer authorized LCD activation and restart. Physical touch acceptance pending.
- Pi: checkout e769002 with existing overlays. Verified both files to be replaced matched the wake-word baseline and backed them up. Synchronized the de7d7a6 LCD files, local memory package and profile CLI without changing the checkout revision.
- Configuration: temporary runtime display override enables LUMI_MEMORY_DATABASE in private state outside Git. Directory mode 0700, database mode 0600. Override expires on reboot. The existing systemd unit and the listening and speech services stayed in place.
- Verification: on the Pi, the provisioned ovos interpreter rendered both settings and memory at 480×320 and entered the memory page via simulated touch. After restart, verified source checksums, active display PID 15440 with the expected environment, idle journal state and connected ADS7846 touch. Listening and speech also active.
- Next: maintainer verifies the menu and profile flow on the physical LCD before acceptance.

## 2026-12-07 — USR-06 — Simplified enrollment for LCD acceptance

- Status: maintainer requested a ten-minute code, on-screen terminal guidance, validation before password entry and a single visible password entry. Deployed to the authorized Pi LCD test instance. Physical acceptance pending.
- Decision: keep the 12-digit code and existing attempt limit. Show the profile name only after successful validation and recheck code validity at creation. Existing profile login still masks passwords.
- Verification: 12 focused storage tests passed in WSL; 234 ARM64 regression tests passed in 14.291 s using the Pi ovos interpreter in a temporary candidate checkout. Tests cover ten-minute expiry, invalid-code handling, help text and visible password entry.
- Deployment: Pi HEAD e769002 with prior LCD overlay. Backed up and synchronized profiles.py, memory_controller.py and screens/memory.py after checking baseline hashes. Post-copy hashes matched the notebook. Restarted only the LCD service and confirmed active PID 16128.
- Next: maintainer generates a fresh code and validates the revised flow on the touchscreen before committing.


## 2026-12-07 — USR-06 — LCD enrollment accepted

- Status: maintainer reported successful manual testing and accepted the revised profile enrollment on the physical LCD.
- Evidence: the accepted Pi overlay is the candidate described in the preceding entry, with 234 ARM64 regression tests. No new automated run was needed for this acceptance record.
- Delivery: commit and push the accepted enrollment changes to feature/memory-context under the authorized workflow. The display continues to use the temporary homologation override.

## 2026-12-09 — BT-AUDIO-01 — Integração básica ALSA/A2DP

- Escopo autorizado: saída TTS Bluetooth opcional no ciclo atual, com provisionamento opt-in. Gestão de dispositivos continua na v1.2.0.
- Inspeção SSH somente leitura: Pi aarch64, HEAD e769002 com overlays locais, BlueZ e BlueALSA ativos, PCM `lumi_speaker` listado, caixa emparelhada e conectada e microfone USB UACDemoV10 detectado. A aplicação ainda seleciona Headphones.
- Decisão: reutilizar `config/audio.json`, PCM ALSA nomeado, subprocessos limitados e lock de áudio. Preservar configuração do sistema e alterações de memória em andamento. Testes de integração e homologação do candidato pendentes.
- Implementação concluída em `speech/playback.py`, `speech/process.py`, `speech/cue.py`, `ui/providers/audio_config.py` e `scripts/lumi-speech.py`. O TTS sonda o endpoint A2DP, usa reconexão limitada e, quando configurado, fallback durante a preparação. O lock cobre o buffer residual; o bip verifica sem reconectar. Decisão em ADR-AUD-001. Em lumi-config foram atualizados instalador, manifesto local, doctor e guias.
- Verificação final: 8 testes Bluetooth e 1 teste de bip no notebook. A suíte local passou de 172 para 180 testes, com os mesmos 10 erros de ambiente (Pillow, OVOS, evdev e configuração provisionada). A suíte no Pi, no venv OVOS e em cópia temporária do workspace baseado em 474ce4d, passou 247 testes em 16,592 s. `bash tests/smoke.sh` passou em lumi-config, inclusive 3 testes do verificador STT. O provisionamento simulado confirmou pacotes/serviços opt-in, seleção independente e preservação byte a byte do JSON ao repetir.
- Hardware: em cópia temporária sem sudo, candidato completou `aplay` em `lumi_speaker` com WAV mono a 16 kHz, estéreo a 48 kHz e Piper/eSpeak mono a 22.050 Hz. A seleção de captura permaneceu UACDemoV10. Medições de processos em BENCHMARKS.md. O checkout do Pi manteve o JSON de produção com Bluetooth desativado e speech/listening ativos.
- Próximo passo: aplicar o candidato no Pi e executar o roteiro com confirmação auditiva, ciclo wake/STT/Ollama/TTS, ausência de autoativação, teste de caixa desligada, religamento e persistência após reboot. Sem commit, push, tag ou release.

## 2026-12-09 — BT-AUDIO-01 — Saída habilitada para homologação

- O mantenedor autorizou ativar a saída Bluetooth e reiniciar os serviços. Pi em e769002 com overlays. Os cinco arquivos de runtime tinham hashes iguais à baseline local antes da cópia e hashes iguais ao candidato depois.
- Backup do JSON e dos cinco arquivos em `~/lumi-audio-backup.vUxZWv` no Pi. Seção Bluetooth habilitada com `lumi_speaker`, duas tentativas de reconexão, cauda de 300 ms e fallback desativado. Entrada UACDemoV10 preservada.
- `python3 scripts/lumi-speech.py --check-output` confirmou o PCM. Um teste eSpeak mono de 22.050 Hz concluiu pelo player após reiniciar os serviços; Speech e Listening ficaram ativos. Escuta física do teste, fluxo ponta a ponta e reconexão após desligamento/reboot dependem de homologação.

## 2026-12-12 — BT-AUDIO-01 — Teste de ponta a ponta confirmado

- O mantenedor confirmou que os testes de voz de ponta a ponta no Raspberry Pi passaram e que a caixa Bluetooth está funcionando. Ele autorizou registrar o resultado na documentação. A data é a da confirmação.
- A confirmação vem do teste físico relatado pelo mantenedor. Não houve nova execução de testes, acesso ao Pi ou mudança de código, configuração ou release nesta atualização. A revisão instalada e os resultados específicos de reconexão após religar a caixa ou reiniciar o Pi não foram detalhados no relato.
- Registro atualizado também em [CURRENT-STATE.md](CURRENT-STATE.md). Este aceite é do fluxo de voz com a caixa Bluetooth e não altera os demais critérios da v0.8.0.
