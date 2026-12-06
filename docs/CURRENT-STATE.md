# LUMI Genesis — Current state

Updated: 2026-12-06. Read with [project memory](PROJECT-MEMORY.md) and [agent instructions](../AGENTS.md).

## Release and branch

- VERSION: 0.6.0; v0.6.0 STT development release published.
- Target: v0.7.0 Wake Word, activation name "Lumi".
- Active branch: feature/wake-word.
- Last pre-governance baseline: e3782fd (microWakeWord selection, now superseded by ADR-WW-003). Use git rev-parse HEAD for actual current commit.
- WW-04 implemented and synchronized to the Pi as working-tree changes on e769002. The full Pi suite and a native Vosk smoke test passed. The maintainer accepted WW-04 after the end-to-end touchscreen test.

## Development access

- Codex runs on the notebook in WSL Ubuntu-24.04.
- Read-only SSH preflight verified `ssh lumi` as lumi_admin on aarch64. The Pi checkout was clean at e3782fd before the authorized synchronization.
- Remote checkout: /home/lumi_admin/lumi.
- Use the read-only connection and revision check in [DEVELOPMENT.md](DEVELOPMENT.md#remote-development-via-ssh) before hardware work. The Pi was fast-forwarded to e769002 and received the WW-04 working-tree files.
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

## WW-04 — Shared Vosk model provider

`create_engine(config, model_provider=provider)` opts into sharing one cached acoustic model per provider. Without injection, each STT engine owns its model and releases it on close. Active recognizers retain their model across cache replacement or engine close. The provider validates restricted grammar against the loaded model vocabulary before constructing a recognizer. Capture, UI and service entry points retain their existing behavior.

WSL verification: 7 focused provider tests and 11 existing STT tests passed. Full discovery ran 126 tests with the same seven environment errors reproduced on e769002 (119 tests): missing Pillow, ovos_bus_client, the native touch module and provisioned config/speech.json. On the Pi, 170 regression tests passed in 1.814 s using the provisioned OVOS environment. A separate Vosk 0.3.45 smoke test used one second of generated PCM silence at 16 kHz to exercise both recognizers, reject an out-of-vocabulary grammar and verify that the restricted decoder still worked after closing STT.

Manual acceptance on the Pi succeeded after correcting the microphone and playback selections. The journal records completed STT at 09:35:48 and successful Piper playback with return to idle at 09:35:55. The maintainer explicitly accepted WW-04. Next implementation milestone: WW-05, the VAD wake detector.

## WW-05 — VAD wake detector

Implemented, synchronized to the Pi, and accepted by the maintainer after the manual probe. The detector uses the WW-04 provider, existing 20 ms VAD frames and pre-roll, an exact completed-segment match against the configured alias (default `lume`), 300 ms trailing silence, and a 3 s segment limit including pre-roll. It re-arms after the VAD boundary and supports cancellation. The standalone probe uses bounded inference and audio lock ownership and does not publish events or retain microphone audio. Installed services do not invoke the detector in this milestone.

Verification: 9 focused detector tests passed in WSL; 179 tests passed on the Pi. A 2 s native microphone probe opened and closed successfully with zero detections. A native Vosk smoke test detected synthetic Brazilian Portuguese “Lumi” as `lume` and rejected synthetic “bom dia”; several synthetic variants of “lume” yielded no detections. These observations do not measure live accuracy or latency.

Manual acceptance command from the notebook:

```bash
ssh lumi 'cd /home/lumi_admin/lumi && PYTHONPATH=. "$HOME/.venvs/lumi-stt/bin/python" scripts/lumi-wake-word-probe.py --seconds 25'
```

Wait for the listening prompt, say “Lumi” in isolation, pause, say “bom dia”, pause, then repeat “Lumi”. Check for two activations total. Avoid touchscreen capture during the probe because it shares the audio lock. WW-06 integrated the detector with MessageBus/STT.

## WW-06 — MessageBus and STT integration

Implemented, synchronized and manually accepted on the Pi. An explicit `lumi.wake.start` request arms one 20 s detection window by default. After a detection the service closes the detector and microphone stream, releases both locks, and starts the existing STT flow with the same request ID and model provider. Wake timeout, failure and cancellation end the arm without sending an utterance. The listening service remains exclusive while an arm is active. Continuous arming and arbitration are implemented separately in WW-07.

The Pi regression suite passed 183 tests in 2.133 s. After restarting only `lumi-listening.service`, a live one-second MessageBus arm returned correlated `listening` and `timeout` events on real hardware. The maintainer reported a successful end-to-end manual test and accepted WW-06.

Manual test from the notebook:

```bash
ssh -tt lumi 'cd /home/lumi_admin/lumi && "$HOME/.venvs/ovos/bin/python" scripts/lumi-voice-cli.py --wake'
```

Press Enter, say “Lumi” when prompted, then wait for “FALE AGORA!” before asking a short question. Verify the correlated transcript, spoken response and completion. Repeat once with touchscreen push-to-talk outside the armed window to verify the manual path.

## WW-07 — Continuous wake ownership

Implemented, synchronized and manually accepted on the Pi. Enable with the correlated `lumi.wake.enable` event and disable with `lumi.wake.disable`. The process starts with continuous mode off; persistent setup remains WW-10/WW-11. The worker re-arms automatically while enabled and keeps one cached Vosk model. Manual STT, TTS and foreground lock users take priority. The worker closes the microphone and releases both resource locks before handoff. It pauses between the correlated utterance and the end of TTS or intent failure; the pending reply guard expires after 300 s if there is no terminal event.

Pi verification: 187 regression tests passed. Core, Listening, Speech and Display were restarted to load the lock changes. With a real microphone stream open, foreground audio and inference locks each acquired in about 0.102 s, the detector stayed paused while each lock was held, and capture resumed on release. The test then disabled continuous mode. The maintainer reported successful manual operation. Pi logs show two wake-triggered requests completing STT and TTS, another wake reaching STT without a successful transcript, a further STT/TTS completion, and continuous mode disabled after testing.

Manual test from the notebook:

```bash
ssh -tt lumi 'cd /home/lumi_admin/lumi && "$HOME/.venvs/ovos/bin/python" scripts/lumi-voice-cli.py --wake-on'
```

Wait for `DIGA LUMI!`, say “Lumi”, wait for `FALE AGORA!`, and ask a short question. After the response, test touchscreen push-to-talk while continuous mode remains enabled, then repeat the wake test to confirm re-arming. Use `--wake-off` with the same CLI to stop continuous capture at the end. Next implementation milestone: WW-08, the activation beep.

## WW-08 — Activation beep

Implemented, synchronized and manually accepted on the Pi. A successful wake in either mode plays a 120 ms generated tone over the selected ALSA output under the existing audio lock. The detector microphone stream is already closed, and STT opens its stream after playback finishes. Cancellation skips STT; cue playback failure logs a warning and still proceeds to STT. Touchscreen push-to-talk has no activation cue.

The Pi regression suite passed 191 tests in 2.911 s. `lumi-listening.service` was restarted and reported ready with PID 28435. Direct playback through the native ALSA output Headphones succeeded in 0.158 s including setup. The maintainer confirmed successful manual behavior. The journal shows three completed cue playbacks and one subsequent successful STT result.

Repeat the WW-07 manual command with `--wake-on`, say “Lumi” when prompted, and verify one beep before `FALE AGORA!`. Ask a short question and confirm the response. Test touchscreen push-to-talk separately, then use `--wake-off` to stop continuous capture. Next implementation milestone: WW-09, LCD wake status.

## WW-09 — LCD wake status

Implemented, synchronized and manually accepted on the Pi. The home screen shows “Diga Lumi” while wake capture is ready and hides it when paused or disabled. The indicator expires if readiness stops arriving. A detected wake adopts its request ID into the existing LCD interaction lifecycle and displays “LUMI ATIVADA” before the normal listening, processing and speaking screens. Active touchscreen requests retain ownership. The wake-ready hint is now aligned below the LUMI wordmark per maintainer request. The update was synchronized, Display restarted and the maintainer accepted the physical screen layout.

The Pi regression suite passed 195 tests in 2.808 s. Listening and Display restarted and stayed active. A synthetic MessageBus smoke test on the real LCD service produced the journal sequence `ativado → escutando → processando → falando → aguardando`. It included unrelated STT and TTS events to check that they did not interrupt the sequence. The synthetic smoke test left a TTS speaking state that initially blocked live wake readiness. The missing idle event was sent, and the correlated wake-ready event was confirmed on the Pi. The maintainer accepted the visual/manual test. The Pi journal recorded live activation, listening, processing, speaking and return to idle.

Use the WW-07 CLI command with `--wake-on`. Check the idle hint, say “Lumi”, and confirm the activation and normal conversation screens and return to the home screen. Check that touchscreen push-to-talk still works. Use `--wake-off` and verify that the hint disappears. Next implementation milestone: WW-10, touchscreen configuration.

## WW-10 — Touchscreen wake preferences

Implemented, synchronized and manually accepted on the Pi. Settings → Audio → Listening and diagnostics (STT) exposes “Ativação por voz” and “Palavra de ativação”. The touchscreen saves the enable flag and selected alias (Lumi → `lume`, Luna → `luna`) through the existing atomic STT configuration writer, and requests a correlated live reload. Settings without the new fields default to disabled and Lumi. Disabling STT pauses wake capture while preserving the saved preference. The listening service applies saved preferences after connecting to MessageBus at startup. CLI mode changes are temporary.

Verification: 201 Pi regression tests passed in 3.108 s. Listening and Display restarted and were active. The Pi rendered the settings screen at 480×320, applied its current disabled preference over a correlated reload, and Vosk accepted both aliases in the configured grammar. The maintainer reported successful live detection and touchscreen interaction. The Pi journal confirmed wake detections, completed STT and mode changes.

Manual test: enable wake from the STT settings, return home and verify the hint and a voice interaction. Select the alternate name, verify the new hint and try the alternate name. Disable wake, check that the hint clears, and confirm touchscreen push-to-talk. Startup persistence can be checked by leaving the preferred mode enabled and restarting only the listening service. Next implementation milestone: WW-11, provisioning.

## WW-11 — Wake provisioning

Implemented in the separate `lumi-config` repository on local branch `feature/ww-11-wake-provisioning`, based on a51197b. The example manifest pins the accepted LUMI candidate 1c61112. The STT installer retains the verified Vosk environment and model, verifies both wake grammars, and atomically seeds disabled-by-default preferences only when absent. The existing services step enables the existing listening unit, which reads the saved preference at startup. No unit, package pin, or release version changed.

The provisioning candidate was staged on the Pi at `/home/lumi_admin/lumi-config-ww11`. Its smoke suite passed on WSL and Pi. An isolated Pi test with the real Vosk environment/model created mode-0600 defaults and preserved a saved fixture byte-for-byte on re-run. The active Pi's configuration checksum stayed unchanged. The existing enabled service restarted and restored its saved enabled mode with alias `lume`; a new ALSA capture process was observed.

Manual acceptance: the maintainer can say “Lumi” directly at the Pi and verify the saved mode arms without the CLI after the service restart. Full installer application and a clean install on separate media remain unverified. The active Pi reports `throttled=0x50000`, so the installer preflight was preserved and the full installer was not applied to this Pi. Next milestone after acceptance: WW-12 controlled benchmark.

## Subsequent work

WW-12 controlled benchmark; WW-13 offline validation; WW-14 release. Coordinate microphone release before STT/TTS/diagnostics; do not hold audio or inference locks indefinitely. Resolve necessary request correlation issues in the relevant scoped task.

## Pending validation

163 regression tests passed at the v0.6.0 baseline. The Pi suite passed for the WW-04 working tree as described above. Wake-word recognition accuracy, false alarms, CPU, incremental memory and activation latency remain unvalidated. Clean installation, extended stability and independent offline/network enforcement remain pending. Historical TD-005 investigation deferred until v1.0.0.
