<p align="center">
  <img src="assets/lumi-genesis-150.webp" alt="LUMI Genesis — Local Universal Machine Intelligence" height="250" />
</p>

# LUMI Genesis

An offline-first personal voice assistant designed
to run on resource-constrained embedded hardware.

## Current version

**Latest published version: 0.6.0 — Speech-to-Text**

**Development candidate: 0.7.0 — Wake Word.** Enables opt-in voice
activation with local Vosk on the Raspberry Pi 3. On the touchscreen, open
**Configurações → Áudio → Escuta e diagnóstico (STT)** to enable activation
and select Lumi or Luna. The candidate passed 205 Pi regression tests and a physically disconnected boot with wake, local inference and spoken response.
See the [release validation status](docs/CURRENT-STATE.md#ww-14--release-audit)
for the remaining release checks.

## Project goals

- Local artificial intelligence.
- Offline-first voice interaction.
- Minimal hardware requirements.
- Modular and extensible architecture.
- Privacy by design.
- Raspberry Pi compatibility.

## Architecture

- Debian 13 (ARM64)
- OpenVoiceOS
- Ollama
- ALSA
- Python
- Pillow
- Linux framebuffer
- UDEV
- Systemd

## Features

- Local language model integration.
- Touchscreen graphical interface.
- System and network monitoring.
- Weather information.
- Skills management.
- Display configuration.
- Dynamic audio device discovery.
- Persistent audio preferences.
- Speaker and microphone diagnostics.
- Automatic audio hardware monitoring.
- Automatic touchscreen recovery.
- Asynchronous skills inventory cache.
- Weather update locking and global cooldown.
- Safe reboot and shutdown through the touchscreen.
- Local network isolation for core services.
- Piper Neural text-to-speech.
- eSpeak NG fallback.
- Persistent speech audio cache.
- Touchscreen voice configuration.
- Automatic Speech Service startup.
- Cross-process resource coordination.
- Persistent Ollama model and prompt cache.
- Local speech recognition with Vosk.
- Voice activity detection (VAD).
- Touchscreen push-to-talk.
- Correlated STT and TTS events.
- Visual and spoken error feedback.
- Persistent STT configuration.
- Automatic Listening Service startup.
- Optional STT diagnostic logging.
- 163 automated regression tests.

## Audio configuration

Copy the example configuration when no local
configuration exists:

    cp -n config/audio.example.json config/audio.json

Audio devices can be configured through the
touchscreen settings menu.

## Automated tests

    python3 -m unittest discover -s tests -p 'test_*.py' -v

## Provisioning

Installation and system configuration:

https://github.com/fexdelux/lumi-config

## Text-to-Speech

The default neural voice is pt_BR-faber-medium.

Voice settings are available through:

Settings > Audio > Voice

The Speech Service starts automatically through systemd.

Local speech configuration:

    cp -n config/speech.example.json config/speech.json

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Benchmarks](docs/BENCHMARKS.md)
- [Roadmap](docs/ROADMAP.md)
- [Known limitations](docs/LIMITATIONS.md)
- [Agent instructions](AGENTS.md)
- [Project context](docs/PROJECT-CONTEXT.md)
- [Current development state](docs/CURRENT-STATE.md)
- [Continuous project memory](docs/PROJECT-MEMORY.md)
- [Development workflow](docs/DEVELOPMENT.md)
- [Wake word decisions](docs/WAKE-WORD.md)

## Validation status

Validated on Raspberry Pi 3 with 1 GB RAM.

- 163 automated regression tests passed.
- Automatic service startup after reboot.
- Local LLM inference and neural speech synthesis.
- Network-restricted conversation.
- Persistent Ollama model and prompt cache.
- Touchscreen voice and cache management.

Clean installation and extended stability validation
remain pending.


## Speech-to-Text

Local Portuguese speech recognition using
Vosk and vosk-model-small-pt-0.3.

Settings > Audio > Recognition

The Listening Service starts through systemd.
The home screen provides push-to-talk interaction.

STT diagnostic logging is disabled by default.
OpenVoiceOS logging remains independent.

This development release has known limitations.
See [Technical debt](docs/technical-debt.md).
