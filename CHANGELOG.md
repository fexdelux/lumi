# Changelog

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
