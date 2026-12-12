# LUMI Genesis — Current state

Updated: 2026-12-12. Read with [project memory](PROJECT-MEMORY.md) and [agent instructions](../AGENTS.md).

## Release and branch

- VERSION: 0.7.0 — Wake Word, classified as a development milestone.
- Next roadmap milestone: v0.8.0 Memory & Context.
- Active branch: feature/memory-context (based on feature/wake-word a6de964).
- Last pre-governance baseline: e3782fd (microWakeWord selection, now superseded by ADR-WW-003). Use git rev-parse HEAD for actual current commit.
- WW-04 implemented and synchronized to the Pi as working-tree changes on e769002. The full Pi suite and a native Vosk smoke test passed. The maintainer accepted WW-04 after the end-to-end touchscreen test.

## BT-AUDIO-01 — saída Bluetooth do TTS

A pilha BlueZ/BlueALSA, o PCM `lumi_speaker` e a caixa AL-8181 já tinham homologação do mantenedor. O candidato opt-in da v0.8.0 reutiliza o player ALSA e o lock de áudio, com reconexão A2DP limitada, fallback explícito e entrada USB independente. No início da tarefa, o Pi usava Headphones no JSON de produção. Em cópia temporária no Pi, passaram 247 testes e o player concluiu os WAVs de teste e do Piper/eSpeak no PCM Bluetooth. Após autorização do mantenedor, os cinco arquivos do candidato foram sincronizados com backup e a saída Bluetooth foi ativada. Speech e Listening estão ativos. Um teste eSpeak de 22.050 Hz completou a reprodução em `lumi_speaker`, e a entrada continuou em UACDemoV10. Em 2026-12-12, o mantenedor confirmou que os testes de voz ponta a ponta passaram e que a caixa Bluetooth está funcionando. O relato não detalha separadamente a reconexão após desligar e religar a caixa nem após reiniciar o Pi. Veja o [guia de configuração e aceite](BLUETOOTH-AUDIO.md).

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

Implemented, synchronized and manually accepted on the Pi. The home screen shows “Diga Lumi” while wake capture is ready and hides it when paused or disabled. The indicator expires if readiness stops arriving. A detected wake adopts its request ID into the existing LCD interaction lifecycle and displays “LUMI ATIVADA” before the normal listening, processing and speaking screens. Active touchscreen requests retain ownership. The wake-ready hint is now aligned below the LUMI wordmark per maintainer request. The maintainer accepted the hint placement below the wordmark. A later layout update moved manual push-to-talk to an icon-only microphone button immediately left of the settings gear. That update is live on the Pi and is included under the maintainer’s final release authorization.

The Pi regression suite passed 195 tests in 2.808 s. Listening and Display restarted and stayed active. A synthetic MessageBus smoke test on the real LCD service produced the journal sequence `ativado → escutando → processando → falando → aguardando`. It included unrelated STT and TTS events to check that they did not interrupt the sequence. The synthetic smoke test left a TTS speaking state that initially blocked live wake readiness. The missing idle event was sent, and the correlated wake-ready event was confirmed on the Pi. The maintainer accepted the visual/manual test. The Pi journal recorded live activation, listening, processing, speaking and return to idle.

Use the WW-07 CLI command with `--wake-on`. Check the idle hint, say “Lumi”, and confirm the activation and normal conversation screens and return to the home screen. Check that touchscreen push-to-talk still works. Use `--wake-off` and verify that the hint disappears. Next implementation milestone: WW-10, touchscreen configuration.

## WW-10 — Touchscreen wake preferences

Implemented, synchronized and manually accepted on the Pi. Settings → Audio → Listening and diagnostics (STT) exposes “Ativação por voz” and “Palavra de ativação”. The touchscreen saves the enable flag and selected alias (Lumi → `lume`, Luna → `luna`) through the existing atomic STT configuration writer, and requests a correlated live reload. Settings without the new fields default to disabled and Lumi. Disabling STT pauses wake capture while preserving the saved preference. The listening service applies saved preferences after connecting to MessageBus at startup. CLI mode changes are temporary.

Verification: 201 Pi regression tests passed in 3.108 s. Listening and Display restarted and were active. The Pi rendered the settings screen at 480×320, applied its current disabled preference over a correlated reload, and Vosk accepted both aliases in the configured grammar. The maintainer reported successful live detection and touchscreen interaction. The Pi journal confirmed wake detections, completed STT and mode changes.

