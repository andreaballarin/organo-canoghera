# Ripristino: ricostruire il PC organo e NetDaC

> **NON PROVATA.** Questa procedura è stata ricostruita dai file del repository e dagli audit. L'autore non l'ha mai eseguita da un disco vuoto. Segui i passi con giudizio e controlla ogni comando prima di lanciarlo.
>
> **Attenzione ai dischi.** Alcuni passi cancellano un disco intero. Prima di ogni scrittura su `/dev/sdX` controlla con `lsblk` che sia il disco giusto.

Gli indirizzi e le versioni sono in [panoramica.md](panoramica.md). I file di partenza sono in `config/`: il percorso nel repository corrisponde al percorso sulla macchina (`config/etc/...` → `/etc/...`, `config/home/grandorgue/...` → `/home/grandorgue/...`).

## Come leggere le etichette

- **verificato**: eseguito sul sistema vero e annotato in un file datato del repository.
- **non verificato**: ricavato da un file o da un documento, mai eseguito.
- **teoria**: dedotto, senza un file che lo provi.

## Cosa serve prima di iniziare

Non sono nel repository, e non si possono ottenere da qui:

- **I campioni audio** (circa 10 GB, cartelle `~/000322`, `~/000371`, `~/000375`, `~/000878`, `~/001302`, `~/001303`). Sono probabilmente commerciali: vedi [NOTICE.md](../NOTICE.md). Chi non li ha non può ricostruire il suono di questo organo; deve usarne altri.
- **La cache di GrandOrgue** (circa 6 GB, `~/GrandOrgueCache`): si rigenera al primo avvio, ma è lenta da ricostruire su chiavetta USB.
- **Un'immagine completa del disco del PC organo.** L'autore non ne ha ancora una (`TODO.md`: "immagine completa della chiavetta USB (Clonezilla)"). Chi segue questa pagina deve farne una propria sul suo impianto prima di cambiare qualcosa.

## PC organo

1. **Installare Xubuntu 16.04** su un disco di almeno 58 GB, con btrfs e i subvolumi `@` e `@home` (vedi `config/etc/fstab`). Autologin per l'utente `grandorgue`. — *non verificato.*
2. **Copiare i file di `config/etc/`** nei percorsi corrispondenti (`lightdm`, `fstab`, `hosts`, `hostname`, `cron.d/ora-da-netdac`, `default/apport` con `enabled=0`, `security/limits.d/audio.conf`, `update-manager/release-upgrades` con `Prompt=never`). Controllare `fstab`: contiene l'UUID del disco originale e va adattato. — *non verificato.*
3. **Indirizzo statico 10.0.0.101** sulla connessione cablata. — *verificato il 24/11/2026* sulla macchina originale (`TODO.md`).
4. **Installare GrandOrgue 0.3.1.2217** dal repository elencato in `config/etc/apt/sources.list.d/grandorgue.list`. È un repository personale su OBS: può non esistere più. — *non verificato.*
5. **Copiare i campioni** nella home di `grandorgue`, poi i file `.organ` e la configurazione: `velesovo4.organ`, `GrandOrgueConfig`, `GrandOrgueData/`. — *non verificato.*
6. **Copiare `startup.sh`, la cartella `organo/` e le icone del desktop** da `config/home/grandorgue/`, con `.config/autostart/organo.desktop` e le righe di crontab di `grandorgue` (`netdac_log.sh` ogni minuto). — *non verificato.*
7. **Chiave SSH verso NetDaC**: generare una chiave ECDSA per `grandorgue`, aggiungerla ad `authorized_keys` di NetDaC (vedi sotto) e salvare l'host in `known_hosts`. — *verificato il 24/11/2026* sulle macchine originali (`config/netdac/README.md`).
8. **Riavviare** e controllare che compaia la schermata di stato e che JACK aspetti il master. — *teoria* per una installazione nuova.

## NetDaC

1. Procurarsi una chiavetta USB nuova, di marca (la vecchia si sta degradando). — *verificato*: letture instabili della chiavetta originale, 7 letture del 24/11/2026 (`config/netdac/README.md`).
2. Scrivere l'immagine `netdac-nuova-2026-11-24.img` sulla chiavetta con `dd`, controllando prima con `lsblk` il nome del disco. L'immagine **non è nel repository**: è nel backup dell'autore. — *verificato* sulla chiavetta Kingston il 24/11/2026.
3. Controllare che `config/netdac/proposta/startup.sh`, la cartella `ssh/` e la chiave dell'host siano sulla partizione FAT. La chiave privata dell'host non è nel repository. — *verificato* il 24/11/2026.
4. Avviare NetDaC con il cavo di rete collegato al PC organo, e controllare `http://10.0.0.100/stato.txt` o `net.txt`: deve dire "Connected :-)". — *verificato* il 24/11/2026.
5. Ancora da verificare su NetDaC vero: la resa del riquadro di stato sul monitor e la convivenza con `getty` su `tty1`. — *non verificato.*

## Cose che non sono coperte

Il collegamento della console (tastiere e interfaccia MIDI), l'amplificatore, le casse, il BIOS e la batteria dell'orologio del PC organo non sono documentati in modo da poterli ricostruire da qui.
