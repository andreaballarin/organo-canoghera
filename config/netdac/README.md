# NetDaC v0.1: il computer dell'impianto audio (master)

NetDaC è il computer a cui è collegata la scheda audio che porta il suono alle casse. Riceve dal PC organo 8 canali audio via rete (netjack1/netone) e li manda alle uscite della scheda. Nell'audit è il "PC master" (§8.9 di [audit_organo_2026-10-24.md](../../audit_organo_2026-10-24.md)).

Questi file sono stati letti il 2026-11-24 dalla chiavetta di avvio di NetDaC, collegata in sola lettura al PC organo. NetDaC era spento.

## In breve

| | |
|---|---|
| IP | 10.0.0.100 (statico, impostato da `startup.sh`) |
| Sistema | Buildroot 2016.08, kernel 4.6.7-rt11, tutto in RAM |
| Audio | `jackd -R -d alsa -r 48000 -p 256` + `jack_netsource -H 10.0.0.101 -i 8 -n 2` |
| Accesso | SSH dropbear 2016.74 (solo `root`, password sconosciuta), FTP anonimo, web su porta 80 |
| Log | `http://10.0.0.100/jackd.txt`, `http://10.0.0.100/net.txt` |

## Come si avvia

1. GRUB legacy (`chiavetta/grub/menu.lst`, voce "NetDAC v0.1") carica il kernel `netdac-pc` e il root filesystem `rootfs-pc.cpio` in RAM.
2. BusyBox init esegue gli script di `/etc/init.d` (rete, dropbear, ftp, web) e poi `rcS` ([rootfs/etc/init.d/rcS](rootfs/etc/init.d/rcS)).
3. `rcS` monta in sola lettura la partizione FAT con UUID `1010-1010` e copia `startup.sh` in RAM. Poi smonta la chiavetta ed esegue `startup.sh`. Se la partizione non c'è, riprova all'infinito.

Per cambiare il comportamento di NetDaC basta modificare `startup.sh` sulla chiavetta, che si può fare da qualsiasi PC. Il resto del sistema è dentro il cpio e cambiarlo richiede di ricostruirlo.

## Contenuto

- `chiavetta/`: i file di testo della partizione FAT, uguali all'originale.
  - `startup.sh`: lo script in uso, del 18/01/2018. Manda i canali 1–6 sulle uscite 3/4 e i canali 7/8 sulle uscite 1/2.
  - `startup.sh.20180118`: la versione precedente, con i canali 1–8 su 8 uscite distinte.
  - `startup_soar.sh`, `startup_soar2.sh`, `startup_stx2.sh`: varianti del 2016, mai eseguite (forse per altre schede audio).
  - `grub/menu.lst`
- `rootfs/`: i file di configurazione estratti da `rootfs-pc.cpio` (init, servizi, rete, web).
- `rootfs-elenco-file.txt`, `rootfs-md5.txt`: l'elenco completo del root filesystem e gli MD5 dei file (dall'immagine ricostruita).

Il kernel e il cpio non sono nel repo perché sono binari: sono nell'immagine di backup.

## ⚠ La chiavetta si sta degradando

La chiavetta è un modello senza marca (USB `abcd:1234`, "UDisk", 8 GB). Letta 7 volte di fila con `dd iflag=direct`, restituisce dati diversi in 25 blocchi da 1 MB su 128. Contando byte per byte:

- 16.872 byte instabili, di cui 5.025 incerti anche a maggioranza (il valore più frequente vince per un solo voto).
- Stabili: GRUB, kernel `netdac-pc` e tutti gli script.
- Instabili: 10 file dentro `rootfs-pc.cpio`. Nella tabella, "concordi" conta quante delle 7 letture danno lo stesso contenuto.

