# Changelog

## [0.7.0] — 2026-12-06 — Wake Word

### Added

- Local wake word detection with Vosk and VAD on Raspberry Pi 3. The default activation name is Lumi, using the acoustic alias `lume`.
- Shared Vosk acoustic model with independent wake and STT recognizers.
- Correlated voice handoff, activation beep and automatic re-arming. Wake capture yields to foreground audio and inference operations.
- LCD wake readiness and interaction states. The home screen places the push-to-talk microphone icon beside Settings.
- Persistent touchscreen controls for wake enablement and the Lumi or Luna activation name. The listening service loads the saved preference at startup.
- The separate lumi-config provisioning branch reuses the existing Vosk environment and listening unit.
- Optional LCD Wi-Fi control uses a scoped Polkit rule.

### Validation

- 205 regression tests passed on the Raspberry Pi 3.
- The Pi booted with Wi-Fi off and completed wake activation, recognition, local Ollama inference and voice playback before reconnecting.
- The lumi-config smoke suite passed, including configuration seeding and preservation checks.

### Known limitations

- Continuous wake used about 4% of one core and 76.01 MiB additional listening-process PSS, above the initial 50 MiB target. Disk-backed swap was zero during the paired samples; a separate observation later showed disk swap in use.
- The synthetic corpus detected 9 of 9 positives and rejected 17 of 18 negatives. Live accuracy, latency and daily false activations remain unmeasured.
- Clean installation and extended stability validation remain pending. TD-005 remains deferred until v1.0.0.

Development milestone for the Raspberry Pi 3.

See [benchmarks](docs/BENCHMARKS.md) and [current state](docs/CURRENT-STATE.md) for recorded results.

## [0.6.0] - 2026-12-03

### Speech-to-Text

#### Added

- Local Vosk speech recognition.
- Concurrent audio capture and recognition.
- Energy-based voice activity detection.
- Portuguese speech recognition.
- Listening Manager and Listening Service.
- MessageBus request correlation using UUID.
- Voice interaction through touchscreen.
- Persistent STT configuration.
- Configurable capture duration.
- Optional transcription diagnostic logging.
- Visual and spoken error feedback.
- Correlated feedback completion events.
- STT provisioning in lumi-config alpha.8.
- 48 additional automated regression tests.

#### Fixed

- Duplicate TTS feedback handlers.
- Premature LCD reset during voice feedback.
- Feedback lifecycle synchronization.
- Empty transcription handling.

#### Validated

- 163 automated regression tests passed.
- Physical speech recognition on Raspberry Pi 3.
- Identity skill and local LLM routing.
- Piper and eSpeak speech output.
- Cached spoken error feedback.
- Automatic service startup after reboot.
- Persistent STT configuration.
- Localhost-only network policy configuration.

#### Known limitations

- Speech recognition accuracy and latency.
- OpenVoiceOS transcription logging.
- Complete cross-interaction event isolation.
- Independent network enforcement validation.
- Clean installation and extended stability testing.
- Historical undervoltage and throttling.

Development release. Not a production stability guarantee.

## [0.5.0] - 2026-11-28

### Text-to-Speech

#### Added

- Piper Neural and eSpeak NG speech engines.
- Speech Manager with queue and cancellation.
- Dynamic ALSA playback.
- Persistent speech configuration.
- Persistent speech audio cache.
- Automatic eSpeak fallback.
- MessageBus speech integration.
- LCD processing stages and elapsed timer.
- Touchscreen voice engine selection.
- Voice speed and fallback settings.
- Voice testing and cache management.
- Systemd Speech Service.
- Cross-process inference and audio resource locks.
- Ollama persistent model configuration.
- Prompt cache reuse metrics.
- 10 additional automated regression tests.

#### Validated

- 115 automated regression tests.
- Neural TTS on Raspberry Pi 3 ARM64.
- Speech Service automatic startup.
- Piper synthesis with Ollama remaining loaded.
- Audio cache reuse.
- Touchscreen voice configuration.
- Network-restricted conversation after reboot.

#### Performance

- Cold CLI response: 45.561 seconds.
- Repeated warm CLI response: approximately 4.055 seconds.
- Observed latency reduction: approximately 91.1 percent.
- Maximum observed prompt cache reuse: 98.8 percent.
- Cached audio preparation: approximately 35 milliseconds.

#### Known limitations

