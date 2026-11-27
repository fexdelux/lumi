# Changelog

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
