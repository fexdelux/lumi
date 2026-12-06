# LUMI Genesis — Project context

LUMI is an open-source personal voice assistant intended to run autonomously on inexpensive embedded hardware. The reference device is Raspberry Pi 3 Model B ARM64 with 1 GB RAM (904 MiB usable), Debian 13, SPI 3.5-inch 480x320 framebuffer touchscreen and ALSA audio. Development may use external computers, but core operation must not depend on them or network services.

## Development environment

The maintainer uses Windows with WSL Ubuntu-24.04 for Codex development and a configured `ssh lumi` alias to reach the Raspberry Pi as lumi_admin. See [development workflow](DEVELOPMENT.md#remote-development-via-ssh). This is development and hardware-validation access only; it does not change the offline runtime architecture or require Codex on the Pi.

## Principles

Offline-first core interaction, privacy by design, modest resource consumption, simple installation and customization, modular components, and reproducible provisioning. Optional online weather is not a core runtime dependency. A development release is not a production stability guarantee.

## Runtime map

| Component | Responsibility |
|---|---|
| OpenVoiceOS Core / MessageBus | Intent dispatch, skills, local events |
| Ollama / Qwen 2.5 0.5B Q4_K_M | Local fallback inference |
| Vosk 0.3.45 / vosk-model-small-pt-0.3 | Portuguese STT; selected future wake-word engine |
| Listening Service | Audio capture, VAD, STT, correlated lifecycle |
| Speech Service / Piper / eSpeak NG | TTS, fallback, cache and playback |
| Pillow / framebuffer / touch | Local UI and manual push-to-talk |
| ALSA / resource locks / systemd | Device selection, coordination, service lifecycle |
| lumi-config | Separate provisioning repository: https://github.com/fexdelux/lumi-config |

See [architecture](ARCHITECTURE.md) for current implementation, [roadmap](ROADMAP.md) for release scope, [wake word ADRs](WAKE-WORD.md) for feature decisions, and [technical debt](technical-debt.md) for unresolved issues.

## Development knowledge versus runtime memory

PROJECT-MEMORY.md is a versioned engineering journal for maintainers and development agents, not the conversational memory feature planned for v0.8.0. CURRENT-STATE.md is its concise operational handoff. Neither contains personal user conversations or secrets. Accepted ADRs remain the source of architectural decisions.
