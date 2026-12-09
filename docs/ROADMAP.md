# LUMI Genesis - Roadmap

| Version | Milestone |
|---|---|
| 0.3.8 | Dynamic Audio |
| 0.4.0-rc.1 | Stability and Consolidation |
| 0.5.0 | Text-to-Speech |
| 0.6.0 | Speech-to-Text |
| 0.7.0 | Wake Word |
| 0.8.0 | Memory, Context & User Identity |
| 0.9.0 | LUMI Agent Harness and MCP |
| 1.0.0 | LUMI Genesis |
| 1.1.0 | Telegram Integration |
| 1.2.0 | Bluetooth Device Management |
| 1.3.0 | Spotify Integration |

## 0.6.0 - Speech-to-Text

- Offline speech recognition.
- Dynamic microphone integration.
- Audio capture and resource coordination.
- Request and response correlation.

## 0.7.0 - Wake Word

- Local wake word detection.
- Activation word: Lumi (initial Vosk alias: lume).
- Listening lifecycle management.

## 0.8.0 - Memory, Context & User Identity

- Local persistent memory, conversation history, session management and bounded context selection.
- User profiles, guest mode, individual memory and explicitly shared household memory.
- Optional local speaker recognition, gated by Raspberry Pi benchmarks and consent; manual profile selection fallback.
- Identity, session and context interfaces for future Agent Harness.
- [Detailed specification and 55 planned tasks](MEMORY-CONTEXT.md).
- Agent Harness, Tool Registry, native tools, Tool Calling and MCP remain in v0.9.0.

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
- Linux boot splash on SPI LCD using official LUMI Genesis branding (TD-007, v1.0.0 consolidation).
- Shutdown/reboot splash integrated with systemd and SPI LCD lifecycle (TD-008, v1.0.0 consolidation).


## Genesis development milestones

| Version | Milestone | Status |
|---|---|---|
| v0.5.0 | Text-to-Speech | Released |
| v0.6.0 | Speech-to-Text | Released (development milestone) |
| v0.7.0 | Wake Word: Lumi | Released (development milestone) |
| v0.8.0 | Memory, Context & User Identity | Planned |
| v0.9.0 | Agent Harness & MCP | Planned |
| v1.0.0 | Genesis integrated stability | Planned |

A dedicated consolidation sprint will address
technical debt before the stable Genesis release.
Local Raspberry Pi autonomy remains mandatory.

## Post-Genesis milestones

All integrations are optional, disabled by default where applicable, and must preserve autonomous offline Raspberry Pi 3 operation. Internet-dependent integrations must not block boot or local interactions.

### 1.1.0 - Telegram Integration

- Optional Telegram bot channel for text requests and text responses through the existing MessageBus, memory and Agent Harness; correlate requests and isolate sessions.
- Configure bot token through a dedicated local CLI, e.g. `lumi-telegram configure`, using a hidden interactive prompt (not command-line arguments). Store secrets outside Git with restricted permissions; never log or display the token.
- LCD settings screen: enable/disable Telegram, status, authorized phone, initiate enrollment and revoke access. No token displayed.
- First enrollment: require local authentication with the lumi_admin password via OS authentication; generate a short-lived single-use pairing code. Never request or transmit the OS password through Telegram.
- In a private bot chat request the user's own contact using Telegram's contact-sharing mechanism; validate contact user_id against sender user_id, verify the local pairing code, then persist normalized phone and numeric Telegram user_id locally. Subsequent authorization is based on the enrolled numeric ID, not display name or arbitrary supplied phone.
- Initially one authorized owner; reject other senders and group chats. Rate-limit enrollment, expire codes, revoke/re-enroll locally, and enforce tool permissions and confirmation for privileged actions.
- CLI proposal: configure, status, enable, disable, pair, revoke, test. LCD and CLI share the integration service; no duplicate business logic.
- Use outbound long polling as initial candidate (no public inbound endpoint); bounded reconnect/backoff, no interference with local services. Validate network isolation policy, privacy, resource consumption and offline behavior.
- No remote shell or arbitrary privileged operations through bot.

### Integração de saída Bluetooth no ciclo da v0.8.0

- BT-AUDIO-01 antecipa a saída A2DP básica do TTS com ALSA/BlueALSA, configuração local e reconexão sob demanda. Veja a [especificação e os critérios de teste](BLUETOOTH-AUDIO.md). A homologação da integração precede a publicação.

### 1.2.0 - Bluetooth Device Management
- LCD and CLI management: enable/disable, discovery, pairing (including confirmation/PIN as needed), trusted devices, connect/disconnect, forget, default output, volume and playback test.
- Extended connectivity management and multiple devices, with persistent selection and integration with Dynamic Audio.
- Initial scope: A2DP speakers only; microphones/headsets deferred.

### 1.3.0 - Spotify Integration

- Optional Spotify integration; evaluate official API, authentication, playback/device requirements and account eligibility before implementation.
- Local configuration, secure credential storage, enable/disable, playback control and audio routing; evaluate voice/text commands through Agent Harness.
- Validate feasibility on Raspberry Pi 3, resource usage, service terms and coexistence with TTS, STT, wake detection and Bluetooth. Internet required only for Spotify functionality.
