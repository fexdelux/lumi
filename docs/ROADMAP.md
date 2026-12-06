# LUMI Genesis - Roadmap

| Version | Milestone |
|---|---|
| 0.3.8 | Dynamic Audio |
| 0.4.0-rc.1 | Stability and Consolidation |
| 0.5.0 | Text-to-Speech |
| 0.6.0 | Speech-to-Text |
| 0.7.0 | Wake Word |
| 0.8.0 | Memory and Context |
| 0.9.0 | LUMI Agent Harness and MCP |
| 1.0.0 | LUMI Genesis |

## 0.6.0 - Speech-to-Text

- Offline speech recognition.
- Dynamic microphone integration.
- Audio capture and resource coordination.
- Request and response correlation.

## 0.7.0 - Wake Word

- Local wake word detection.
- Activation word: Lumi (initial Vosk alias: lume).
- Listening lifecycle management.

## 0.8.0 - Memory and Context

- Local persistent memory.
- Conversation history.
- Session management.
- Context selection.

## 0.9.0 - Agent Harness and MCP

- Native tool registry.
- Deterministic operations.
- Date and time tools.
- Calendar and mathematical tools.
- Hardware and system information.
- Context-aware LLM inference.
- Tool calling.
- Permission management.
- MCP adapter.

## 1.0.0 - LUMI Genesis

- Integrated autonomous personal assistant.
- Offline-first operation.
- Stable installation and recovery.
- Hardware validation.
- Final security and stability validation.

## Technical backlog

- Padatious startup timeout.
- CommonQuery shutdown timeout.
- Piper uncached synthesis latency.
- Long-duration stability testing.
- Fully disconnected offline boot.
- Clean installation on separate storage.
- Power supply replacement and validation (TD-005 deferred until v1.0.0).
- Physical concurrent ALSA validation.


## Genesis development milestones

| Version | Milestone | Status |
|---|---|---|
| v0.5.0 | Text-to-Speech | Released |
| v0.6.0 | Speech-to-Text | Released (development milestone) |
| v0.7.0 | Wake Word: Lumi | Next |
| v0.8.0 | Memory & Context | Planned |
| v0.9.0 | Agent Harness & MCP | Planned |
| v1.0.0 | Genesis integrated stability | Planned |

A dedicated consolidation sprint will address
technical debt before the stable Genesis release.
Local Raspberry Pi autonomy remains mandatory.
