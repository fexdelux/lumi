# LUMI Genesis

An offline-first personal voice assistant designed
to run on resource-constrained embedded hardware.

## Current version

**0.3.8 — Dynamic Audio**

## Project goals

- Local artificial intelligence.
- Offline-first voice interaction.
- Minimal hardware requirements.
- Modular and extensible architecture.
- Privacy by design.
- Raspberry Pi compatibility.

## Architecture

- Raspberry Pi OS Lite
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

## Roadmap

- 0.4.0 - Stability and consolidation
- 0.5.0 - Text-to-Speech
- 0.6.0 - Speech-to-Text
- 0.7.0 - Wake Word
- 0.8.0 - Offline voice assistant
- 0.9.0 - LUMI OS
- 1.0.0 - LUMI Genesis
