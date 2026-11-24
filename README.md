# Organo Ca' Noghera — configurazione PC GrandOrgue

Backup della configurazione del PC `studio` (192.168.4.81) che fa girare GrandOrgue nella chiesa di Santa Caterina a Ca' Noghera.

## Contenuto

- `config/` — copie dei file del PC organo, con lo stesso percorso che hanno sulla macchina (`config/etc/...` → `/etc/...`, `config/home/grandorgue/...` → `/home/grandorgue/...`).
  - `home/grandorgue/startup.sh`, `.profile` — avvio di JACK (netone) e di GrandOrgue
  - `home/grandorgue/GrandOrgueConfig` — impostazioni audio/MIDI di GrandOrgue
  - `home/grandorgue/velesovo4.organ`, `pb-original2.organ` — definizioni degli organi (ODF)
  - `home/grandorgue/GrandOrgueData*/`, `GrandOrgue/Settings/` — combinazioni (`.cmb`)
  - `etc/lightdm/` (autologin), `etc/apt/`, `etc/fstab`, `etc/ssh/sshd_config`, ecc.
- `config/netdac/` — la chiavetta di avvio di NetDaC, il computer dell'impianto audio (master, 10.0.0.100): script di avvio, configurazione, stato della chiavetta e backup.
- `snapshot/` — output di comandi per le impostazioni che non stanno in un file (risparmio energetico Xfce, light-locker, rete, pacchetti installati, hardware).
- `audit_organo_2026-10-24.md` — audit iniziale del sistema.

## Cosa NON c'è

- I campioni audio (`~/000322`, `~/000371`, `~/000375`, `~/000878`, `~/001302`, `~/001303`, circa 10 GB) e la cache di GrandOrgue (`~/GrandOrgueCache`, circa 6 GB): vanno salvati con un'immagine completa del disco.
- File con possibili segreti: `~/.bash_history`, `/etc/NetworkManager/system-connections/*`.

## Aggiornare il backup

Ripetere la copia con `pscp` (o `scp`) dagli stessi percorsi e fare il commit: `git diff` mostra cosa è cambiato sul PC organo.