| File | Letture concordi | Serve a NetDaC? |
|---|---|---|
| `lib/libc-2.23.so` | 6/7 | **Sì**, a tutti i programmi |
| `boot/bzImage` | 4/7 | No: è una copia del kernel, ripristinata da `netdac-pc` |
| `usr/lib/libnl-route-3.so…` | 3/7 | Rete Wi-Fi/connman, probabilmente no |
| `usr/lib/libdbus-glib-1.so…` | 3/7 | Probabilmente no |
| `lib/modules/…/snd-nm256.ko` | 2/7 | No: scheda audio NeoMagic di vecchi portatili |
| `lib/firmware/iwlwifi-*` (5 file) | 2–6/7 | No: firmware Wi-Fi Intel |

NetDaC carica il cpio a ogni avvio, quindi **ogni avvio legge una versione leggermente diversa**. Se in RAM finisce una `libc` corrotta, i programmi possono andare in crash in modo casuale.

**Da fare:** copiare l'immagine ricostruita su una chiavetta nuova di marca, provarla e tenere la vecchia come riserva.

## Proposta: nuovo `startup.sh`, SSH e riquadro di stato (non ancora su NetDaC)

`proposta/` contiene i file da aggiungere alla partizione FAT della chiavetta:

- `startup.sh`: fa le stesse cose dell'originale, con la stessa mappa dei canali e gli stessi parametri, più queste:
  - **Attese con un limite** per scheda di rete, cavo e scheda audio, al posto dei `sleep` fissi. Controlla che JACK risponda e che le porte `net:capture_*` esistano prima di collegarle.
  - **Sorveglianza**: ogni 5 s controlla `jackd` e `jack_netsource` e, se uno si è fermato, lo rilancia e rifà i collegamenti.
  - **Riquadro di stato** su `tty1` (lo schermo HDMI), ridisegnato quando qualcosa cambia: rete, PC organo, scheda, JACK, ricezione, uscite, SSH, riavvii.
  - **File per la dashboard**: `stato.txt` (righe `chiave=valore`), aggiornato ogni 5 s, e il log `avvio.txt`, tutti e due in `/var/www/data`. Si leggono su `http://10.0.0.100/stato.txt` o via SSH.
  - **SSH con chiave**: rimonta la chiavetta in sola lettura e copia `ssh/authorized_keys` in `/root/.ssh/` e `ssh/dropbear_ecdsa_host_key` in `/etc/dropbear/`, poi riavvia dropbear. La chiave dell'host è fissa, quindi l'impronta non cambia a ogni avvio.
- `ssh/authorized_keys`: le chiavi ECDSA del PC organo (`grandorgue`, `~/.ssh/id_ecdsa`, per la dashboard) e del PC Windows (`~/.ssh/netdac_ecdsa`, per la manutenzione). Il dropbear 2016.74 non supporta ed25519.
- `ssh/known_hosts`: la chiave pubblica dell'host NetDaC (impronta `SHA256:vYpszBU7wKXRicaVzVGo/+SxSTKEOvkzXFfNF6gGKT8`). È già in `~/.ssh/known_hosts` sul PC organo e su Windows, insieme a una voce `Host netdac` in `~/.ssh/config`: `ssh netdac`.

La chiave privata dell'host **non è nel repo**: è nel backup (`netdac_dropbear_ecdsa_host_key`) e nella chiavetta nuova, in `ssh/`.

Provato il 2026-11-24 sul PC organo, in un namespace con processi, mount e rete isolati (il kernel 4.4 del PC organo non può eseguire il root filesystem di NetDaC, che richiede almeno il 4.6). La prova ha usato BusyBox 1.22 e JACK 1.9.11 del PC organo, il driver `dummy` e il dropbear di NetDaC. Esito:

- avvio, riquadro e `stato.txt` corretti;
- `ssh` con la chiave del PC organo riuscito, con l'impronta prevista;
- dopo `killall jackd` e dopo `killall jack_netsource`, riavvio e ricollegamento entro 5–10 s.

**Su NetDaC vero** (24/11, sera, chiavetta Kingston DataTraveler 3.0 da 32 GB):

