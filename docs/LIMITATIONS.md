# Known Limitations

## Language model

The Qwen 2.5 0.5B model may provide inaccurate,
incomplete or hallucinated answers.

Date, time and mathematical questions will be
handled by native tools in a future harness.

## Hardware

Historical and intermittent undervoltage and
throttling have been observed.

Power supply replacement and validation remain
pending; historical TD-005 investigation is deferred until v1.0.0.

## Runtime

Keeping Ollama resident improves response latency
but increases memory pressure during Piper synthesis.

Swap usage and synthesis latency may vary.

Concurrent ALSA operation has not been fully
validated on physical hardware.

Multiple CLI sessions may receive unrelated speak
events because complete request isolation remains pending.

## OpenVoiceOS

Padatious startup timeout and CommonQuery shutdown
timeout remain known issues.

## Installation and validation

- Clean installation is pending.
- Continuous 24-hour validation is pending.
- A fully disconnected physical boot and voice interaction were verified on the reference Pi.
- Network-restricted conversation was validated.
- Development uses an editable fallback skill install.

## Features not implemented

- Persistent conversational memory.
- Agent Harness and MCP.
- Gestão Bluetooth (descoberta, pareamento, seleção na interface, volume e múltiplos dispositivos) planejada para v1.2.0. A [saída A2DP básica](BLUETOOTH-AUDIO.md) está em homologação.


## v0.7.0 wake word

- The controlled Pi benchmark measured 76.01 MiB of additional PSS in the listening process, above the initial 50 MiB target.
- One of 18 synthetic negative clips activated. Natural speech detection rates, live detection latency and daily false activation rates are still pending.
- An equivalent localhost-only systemd policy blocked a controlled non-loopback TCP connection. The reference Pi also completed a disconnected boot and physical end-to-end voice test.
- Provisioning has been checked with installed artifacts and isolated preferences. A full clean install on separate media remains pending.

## v0.6.0 limitations

- Vosk may produce incomplete or empty transcripts.
- Natural speech speed requires further validation.
- OpenVoiceOS may log recognized utterances
  independently of STT diagnostic preferences.
- Cross-interaction isolation is not fully validated.
- Network policy is configured but independent
  enforcement validation remains pending.
- Clean installation and long-duration testing
  remain pending.
- Historical undervoltage remains unresolved.

See technical-debt.md for the consolidation backlog.

## v0.8.0 feature branch

- Profile and memory code runs in isolated tests, with a local terminal and an opt-in LCD candidate. Physical touch, interactive administrator login and provisioning still require validation. The installed assistant continues to run v0.7.0.
- Private conversational context is disabled. Current OVOS and TTS paths include shared events and audio caching, and the authorization boundary must be verified before private content traverses them.
- Retention excludes expired history from reads and purges it on history writes or on retention changes. There is no timer-based deletion during inactivity. Logical deletion and SQLite secure deletion do not remove independent backups, lower-level storage copies or previous logs.
- Speaker identification remains gated by the reference-hardware comparison. No operational recognition metrics are available.
