# LUMI Genesis - Backlog de Ajustes Técnicos

## TD-001 - Precisão do reconhecimento de voz

- Identificado em: 28/11/2026
- Versão: v0.6.0
- Componente: STT / Vosk / VAD
- Hardware: Raspberry Pi 3
- Prioridade: Média
- Status: Backlog
- Bloqueia release: Não

### Problemas identificados

- Dificuldade de reconhecimento de fala acelerada.
- Transcrições parciais ou vazias.
- Necessidade de falar mais pausadamente pelo LCD.
- Confiança do Vosk não garante uma transcrição completa.
- Latência elevada durante o reconhecimento.

### Ajustes já realizados

- Atividade sonora inicial: 200 ms.
- Silêncio para encerramento: 3 segundos.
- Pre-roll: 1 segundo.
- Captura máxima: 12 segundos.
- Captura e reconhecimento concorrentes.

### Itens para a sprint de ajustes

- [ ] Avaliar sensibilidade e posicionamento do microfone.
- [ ] Avaliar sincronização entre LCD e início da captura.
- [ ] Investigar perdas de palavras durante a captura.
- [ ] Avaliar parâmetros do VAD.
- [ ] Comparar motores STT compatíveis com ARM64.
- [ ] Medir precisão utilizando gravações padronizadas.
- [ ] Avaliar latência, CPU e consumo de memória.
- [ ] Homologar reconhecimento de fala em velocidade natural.

### Restrições

- Processamento exclusivamente local.
- Compatibilidade com Raspberry Pi 3.
- Não depender de GPU, VPS ou computador externo.
- Preservar a interface abstrata de STT.
- Não comprometer as funcionalidades existentes.

### Decisão

Manter o Vosk na v0.6.0 e priorizar a conclusão
da integração funcional da LUMI Genesis.
As melhorias serão realizadas em uma sprint específica.


## TD-002 - Privacidade dos logs OVOS

- Transcrições registradas pelo Core mesmo com
  diagnostic_log=false no STT.
- Revisar política de logging e retenção.

## TD-003 - Correlação e concorrência

- Validar isolamento de eventos de outras interações.
- Validar bloqueio de captura durante feedback.
- Revisar eventos legados sem UUID.
- Adicionar testes específicos de sincronização.

## TD-004 - Instalação limpa

- Homologar lumi-config alpha.8 em cartão separado.
- Validar resolução de dependências e idempotência.
- Executar teste prolongado de estabilidade.

## TD-005 - Alimentação elétrica

- Histórico de subtensão e throttling: 0x50000.
- Status: adiado até a consolidação da v1.0.0 por decisão do mantenedor (2026-12-06).
- O indicador histórico não bloqueia as etapas atuais; novas falhas reais devem ser reportadas.
- Validar fonte, cabo e estabilidade sob carga.

## TD-006 - Isolamento de rede

- Políticas localhost configuradas nos seis serviços.
- Validar efetividade do bloqueio externo.
- Homologar boot fisicamente desconectado.

## Consolidação

TD-001 a TD-006 serão revisadas antes da v1.0.0.
A v0.6.0 é uma versão funcional de desenvolvimento,
não uma declaração de estabilidade para produção.
