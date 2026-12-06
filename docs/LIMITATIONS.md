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
- Bluetooth audio.


## v0.7.0 wake-word candidate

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
