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

## TD-007 - Splash de inicialização no boot do Linux

- Identificado em: 06/12/2026
- Componente: Boot / LCD SPI / lumi-config
- Status: Backlog
- Consolidação: v1.0.0
- Objetivo: apresentar a identidade visual oficial LUMI Genesis durante o boot do Linux, antes da inicialização da aplicação.

- [ ] Avaliar disponibilidade do framebuffer SPI ILI9486 (/dev/fb1) durante o boot e carregamento antecipado dos drivers/overlay.
- [ ] Avaliar Plymouth com suporte ao framebuffer SPI ou alternativa leve via initramfs/serviço systemd inicial.
- [ ] Preparar a logo oficial para 480x320 RGB565, preservando proporções.
- [ ] Garantir transição da splash para a interface principal sem concorrência no framebuffer.
- [ ] Preservar mensagens de diagnóstico e recuperação em caso de falha.
- [ ] Provisionar de forma idempotente no lumi-config, sem X11/Wayland.
- [ ] Homologar boot frio, reinicialização, boot offline e impacto no tempo de inicialização e memória.

## TD-008 - Splash de desligamento

- Identificado em: 06/12/2026
- Componente: Shutdown / LCD SPI / systemd / lumi-config
- Status: Backlog
- Consolidação: v1.0.0
- Objetivo: apresentar a identidade visual oficial e indicar que a LUMI está desligando ou reiniciando.

- [ ] Exibir splash de desligamento/reinicialização tanto pelo LCD quanto por comandos normais do sistema.
- [ ] Coordenar a transferência de controle do framebuffer entre a interface e o mecanismo de shutdown.
- [ ] Definir ordenação systemd para exibir a imagem enquanto o driver LCD permanece disponível.
- [ ] Preservar encerramento seguro dos serviços e persistência dos dados, sem atrasos artificiais ou bloqueio do shutdown.
- [ ] Avaliar indicação de conclusão e comportamento do backlight, sem prometer detecção de corte físico de energia.
- [ ] Provisionar de forma idempotente no lumi-config.
- [ ] Homologar desligamento, reinicialização e comportamento em caso de falha.

## Consolidação

TD-001 a TD-008 serão revisadas antes da v1.0.0.
A v0.6.0 é uma versão funcional de desenvolvimento,
não uma declaração de estabilidade para produção.
