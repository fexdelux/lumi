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
- Fully disconnected physical boot is pending.
- Network-restricted conversation was validated.
- Development uses an editable fallback skill install.

## Features not implemented

- Wake word.
- Persistent conversational memory.
- Agent Harness and MCP.
- Bluetooth audio.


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
