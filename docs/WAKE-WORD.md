# LUMI Genesis v0.7.0 - Wake Word

## Objetivo

Ativacao da assistente pela palavra "Lumi".

## Requisitos

- Idioma: pt-BR.
- Processamento exclusivamente local.
- Raspberry Pi 3 ARM64 com 1 GB RAM.
- Escuta continua de baixo consumo.
- Preservar acionamento manual pelo touchscreen.
- Suspender deteccao durante STT, inferencia e TTS.
- Sinal sonoro de ativacao.
- Configuracao persistente.
- Inicializacao automatica via Systemd.
- Nao armazenar audio ambiente por padrao.

## Metas iniciais

- RAM adicional: ate 50 MiB.
- CPU media: ate 10% de um nucleo.
- Latencia de deteccao: ate 500 ms.
- Taxa de deteccao: superior a 95%.
- Falsas ativacoes: menos de uma por dia.
- Swap em disco: zero.

## Candidatos historicos

1. Vosk com gramatica restrita.
2. openWakeWord com modelo personalizado.
3. microWakeWord.

A escolha final consta na ADR-WW-003.
As metas ainda nao foram homologadas.

## Restricoes

Nao depender de VPS, GPU ou computador externo
durante a operacao da assistente.

## Benchmark comparativo

| Motor | CPU | RSS pico | Ambiente |
|---|---:|---:|---:|
| Vosk | 23.35% | 129 MiB | 30 MiB |
| openWakeWord ONNX | 52.54% | 185.09 MiB | 296 MiB |
| microWakeWord | 7.32% | 51.33 MiB | 56 MiB |

### microWakeWord

- Runtime: pymicro-wakeword 2.5.0
- Features: pymicro-features 2.0.2
- Python: 3.12.16
- NumPy: 1.26.4
- Modelo experimental: okay_nabu
- PSS: 45.93 MiB
- Tempo de carga: 10 ms
- Latencia media por bloco: 0.67 ms
- Latencia P95: 1.89 ms
- Swap do processo: zero

### ADR-WW-001

Status: Superseded (historical)

Motor selecionado provisoriamente: microWakeWord.

Vosk permanece como motor STT sob demanda.
openWakeWord ONNX despriorizado pelo consumo.

A homologacao depende do modelo personalizado
Lumi, captura real, precisao, falsas ativacoes
e integracao com os demais servicos.

Os benchmarks usaram cargas de audio diferentes.
Nao representam uma comparacao controlada de precisao.

## ADR-WW-002 - Motor oficial

Status: Superseded by ADR-WW-003

microWakeWord is the default wake word engine
for LUMI Genesis v0.7.0.

Runtime versions:
- pymicro-wakeword: 2.5.0
- pymicro-features: 2.0.2
- numpy: 1.26.4
- Python: 3.12.16

Wake word: Lumi
Language: pt-BR

Vosk remains exclusively responsible for STT.

openWakeWord is discontinued as a runtime
candidate due to resource consumption.

Experimental benchmarks remain in the repository.

Custom Lumi model validation is pending.

## ADR-WW-003 - Vosk shared runtime

Status: Accepted (2026-12-06, maintainer decision)

Vosk 0.3.45 is the selected engine for STT and wake word in v0.7.0.
Use existing Python 3.12.16 STT environment and vosk-model-small-pt-0.3.
No additional runtime dependency or per-name neural training is required
for supported vocabulary. Default name: Lumi; initial phonetic alias: lume.
Validate configured grammar against model vocabulary; unknown names cannot
be assumed to work. A homophone can cause false activation.

Use one explicitly owned acoustic Model, independent recognizers with
open/restricted grammar, VAD with pre-roll, and coordinated capture
ownership. Suspend wake detection during STT, inference, TTS and audio
diagnostics. Preserve manual activation and privacy. Implementation pending.

Rationale: existing validated installation, simple deployment and user
customization. openWakeWord rejected for resource use; microWakeWord
rejected for custom training complexity despite favorable resource results;
PocketSphinx not pursued after ARM64 Python 3.12 wheel installation failed.
Preserve prior benchmarks and experimental constraints as historical only;
do not install their dependencies in production.

Physical initialization test: 5.446 s load, RSS/HWM 129820 KiB, PSS
123772 KiB, process swap 0 KiB. One Model and two KaldiRecognizer instances.
Vocabulary: lumi=-1, lume=7466, luna=7478, [unk]=99090.
This does not establish incremental RAM, live accuracy, CPU or latency.
Original performance targets remain goals, not measured guarantees.
TD-005 historical undervoltage investigation deferred until v1.0.0.

Next: WW-04 shared model provider. See [current state](CURRENT-STATE.md)
and [continuous memory](PROJECT-MEMORY.md).
