# BT-AUDIO-01 — Saída Bluetooth do TTS

O candidato envia os WAVs do Piper e do eSpeak NG ao PCM de saída preferencial via ALSA. A configuração de entrada permanece independente. A caixa homologada pelo mantenedor foi AL-8181 (41:42:9B:14:E3:38), com BlueZ, BlueALSA, A2DP/SBC e S16_LE a 48 kHz no Pi 3 Rev 1.2 ARM64/Debian 13. Veja o [benchmark de baseline](BENCHMARKS.md#bt-audio-01--baseline-bluetooth-no-pi-3-2026-12-09).

## Configuração e diagnóstico

O operador mantém o dispositivo pareado e confiável e configura seu alias em ALSA. No Pi homologado, `/etc/asound.conf` já contém `pcm.lumi_speaker` do tipo `plug`, com `slave.pcm` do tipo `bluealsa`, dispositivo da caixa, perfil `a2dp` e `hint.show on`. Preserve esse arquivo e o PCM padrão.

No arquivo `~/lumi/config/audio.json`, substitua apenas a seção `bluetooth` pelo exemplo abaixo, conferindo o endereço e o alias do seu dispositivo:

```json
"bluetooth": {
  "enabled": true,
  "pcm": "lumi_speaker",
  "address": "41:42:9B:14:E3:38",
  "reconnect_attempts": 2,
  "fallback_to_alsa": false,
  "tail_ms": 300
}
```

Ajuste `reconnect_attempts` de 0 a 3 e `tail_ms` de 0 a 1000 ms. A cauda mantém o lock de áudio após o player para reduzir reativação pelo buffer da caixa. Para usar fallback explícito antes do início da reprodução, configure `fallback_to_alsa: true` e selecione a saída convencional em `output`. Preserve `input` para manter o microfone USB. O ajuste pelo touchscreen continua sendo da saída convencional.

Comandos homologados pelo mantenedor:

```bash
aplay -q -D lumi_speaker /usr/share/sounds/alsa/Front_Center.wav
aplay -D 'bluealsa:DEV=41:42:9B:14:E3:38,PROFILE=a2dp,SRV=org.bluealsa' /usr/share/sounds/alsa/Front_Center.wav
```

Use o alias com `plug` configurado em ALSA para a conversão automática. A forma `plug:bluealsa:DEV=...` falhou na interpretação dos parâmetros. Para conferir a configuração da aplicação sem conectar ou reproduzir:

```bash
cd ~/lumi
python3 scripts/lumi-speech.py --check-output
arecord -l
aplay -L
bluetoothctl info 41:42:9B:14:E3:38
bluealsa-cli list-pcms
systemctl is-active bluetooth bluealsa
journalctl -u lumi-speech -u lumi-listening -n 80
```

Se a caixa estiver conectada sem PCM A2DP, confira se ela oferece o perfil de saída, se o áudio não está ocupado por outro host e se BlueALSA está ativo. Se o alias estiver ausente, confira o `hint` em ALSA. Execute o diagnóstico como o usuário dos serviços LUMI para detectar diferenças de permissão. Quando a caixa estiver desligada, o fluxo encerra a fala com erro ou usa o fallback explícito. Ligar a caixa e disparar outra fala permite nova tentativa.

## Implantação e rollback

No Pi homologado os pacotes já estão presentes. Em novas instalações, use `ENABLE_BLUETOOTH_AUDIO=yes`, `BLUETOOTH_AUDIO_ADDRESS` e `BLUETOOTH_AUDIO_PCM` no `local.env` do `lumi-config` com um checkout candidato que inclua BT-AUDIO-01. A etapa `bash install.sh --only system` instala BlueZ e BlueALSA e habilita os serviços. A etapa `lumi` só inicializa `audio.json` quando ele não existe. Em um sistema provisionado, ajuste apenas sua seção Bluetooth e preserve os demais parâmetros.

1. Em `~/lumi`, confira `git status --short`. Faça backup de `config/audio.json` e dos cinco arquivos de runtime listados abaixo antes de aplicar o candidato. Abra um shell no Pi como `lumi_admin` e execute:

   ```bash
   cd ~/lumi
   backup=$(mktemp -d "$HOME/lumi-audio-backup.XXXXXX")
   cp -a --parents config/audio.json speech/{playback,process,cue}.py \
     ui/providers/audio_config.py scripts/lumi-speech.py "$backup/"
   printf 'Backup: %s\n' "$backup"
   ```

2. Sincronize somente esses cinco arquivos do checkout revisado, preservando os overlays que o Pi usa para memória. No notebook, a partir da raiz do checkout LUMI:

   ```bash
   rsync -avR speech/{playback,process,cue}.py ui/providers/audio_config.py \
     scripts/lumi-speech.py lumi:/home/lumi_admin/lumi/
   ```

3. Edite `config/audio.json` no Pi. Valide com `python3 scripts/lumi-speech.py --check-output`. Reinicie `sudo systemctl restart lumi-speech lumi-listening` e confira `systemctl is-active lumi-speech lumi-listening`.
4. Para voltar à saída anterior, defina `enabled: false` e confirme com o diagnóstico. Para rollback completo, copie `cp -a "$backup"/. "$HOME/lumi/"` no shell que registrou o backup e reinicie os mesmos dois serviços. Preserve o BlueZ/BlueALSA e o arquivo ALSA preexistentes.

## Roteiro de homologação física

- Confirme o tom em `lumi_speaker` e ouça Piper e eSpeak NG, com a conta de serviço. Use WAVs mono e estéreo e confira as taxas dos motores.
- Confirme a captura USB. Diga “Lumi”, faça uma pergunta que exija Ollama e ouça a resposta; confira no journal a correlação dos eventos do pedido. Repita pelo botão de microfone. Observe se a própria resposta provoca ativação. Se necessário, ajuste `tail_ms` e repita.
- Desligue a caixa e dispare uma resposta. Confira o encerramento limitado, o estado da interface, a captura e os logs. Ligue a caixa e repita para validar a reconexão. Faça o mesmo após um reboot autorizado e confira a persistência do JSON e dos serviços.
- Com fallback explícito, repita a indisponibilidade e verifique a saída convencional. Desative o fallback novamente se o ambiente preferir silêncio.
- Durante uma fala, registre CPU e RSS de `bluetoothd`, `bluealsa` e `aplay`, além de RAM/swap do sistema. Diferencie médias de picos e tempo total de reprodução de latência.
- Registre o resultado observado, a revisão e a decisão de aceite no histórico antes de publicar.
