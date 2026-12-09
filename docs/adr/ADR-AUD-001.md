# ADR-AUD-001 — Saída A2DP do TTS por PCM ALSA nomeado

**Data** 2026-12-09. **Escopo aprovado** saída básica no ciclo da v0.8.0. Aceite físico do candidato pendente.

## Decisão

- Usar BlueZ, BlueALSA e ALSA da distribuição. Reutilizar a fila de TTS, `aplay`, o subprocesso cancelável e o lock de captura/reprodução existentes. Usar a conversão do plugin `plug` para mono, estéreo e taxas dos motores.
- Persistir o PCM e o endereço em `config/audio.json` na seção `bluetooth`. A entrada e a saída ALSA convencional conservam suas preferências. O operador mantém o alias e o pareamento no sistema.
- Verificar o alias anunciado pelo ALSA, pareamento e confiança no BlueZ e a presença do endpoint A2DP do dispositivo no BlueALSA. Limitar a reconexão a 0–3 tentativas, com pausa e timeout. Consultar novamente a cada fala, inclusive após reboot, sem serviço adicional. O bip de wake só verifica a disponibilidade.
- Reservar uma cauda ajustável sob o lock de áudio para o buffer da caixa. Registrar falhas nos logs. Se autorizado pelo operador, usar a saída convencional quando a preparação Bluetooth falha. Uma falha de reprodução pode ocorrer após o início da fala e termina o pedido sem repetir a saída.
- Provisionar pacotes e serviços somente no opt-in. O runtime usa a conta normal do serviço e o barramento local. Gestão de dispositivos fica na v1.2.0.

## Verificação

Requer homologação com microfone, STT, wake word, TTS e caixa físicos. Instalação e rollback estão no [guia de saída Bluetooth](../BLUETOOTH-AUDIO.md).