Manual test: enable wake from the STT settings, return home and verify the hint and a voice interaction. Select the alternate name, verify the new hint and try the alternate name. Disable wake, check that the hint clears, and confirm touchscreen push-to-talk. Startup persistence can be checked by leaving the preferred mode enabled and restarting only the listening service. Next implementation milestone: WW-11, provisioning.

## WW-11 — Wake provisioning

Manually accepted by the maintainer and published in the separate `lumi-config` repository on `feature/ww-11-wake-provisioning` at 5f6a98d, based on a51197b. The example manifest on the published WW-11 branch pins the exact LUMI release commit. The STT installer retains the verified Vosk environment and model, verifies both wake grammars, and atomically seeds disabled-by-default preferences only when absent. The existing services step enables the existing listening unit, which reads the saved preference at startup. No unit, package pin, or release version changed.

The provisioning candidate was staged on the Pi at `/home/lumi_admin/lumi-config-ww11`. Its smoke suite passed on WSL and Pi. An isolated Pi test with the real Vosk environment/model created mode-0600 defaults and preserved a saved fixture byte-for-byte on re-run. The active Pi's configuration checksum stayed unchanged. The existing enabled service restarted and restored its saved enabled mode with alias `lume`; a new ALSA capture process was observed.

Manual acceptance is recorded. The offline boot also restored the saved wake preference and completed a voice interaction. Full installer application and a clean install on separate media remain unverified. The active Pi reports `throttled=0x50000`, so the installer preflight was preserved and the full installer was not applied to this Pi. Next milestone after acceptance: WW-12 controlled benchmark.

## WW-12 — Controlled benchmark

Pi measurements completed and recorded in [Benchmarks](BENCHMARKS.md). The 44 s paired idle samples measured 4.028% of one core with wake active, 76.01 MiB additional main-process PSS and zero disk swap. The synthetic native corpus detected 9/9 positive clips, rejected 17/18 negatives and showed 300 ms audio-time detection latency. RAM exceeded the initial 50 MiB target. Live speech, elapsed live detection latency and daily false activation rate remain pending; there is no performance acceptance yet.

## WW-13 — Offline validation

Confirmed all six core service units active with localhost-only policies. A transient systemd IPv4 probe using the same restrictions could reach loopback and blocked the reachable non-loopback socket. With the Pi still connected for SSH, correlated text-injected Identity and local Ollama requests completed audio playback in 7.724 s and 28.164 s respectively. The maintainer subsequently reported successful Ollama operation without network and a RAM reading of 701 MB. The Pi journal shows completed wake/STT/Ollama/TTS interactions, while the boot record still starts on 2026-12-02. Functional offline operation is maintainer-reported; a disconnected startup remains unverified. The synchronized Pi runtime matched the notebook candidate checksums and passed 201 regressions.

Manual test: keep the saved wake preference enabled. With no Ethernet link and Wi-Fi disconnected before boot, restart the Pi locally and wait for the home wake hint. Test “Lumi” followed by an identity question, a question routed to local Ollama, and touchscreen push-to-talk. Restore connectivity after observing the result so SSH can collect boot logs. The LCD now exposes a Wi-Fi radio toggle under Settings → Network. The maintainer authorized installing its narrow Polkit rule. On the Pi, the display service was permitted and the SSH session denied for the same action. Wi-Fi stayed enabled during deployment. The maintainer subsequently accepted the touchscreen network control and reported a successful test without Wi-Fi. After reconnection, the journal verified that Wi-Fi was disabled from 14:26:45 to 14:29:26. Wake, STT, Ollama and TTS completed inside that interval. A second boot at 14:32 started with Wi-Fi disabled. Wake, STT, Ollama and TTS completed by 14:36:56, before Wi-Fi was re-enabled at 14:37:09. The maintainer confirmed expected behavior and the logs close the WW-13 offline boot check.

## WW-14 — Release audit