- LLM accuracy remains limited.
- Uncached Piper synthesis may be slow.
- Physical concurrent ALSA validation remains pending.
- Clean installation and long-duration validation are pending.
- Fully disconnected physical boot is pending.
- Intermittent undervoltage has been observed.
- OpenVoiceOS startup and shutdown timeouts remain.
- CLI request correlation is pending.

See docs/LIMITATIONS.md for additional details.

## [0.4.0-rc.1] - 2026-11-28

### Stability & Consolidation

#### Added

- Global weather update cooldown of 60 seconds.
- Cross-process weather update locking.
- Automatic ADS7846 touchscreen reconnection.
- Asynchronous skills inventory cache.
- Skills cache TTL and manual refresh cooldown.
- Navigation and power operation regression tests.
- 66 additional automated tests.

#### Fixed

- Concurrent weather update requests.
- Repeated requests during weather cooldown.
- Loss of touchscreen input after driver disconnection.
- Blocking skills inventory queries.
- Unnecessary skills inventory reloads.
- Loss of cached skills inventory after query failures.

#### Validated

- 105 automated tests passed.
- Touchscreen recovery without display restart.
- Weather request processing after global cooldown.
- Systemd path activation limit recovery in isolated units.
- Skills inventory and touchscreen navigation.
- Localhost-only network isolation in transient services.
- Non-root execution of application services.
- Polkit authorization within the display service.
- Physical reboot and shutdown through the touchscreen.
- Local Identity and Fallback skill execution.
- Local Qwen 2.5 0.5B inference under network restrictions.

#### Performance

- Automated test suite: approximately 1.2 seconds.
- Average idle display CPU usage: 1.53%.
- Display resident memory: approximately 45.5 MiB.
- Available idle system memory: 553 MiB.
- Identity response: 0.317 seconds.
- Local LLM responses: approximately 36-59 seconds.
- No additional application dependencies.

#### Weather recovery

If the production weather path reaches its activation
limit, wait for the configured rate-limit interval,
then restore it administratively:

    sudo systemctl reset-failed lumi-weather.path
    sudo systemctl restart lumi-weather.path

If the weather service itself has failed, inspect its
journal and reset its failed state before retrying.

The periodic timer provides another update opportunity.
Automatic path recovery is not implemented.

#### Known limitations

- Clean installation validation is pending.
- Power supply validation is deferred.
- Continuous 24-hour stability validation is pending.
- Fully disconnected offline boot is not yet validated.
- Provisioning remains pinned to the previous stable release.
- Local language model responses may be incorrect.
- Local inference may cause swap usage.
- Padatious training timeout observed during startup.
- TTS, STT and wake word are not implemented.
- Bluetooth audio is not implemented.

## [0.3.8] - 2026-11-27

### Dynamic Audio

#### Added

- Dynamic ALSA audio device discovery.
- Automatic and manual audio device selection.
- Persistent audio device preferences.
- Dynamic ALSA mixer discovery.
- Speaker volume and microphone gain controls.
- Mute and automatic gain control (AGC).
- Interactive speaker diagnostics.
- Microphone recording and playback diagnostics.
- Peak, RMS and clipping analysis.
- Asynchronous audio diagnostics and cancellation.
- Event-driven audio hardware monitoring using UDEV.
- Automatic recovery of the audio monitor process.
- 39 automated regression tests.

#### Fixed

- Audio diagnostic provider initialization failures.
- Invalid audio configuration rendering failures.
- Audio diagnostic completion refresh.
- Unnecessary display refresh after diagnostics.
- Audio device synchronization after monitor recovery.

#### Validated

- Raspberry Pi 3 with 1 GB RAM.
- USB microphone and analog headphone output.
- 480x320 touchscreen.
- 16 kHz mono capture.
- 16 kHz and 48 kHz playback.
- 39 automated tests passed.
- 11 final hardware regression checks passed.
- 4 configuration protection checks passed.
- Audio monitor recovery without display restart.

#### Performance

- Average idle display CPU usage: 1.33%.
- Available system memory: approximately 557 MiB.
- Swap usage: 0 MiB.
- No additional software dependencies.

#### Known limitations

- Bluetooth audio is not implemented.
- Real-time audio amplitude monitoring is not implemented.
- Identical USB devices may require stronger identification.
- STT and TTS audio resource coordination is pending.
- Long-duration stability testing is pending.
- Historical undervoltage and throttling were observed.
