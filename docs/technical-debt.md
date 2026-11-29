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