- Scheda audio: **Asus Xonar STX II + H6** (`AV200 - Xonar STX II+H6`, 8 uscite), JACK 1.9.10.
- Tutti gli 8 collegamenti sono riusciti, il PC organo si è collegato (`net.txt`: "Connected :-)") e `ssh netdac` funziona con la chiave.
- Un difetto trovato e corretto: dropbear cerca il nome del client e, senza un DNS che risponda (connman mette `nameserver 127.0.0.1`), aspettava **20 s** prima di rispondere. Ora `startup.sh` mette in `/etc/hosts` tutti gli indirizzi 10.0.0.x, e la connessione è immediata (0,2 s).
- Ancora da verificare: la resa del riquadro sul monitor e la convivenza con `getty` su `tty1`.

Gli script originali restano sulla chiavetta: il precedente `startup.sh` diventa `startup.sh.20261124`. Per tornare indietro basta copiarlo su `startup.sh`.

## Log salvati sul PC organo

NetDaC tiene i log in RAM e li perde a ogni riavvio. Per questo il PC organo li copia ogni minuto con [organo/netdac_log.sh](../home/grandorgue/organo/netdac_log.sh), lanciato dalla crontab di `grandorgue` (`* * * * * /home/grandorgue/organo/netdac_log.sh`).

- **Dove finiscono:** `~/.log/organo/netdac/AAAA-MM-GG_HHMMSS/`, una cartella per ogni avvio di NetDaC. Il nome usa l'ora di avvio secondo l'orologio di NetDaC, che è giusto (quello del PC organo è indietro).
- **Cosa contiene ogni cartella:** `stato.txt`, `avvio.txt`, `jackd.txt` e `net.txt`.
- **Pulizia:** le cartelle più vecchie di 180 giorni vengono cancellate.
- **Limite:** se NetDaC è spento o non risponde, lo script non fa niente. Gli eventi dell'ultimo minuto prima di uno spegnimento si perdono.

## Backup

Sul PC Windows, in `C:\Users\andrea\Documents\backup-organo\` (fuori dal repo):

| File | Contenuto |
|---|---|
| `netdac-ricostruita-2026-11-24.img` | Primi 128 MiB della chiavetta (MBR + partizione FAT), ricostruiti a maggioranza dalle 7 letture. La copia del kernel in `boot/bzImage` è stata ripristinata da `netdac-pc`. MD5 `f7e68b224a815c921f2330a70e8b070d` |
| `netdac-letture-grezze-2026-11-24.tar.gz` | Le 7 letture originali (`r1.img`…`r7.img`), per rifare l'analisi |
| `netdac-nuova-2026-11-24.img` | L'immagine ricostruita più `proposta/startup.sh` e `ssh/` (con la chiave privata dell'host). È quella da scrivere sulla chiavetta nuova. MD5 `e8c457e1eadcdcd9801e56b80500a989` (riletta dalla Kingston il 24/11, con la correzione di `/etc/hosts`) |
| `netdac_dropbear_ecdsa_host_key` | Chiave privata dell'host NetDaC (formato dropbear) |

MD5 dei file principali nell'immagine ricostruita:

```
025550b23116854e2d5cf5fe568abb49  netdac-pc
aed902a8987472c3ce06af313fb32b3d  rootfs-pc.cpio
c1ca9bc3a0f684e767134d3eb6c4e51e  grub/stage1
8965c1d211eed3355e5fbd089a0fdb0e  grub/stage2
4855b43b4f63dba509709d1276c7aee8  startup.sh
```

### Scrivere l'immagine su una chiavetta nuova

Da Linux, con la chiavetta nuova come `/dev/sdX`. Controllare con `lsblk` che sia quella giusta, perché `dd` la cancella:

```sh
sudo dd if=netdac-nuova-2026-11-24.img of=/dev/sdX bs=1M conv=fsync   # oppure netdac-ricostruita-… per l'originale
```

L'immagine copia anche l'MBR. GRUB legacy trova `stage2` per posizione sul disco, quindi la copia deve essere byte per byte, non file per file. L'UUID `1010-1010` resta uguale, quindi `rcS` trova la partizione.
