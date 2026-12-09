# LUMI Genesis - Architecture

## Runtime

- Raspberry Pi 3, ARM64, 1 GB RAM.
- Debian 13.
- OpenVoiceOS Core and MessageBus.
- Ollama with Qwen 2.5 0.5B.
- Piper Neural TTS and eSpeak NG.
- ALSA audio subsystem.
- Pillow and Linux framebuffer.
- Systemd service orchestration.

## Request lifecycle

CLI / future STT
  -> MessageBus
  -> OpenVoiceOS
  -> Native skill or LLM fallback
  -> Ollama
  -> Speech Manager
  -> Audio cache or TTS synthesis
  -> ALSA playback

The LCD reflects the processing and playback states.

## Resource management

Ollama remains loaded using keep_alive=-1.

Piper runs on demand when audio is not cached.

Cross-process locks:

- inference.lock: coordinates Ollama and Piper.
- audio.lock: coordinates playback and audio diagnostics.
- speech.lock: protects speech execution and cache operations.

Linux manages physical memory, zRAM and disk swap.

## Security

- Non-root application services.
- Localhost-only AI and speech communication.
- No cloud inference.
- Restricted power operations.
- Explicit audio device selection.
- Local persistent speech cache.

## Future architecture

The LUMI Agent Harness will introduce:

- Native tool registry.
- Tool calling and structured outputs.
- Hardware and operating system tools.
- Consumption of identity, session and context interfaces established in v0.8.0.
- Permission validation.
- MCP integration.

The harness is scheduled for version 0.9.0.


## Speech-to-Text architecture — v0.6.0

    Touchscreen push-to-talk
        -> MessageBus
        -> Listening Service
        -> ALSA capture / VAD / Vosk
        -> OpenVoiceOS
        -> Identity Skill or local Ollama
        -> Speech Service
        -> Piper or eSpeak
        -> ALSA playback

The STT, TTS and display services exchange
correlated request identifiers. Audio and inference
resource locks coordinate expensive operations.

Empty recognition produces deterministic visual
and spoken feedback without LLM inference.

All conversational processing runs locally.
Complete event isolation remains a technical debt.

## Planned v0.8.0 architecture

See [Memory, Context & User Identity](MEMORY-CONTEXT.md) for candidate architecture, security boundaries and task gates. The Agent Harness remains v0.9.0.

## Saída de voz Bluetooth opcional

O Speech Manager e o bip de ativação usam `AudioPlayback` com o lock de áudio compartilhado. Com Bluetooth habilitado em `config/audio.json`, o player abre o PCM ALSA nomeado via `aplay -D`. O plugin ALSA `plug` converte o WAV e o BlueALSA envia áudio A2DP através do BlueZ. O STT e o wake word continuam usando a entrada ALSA selecionada independentemente.

A verificação da caixa e as tentativas de conexão acontecem sob demanda durante o TTS. O worker libera o lock ao terminar a reprodução e a espera pela cauda da caixa. O bip consulta a saída sem tentar conectar. Veja a [decisão de saída A2DP](adr/ADR-AUD-001.md) e o [guia de implantação e homologação](BLUETOOTH-AUDIO.md).