**Development milestone published.** [GitHub Release v0.7.0](https://github.com/fexdelux/lumi/releases/tag/v0.7.0) targets application commit 9177448. The aligned lumi-config commit is 7207690. The final authorization follows the offline retest and the disclosed benchmark results. Separate WW-01/WW-02 acceptance records remain unavailable; the accepted ADR-WW-003 governs the implementation.

| Scope | Verification |
|---|---|
| WW-04–WW-10 | Maintainer acceptance recorded for each milestone. The icon-only microphone layout is included under final release authorization. |
| WW-11 | Maintainer accepted provisioning. Native Vosk grammar checks and isolated preference preservation passed. A clean install on separate media remains pending. |
| WW-12 | Paired Pi benchmark recorded 4.028% of one core and 76.01 MiB of additional listening-process PSS. Initial RAM target is 50 MiB. Synthetic corpus had one false activation; live performance remains unqualified. |
| WW-13 | The Pi booted with Wi-Fi disabled and completed wake, STT, local Ollama and TTS before reconnecting. LCD Wi-Fi control was manually accepted. |
| WW-14 | Final audit, version and release notes prepared for v0.7.0. |

The Pi regression suite passed **205 tests in 3.295 s**. The provisioning smoke suite passed, and the native checker built both grammars. The targeted scan of the candidate files and reachable history found no matching credentials, private IPv4 literals or temporary audio/model artifacts. The published artwork includes only the approved images; Windows download metadata is ignored.

See [benchmarks](BENCHMARKS.md), [limitations](LIMITATIONS.md), and [changelog](../CHANGELOG.md) for the evidence and release scope.

## Pending validation

The maintainer's offline RAM reading was 701 MB. The post-reconnection snapshot showed 711 MiB used and 9328 KiB used in the disk swap file, outside the controlled WW-12 measurement windows. These figures are separate from the 76.01 MiB incremental PSS result. Live wake accuracy, live latency and daily false activations remain unmeasured. The controlled RAM and CPU results are in BENCHMARKS.md. Clean installation and extended stability remain pending. Historical TD-005 investigation stays deferred until v1.0.0.

## Next milestone — v0.8.0

Maintainer approved expanded planning for [Memory, Context & User Identity](MEMORY-CONTEXT.md): 24 MEM, 13 USR and 18 SPK tasks. Architecture and feasibility work started. The physical SQLite probe supports the local storage decision in [ADR-MEM-001](adr/ADR-MEM-001.md). [ADR-USR-001](adr/ADR-USR-001.md) defines local authorization. Speaker feasibility is blocked at SPK-02; see [ADR-SPK-001](adr/ADR-SPK-001.md). Versioned storage, profile authorization and opt-in transactional history are under isolated validation. The reference Pi remains at e769002 with existing v0.7.0 overlays and the opt-in v0.8.0 display candidate described below. Harness and tools remain v0.9.0.

### v0.8.0 implementation checkpoint

The feature branch now includes an isolated SQLite store, authenticated channel sessions, opt-in history, scoped facts and preferences, household grants, bounded context construction and a terminal management candidate. The optional LCD supports an OS-authorized enrollment code, manual login and local memory inspection/deletion. The isolated candidate checkout passed 222 Pi tests, including rendering and simulated touch at 480×320. The listening and speech services on the Pi remain on the v0.7.0 runtime. See the task register in [Memory, Context & User Identity](MEMORY-CONTEXT.md).

Private context has no route through the existing plaintext `speak` bus event or persistent TTS cache. Physical LCD and terminal acceptance, approval of [private interaction transport](adr/ADR-MEM-002.md) and the speaker viability gate remain open. No v0.8.0 version, provisioning or release change.

### Automatic speaker selection

The maintainer clarified that each utterance selects its own speaker candidate before private memory is read. The isolated voice policy requires a matching authenticated LCD session, routes unknown speakers to guest, and invalidates pending private output on a later request or revocation. The STT handoff and bounded socket dispatch can keep a transcript off MessageBus until classified. The paired speaker probe measured +12.81 MiB PSS on the two synthetic short clips, with zero returned vectors on those clips. The longer candidate stopped at 62,748 KiB available, before a completed measurement. The listening service was restored after each window. The running service has no private dispatcher yet. See [ADR-MEM-002](adr/ADR-MEM-002.md).

### LCD profile enrollment accepted

On 2026-12-07 the maintainer authorized activating the LCD candidate. The Pi uses the display files from de7d7a6 over its existing checkout. A temporary systemd override enables the local SQLite database outside the repo. The display restarted, reported idle and connected to the ADS7846 touch controller. Smoke render and simulated entry passed on the Pi. The runtime override expires on reboot; the database persists.

The LCD acceptance instance now has the simplified enrollment flow. The code screen explains terminal generation and ten-minute validity. A valid code reveals the profile name and a visible, single-entry password field. Pi candidate regression passed 234 tests. The display service restarted and is active. The maintainer manually tested the revised enrollment on the physical LCD and accepted it on 2026-12-07.
