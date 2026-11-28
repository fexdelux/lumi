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
pending.

## Runtime

Keeping Ollama resident improves response latency
but increases memory pressure during Piper synthesis.

Swap usage and synthesis latency may vary.

Concurrent ALSA operation has not been fully
validated on physical hardware.

Multiple CLI sessions may receive unrelated speak
events because request correlation is pending.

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

- Speech-to-Text.
- Wake word.
- Persistent conversational memory.
- Agent Harness and MCP.
- Bluetooth audio.
