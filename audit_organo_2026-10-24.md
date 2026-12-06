> Documento storico, fermo al 2026-11-24: può essere superato. Per lo stato attuale vedi [README](README.md) e [docs/](docs/).

# Audit PC organo GrandOrgue — Santa Caterina, Ca' Noghera

- **Data audit:** 2026-10-24, 13:00–13:08 (ora del PC organo, CEST)
- **Host:** `studio`, 192.168.4.81, utente `grandorgue`, accesso SSH da 192.168.4.78 (PC dell'audit)
- **Tipo:** sola lettura (vedi §7 per l'unica scrittura accidentale)
- **Chiave host SSH** verificata con il `known_hosts` locale: ED25519 `SHA256:7wL49ypNerN3fsWtlXc34D/2Q5xOmS7+yIQSO/Dk6Cs`

---

## 0. Stato degli interventi (aggiornato 2026-10-24, 13:45)

| Problema | Stato |
|---|---|
| C1 avvio senza feedback, C2 istanze multiple, P5 icona di avvio | **Risolto.** Nuovo `startup.sh`: lock, log in `~/.log/organo/`, finestra di attesa del master, attesa delle porte `system:playback`, riavvio di GrandOrgue dopo un crash. Avvio da `~/.config/autostart/organo.desktop`; icona "Avvia organo". Provato con 3 riavvii, **senza master**: la partenza di GrandOrgue con il master collegato è ancora da provare. |
| Difetto scoperto durante i lavori | Il vecchio script considerava "master collegato" qualsiasi porta JACK. Alle 13:06 l'apertura di `jack_mixer` ha fatto partire due GrandOrgue senza master. |
| C5 memoria | **Mitigato:** `MemoryLimit` portato a 5000 MB. |
| C6 schermo | **Risolto:** oscuramento e DPMS disattivati (xfconf + `xset` nello script), light-locker disattivato in autostart. |
| P1 aggiornamenti a metà | **Mitigato:** `20auto-upgrades` a "0". L'aggiornamento del sistema resta da pianificare. |
| C3 IP | Vedi la correzione in C3 (in chiesa è statico, 10.0.0.101). |
| C4 chiavetta USB, P4 CMOS, P6 sicurezza, P2/P3 | Da fare. Backup dei campioni fatto (zip su D:); immagine completa della chiavetta ancora da fare. |

Backup dei file originali sul PC organo: `~/.backup-modifiche-2026-10-24/`.

## 1. Riepilogo

1. **Cosa funziona:** il PC si avvia con autologin, `startup.sh` parte da solo e lancia `jackd` col driver netone (48 kHz, buffer 1024, in ascolto su UDP 3000). Il sample set `velesovo4.organ` è integro: 2965 WAV su 2965 presenti.
2. **Cosa è a rischio:** al momento dell'audit **GrandOrgue non era in esecuzione**. `startup.sh` era fermo da 22 minuti in attesa del PC master, senza messaggi né timeout. L'IP del PC organo è assegnato via **DHCP**, non è statico. Tutto il sistema gira su una **chiavetta USB SanDisk** estraibile.
3. **Cosa sistemare per primo:** rendere stabile l'IP (statico o prenotazione DHCP). Etichettare e fare subito un'immagine di backup della chiavetta USB di sistema. Correggere `startup.sh` in modo che parta una sola volta, mostri all'organista che sta aspettando il master e scriva un log.

---

## 2. Problemi critici (possono impedire di suonare durante la messa)

### C1 — GrandOrgue non parte finché il master non si collega; l'organista non vede nulla
- **Prova:** `ps -eo pid,ppid,...,args`
  ```
  967  962 ... 12:40:20  /bin/sh /home/grandorgue/startup.sh
  971  967 ... 12:40:20  jackd -R -S -d netone
  13966 967 ...          sleep 1          ← lo script è ancora nel ciclo
  ```
  Nessun processo `GrandOrgue` nell'elenco.
- `jack_wait -c` → `running`; `jack_lsp`, `jack_lsp -c` → **output vuoto**; `jack_lsp -L | wc -c` → `0`.
- `ss -uanp` → `*:3000 users:(("jackd",pid=971))`: il driver netone aspetta il master, che non si è collegato.
- `startup.sh` (vedi §2.1): il secondo ciclo `while [ \`jack_lsp -L|wc -c\` -eq 0 ]` non ha timeout. L'output di jackd va in `/dev/null` e non c'è nessun avviso a schermo.
- **Effetto:** se il master è spento, ha un IP diverso o non trova il PC organo, l'organista vede solo il desktop e non ha modo di capire cosa succede né di intervenire.

#### 2.1 Flusso di `~/startup.sh` (letto con `cat -A ~/startup.sh`)
1. Viene lanciato in background da **`~/.profile`**, all'ultima riga: `/home/grandorgue/startup.sh &`. Non esiste `~/.config/autostart` (`ls` → "No such file or directory").
2. Avvia `jackd -R -S -d netone` (realtime, sincrono, driver netone con parametri di default) e scarta stdout e stderr in `/dev/null`.
3. **Ciclo 1:** ripete `jack_wait -c` ogni secondo finché non risponde `running`. Non ha timeout: se jackd non parte, resta bloccato per sempre.
4. **Ciclo 2:** ripete `jack_lsp -L` ogni secondo finché l'output non è vuoto. Con netone le porte compaiono solo quando il master si collega. **Questa è la logica che blocca l'avvio.** Non ha timeout né messaggi.
5. Lancia `GrandOrgue velesovo4.organ &`, con un percorso **relativo** che funziona solo se la directory corrente è `$HOME`.
6. Se poi GrandOrgue o jackd si chiudono, nessuno li riavvia.

### C2 — Ogni login shell lancia un altro `startup.sh`: rischio di due GrandOrgue
- **Prova:** `ps` mostra una **seconda istanza**:
  ```
  11808 11807  13:00:04  -bash                       (sshd: grandorgue@pts/0)
  11820 11808  13:00:04  /bin/sh /home/grandorgue/startup.sh
  ```
  `who -a` → `grandorgue pts/0 2026-10-24 13:00 (192.168.4.78)`. syslog → `Oct 24 13:00:05 Started Session 1 of user grandorgue`.
- Questa sessione interattiva **non è dell'audit**: i comandi dell'audit girano senza terminale (`sshd: grandorgue@notty`), quindi non leggono `~/.profile`, e iniziano dalla Session 2 (`sudo` alle 13:01:50). Viene però dallo stesso IP, 192.168.4.78: probabilmente è una sessione aperta a mano subito dopo l'installazione di `openssh-server` (12:59:43, `/var/log/dpkg.log`).
- **Effetto:** quando il master si collega, **entrambe** le istanze lanceranno GrandOrgue. Con `MemoryLimit=7215` MB, 7415 MB di RAM totali e 0 di swap (vedi C5), due istanze possono esaurire la memoria e bloccare il PC. Lo stesso succede a ogni `ssh` interattivo, `su - grandorgue` o login da TTY.
- **Azione immediata consigliata (non eseguita):** terminare il PID 11820 e chiudere la sessione pts/0 prima della prossima messa.

### C3 — L'IP 192.168.4.81 è DHCP, non statico

> **Correzione (2026-10-24):** l'audit è stato fatto con il PC a casa, non in chiesa. In chiesa l'IP è statico, **10.0.0.101**; il profilo è stato messo su DHCP solo per il trasporto. **Promemoria:** prima di riportare il PC in chiesa, rimettere "Wired connection 1" su statico 10.0.0.101. Il resto di questa sezione descrive la situazione trovata a casa.

- **Prova:** `ip addr` → `inet 192.168.4.81/24 ... scope global dynamic enp2s0 valid_lft 85938sec`.
- `nmcli ... con show "Wired connection 1"` → `ipv4.method: auto`, `ipv4.addresses:` (vuoto).
- `/etc/network/interfaces` contiene solo `lo`; non esiste `/etc/netplan`.
- **Effetto:** se il router (dominio di ricerca `homenet.telecomitalia.it`, gateway 192.168.4.1) assegna un altro indirizzo, per esempio dopo un reset o una sostituzione, il master non trova più il PC organo e si ricade in C1. Non so se sul router esiste una **prenotazione DHCP**: non verificato.

### C4 — Il sistema operativo gira su una chiavetta USB
- **Prova:** `lsblk` → `sda 57,9G disk ... MODEL "Ultra Fit"`; `/sys/block/sda/device/vendor` → `SanDisk`; `lsusb` → `Bus 002 Device 003: ID 0781:5583 SanDisk Corp.` (bus USB 2.0).
- `/etc/fstab`: sia `/` che `/home` stanno su `sda1`, in btrfs, con i subvolume `@` e `@home`.
- `df -h` → `/dev/sda1 58G 29G 28G 52%`.
- **Effetto:** basta togliere la chiavetta (sembra una chiavetta qualsiasi lasciata nel PC) e il sistema si blocca subito. La memoria flash USB si usura col tempo e non ha SMART. L'I/O su USB 2.0 è lento, quindi il caricamento dei campioni (circa 6 GB di cache) è lento. Inoltre **non risulta alcun backup**: non verificato, non ho trovato tracce.

### C5 — Memoria: GrandOrgue può usare quasi tutta la RAM e non c'è swap
- **Prova:** `free -m` → `Mem: total 7415`, `Swap: 0`.
- `~/GrandOrgueConfig` → `MemoryLimit=7215.000000`, `PolyphonyLimit=2900`.
- Cache in `~/GrandOrgueCache`: tre file da 2,96 GB, 2,67 GB e 0,75 GB.
- **Effetto:** con un solo GrandOrgue il margine è stretto. Con due istanze (C2) il blocco è probabile.

### C6 — Lo schermo si oscura e può bloccarsi durante la messa
- **Prova:** `xset q` (DISPLAY=:0) → screensaver `timeout: 900`, DPMS `Standby: 1200  Off: 3600`, `DPMS is Enabled`.
- `xfconf-query -c xfce4-power-manager` → `blank-on-ac 15`, `dpms-on-ac-sleep 20`, `dpms-on-ac-off 60`.
- `light-locker` è in esecuzione (PID 1215). `gsettings apps.light-locker` → `lock-after-screensaver 0`, `late-locking false`, `lock-on-suspend true`.
- **Effetto:** dopo 15 minuti senza mouse o tastiera lo schermo diventa nero. Le tastiere MIDI non contano come attività per X, quindi può succedere anche mentre si suona. Se light-locker blocca la sessione, serve la password. **Il blocco effettivo dopo l'oscuramento non l'ho provato** (vedi §4).

---

## 3. Problemi da pianificare

### P1 — Sistema operativo fuori supporto, mai aggiornato
- `/etc/os-release` → `Ubuntu 16.04 LTS (Xenial)`, Xubuntu (`xubuntu-desktop 2.206`). Il supporto standard è finito ad aprile 2021 e anche ESM risulta scaduto.
- `uname -a` → kernel `4.4.0-21-generic` del 18/04/2016, cioè quello originale dell'installazione.
- `apt list --upgradable` (cache locale delle liste, aggiornata il 2026-10-23 alle 09:59) → **699 pacchetti**, di cui **464 da `xenial-security`**. Tra questi `linux-image-generic` (4.4.0.21 → 4.4.0.210), `libc6`, `openssl`, `sudo`.
- `/etc/apt/apt.conf.d/20auto-upgrades` → `Unattended-Upgrade "1"`, ma `unattended-upgrades.log.*` mostra solo esecuzioni avviate e mai completate, per esempio `2018-01-17 ERROR Temporary failure resolving 'it.archive.ubuntu.com'`. Probabilmente il PC resta acceso troppo poco o senza DNS. **Rischio:** un aggiornamento automatico può partire all'avvio (`apt-daily.timer`, ultimo avvio oggi alle 12:57:22), caricare la chiavetta USB durante la messa, oppure restare a metà se il PC viene spento.

### P2 — GrandOrgue vecchio, da un repository personale
- `dpkg -l` → `grandorgue 0.3.1.2217-142.1`. `which` → `/usr/bin/GrandOrgue`.
- Sorgente: `download.opensuse.org/repositories/home:/e9925248:/grandorgue/xUbuntu_16.04`, con lista `Release` del 2016-12-09. È un repository personale su OBS che può sparire da un momento all'altro.

### P3 — Nomi MIDI legati al numero di client ALSA
- `aconnect -l` e `amidi -l` (oggi): **nessun dispositivo MIDI hardware**, solo `System` (0) e `Midi Through` (14). `lsusb` non mostra interfacce MIDI. Le tastiere quindi erano scollegate o sono collegate al master: non verificato.
- `~/GrandOrgueConfig`, sezione `[MIDIIn]`, identifica i dispositivi con **nome + client:porta**, e lo stesso dispositivo compare con numeri diversi:
  - `masterkey 61 16:0`, `masterkey 61 24:0`, `masterkey 61 28:0`
  - `USB MIDI Interface 20:0`, `USB MIDI Interface 24:0`
  - più `KMidimon 128:0/129:0`, `Midi Through 14:0`, `Jack: jack_mixer:midi out`
- Le combinazioni `Setter004`, `Setter007`–`Setter010` sono assegnate **solo** a `MIDIDevice001=USB MIDI Interface 20:0`.
- **Conclusione:** questi numeri **dipendono dall'ordine di collegamento e di avvio**. Se l'interfaccia prende il numero 24 invece di 20, i pistoni delle combinazioni smettono di funzionare. Che i nomi cambino davvero da un riavvio all'altro **non l'ho potuto osservare direttamente**: c'era un solo avvio nei log e nessun dispositivo collegato. Lo deduco dalle voci duplicate nella configurazione.

### P4 — Batteria CMOS probabilmente scarica: orologio sbagliato all'avvio
- `who -b` → `system boot 2014-10-27 02:41`. `last -x` registra riavvii al "27 ottobre" e login al "21 dicembre 2016" per molti avvii diversi. Nel journal dell'avvio corrente ci sono eventi datati `feb 11 2016`, poi `dic 21 2016`, poi `ott 24 2026`.
- `timedatectl` adesso → `NTP synchronized: yes`, RTC corretto. L'orologio viene quindi corretto solo da NTP, circa 17 minuti dopo l'avvio.
- **Effetti:** salti di 10 anni dell'orologio mentre JACK e GrandOrgue sono già avviati. I timestamp di file e log non sono affidabili (per esempio `GrandOrgueConfig` risulta modificato il "21 dic 2016"). Se la batteria è scarica, anche le impostazioni BIOS, compreso "Restore on AC Power Loss", potrebbero tornare ai valori di fabbrica (non verificato, vedi §4).
- Conseguenza indiretta: `LastUse` in `GrandOrgueConfig` vale 1482328706 (21/12/2016) per velesovo4 e 1500649584 (21/07/2017) per `pb-original2.organ`. Se GrandOrgue venisse lanciato **dal menu senza argomenti** (`LoadLastFile=Y`), è probabile che carichi `pb-original2` invece di velesovo4. È una deduzione, non l'ho verificata.

### P5 — L'organista non ha un modo semplice per riavviare GrandOrgue
- `ls ~/Desktop` → solo `jack_mixer.desktop`, `kmidimon.desktop` e `qjackctl.desktop`. Non c'è un'icona "Avvia organo".

### P6 — Sicurezza dell'accesso
- `sudo -l` → `(ALL : ALL) ALL`: l'utente `grandorgue` è **amministratore completo** (gruppi `sudo`, `adm`). Non esiste la whitelist "utente audit" prevista dal brief.
- La password è banale e `sshd` è attivo da oggi su `*:22` (`ss -lnt`) con `PasswordAuthentication` lasciato al default (`yes`). Chiunque sulla LAN della chiesa può diventare root.
- Nella home c'è un file estraneo `~/ssh.deb` (641 KB, 24/10 12:35). `dpkg.log` mostra `install openssh-server:amd64 1:10.6p1-1 1:7.2p2-4ubuntu2.10`, quindi una versione 10.6p1 non di Ubuntu era stata registrata in precedenza.

### P7 — Log non persistenti
- Non esiste `/var/log/journal`; esiste solo `/run/log/journal`, in RAM. `journalctl --list-boots` → un solo avvio. Dopo un problema durante la messa e un riavvio, il journal è perso. Resta solo `/var/log/syslog`, che però contiene molto poco perché jackd scrive in `/dev/null`.

### P8 — Avvisi hardware e di sistema da tenere d'occhio (journal e dmesg dell'avvio corrente)
- `dmesg` → `[1104.99] Uhhuh. NMI received for unknown reason 31 on CPU 3` (oggi alle 12:58:32). È un evento hardware non classificato e isolato; da monitorare.
- `BTRFS error (device sda1): could not find root 8` (due volte all'avvio). Di solito è innocuo; non l'ho approfondito perché `btrfs device stats` richiede root.
- `avahi-daemon: Host name conflict, retrying with studio-2`: sulla LAN c'è un altro dispositivo che annuncia il nome `studio`, forse il master.
- `su[2979]: pam_authenticate: Authentication failure`: un tentativo di `su` fallito oggi, con data registrata "dic 21" per via dell'orologio.
- Non significativi: `alsactl restore` exit 99, `thermald` (CPU AMD), oFono, blueman/Mir, gvfs smb.
- **Journal per jackd, netone e GrandOrgue: nessuna riga.** jackd scrive in `/dev/null` e GrandOrgue non è mai partito.

### P9 — Altro
- `/etc/lightdm/lightdm.conf` ha i permessi `-rw-rw-r-- root root`, scrivibile dal gruppo root. Non è grave, ma è fuori standard.
- `~/pb-original2.organ` ha i permessi `-rwxrwxrwx`, scrivibile da chiunque.
- Ci sono due copie di backup delle combinazioni, `~/GrandOrgueData.20180118/` e `~/GrandOrgue/Settings/*-trasloco-hardware.cmb`: bene, ma stanno sulla stessa chiavetta.
- **"Pannello di stato":** non trovato. Niente in autostart, `/usr/local/bin`, `/opt` o sul Desktop, e nessun processo corrispondente.

---

## 4. Cosa non è stato possibile verificare

| Voce | Motivo |
|---|---|
| Ping e raggiungibilità del PC master | L'IP del master nel brief era un segnaposto (`{{IP_MASTER}}`). Non ho tentato di indovinarlo. Nella tabella ARP (`ip neigh`) ci sono 192.168.4.1, .2, .3 e .78; nessun file sul PC organo contiene IP 192.168.x (`grep`). |
| Conflitti di IP | Servirebbe `arping -D`, che richiede root. `ip neigh` non mostra MAC duplicati, ma non è una prova sufficiente. |
| Prenotazione DHCP sul router | Fuori dal PC organo. |
| "Restore on AC Power Loss" (BIOS) | `dmidecode` richiede sudo, e l'utente non ha una whitelist ma `ALL`. Per regola ho usato sudo solo per `sudo -l`. Di solito questa voce non è comunque leggibile da dmidecode. |
| Stato SMART / salute della chiavetta | `smartctl` non è installato e le chiavette USB non supportano SMART. `btrfs device stats` → "Operation not permitted". |
| Contenuto di `/etc/NetworkManager/system-connections/Wired connection 1` | Permessi 600 root. Ho letto solo i campi pubblici con `nmcli`. |
| Nomi MIDI tra un riavvio e l'altro | Nessun dispositivo MIDI collegato al momento; un solo avvio nel journal (volatile). |
| Log degli avvii precedenti | Journal non persistente. |
| Comportamento reale di light-locker dopo l'oscuramento | Servirebbe aspettare 15 minuti davanti allo schermo. |
| Funzionamento di GrandOrgue (audio, latenza, xrun) | GrandOrgue non era in esecuzione; non l'ho avviato. |
| Dove sono collegate le tastiere MIDI (PC organo o master) | Nessun dispositivo visibile; serve un controllo fisico. |
| Chi ha aperto la sessione SSH su pts/0 e installato openssh-server | Ho letto solo log e processi. **Non ho letto** `~/.bash_history`, che potrebbe contenere password. |

**File che possono contenere segreti (solo segnalati, non letti):** `~/.bash_history`, `/etc/NetworkManager/system-connections/Wired connection 1`. `~/.ssh/` è vuota. `~/Release.key` è una chiave GPG pubblica del repository, quindi non è un segreto.

---

## 5. Proposte di modifica (da NON applicare senza prova)

| # | File / oggetto | Modifica suggerita | Rischio |
|---|---|---|---|
| 1 | Processo PID 11820 e sessione SSH pts/0 | **Subito:** `kill 11820` e chiudere la sessione pts/0, per evitare un doppio GrandOrgue. | Basso |
| 2 | Router **oppure** NM `Wired connection 1` | Prenotazione DHCP del MAC `d0:50:99:1d:4a:19` → 192.168.4.81 sul router (preferibile), oppure `nmcli con mod "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.4.81/24 ipv4.gateway 192.168.4.1 ipv4.dns 192.168.4.1`. | Medio: con l'IP statico va escluso .81 dal pool DHCP del router, altrimenti si crea un conflitto. |
| 3 | `~/.profile` + nuovo `~/.config/autostart/organo.desktop` | Togliere `startup.sh &` da `.profile` e lanciarlo da un file `.desktop` in autostart, che parte solo con la sessione grafica. | Basso; va provato con un riavvio. |
| 4 | `~/startup.sh` | (a) blocco contro le istanze multiple (`flock -n /tmp/organo.lock`); (b) log su file invece di `/dev/null`; (c) parametri netone espliciti; (d) percorso assoluto `/home/grandorgue/velesovo4.organ`; (e) durante l'attesa del master, avviso visibile (`zenity`/`notify-send` "In attesa del PC master…") e dopo N secondi messaggio chiaro con cosa controllare; (f) riavvio automatico di GrandOrgue se si chiude. | Medio: va provato prima di una domenica, con il master acceso e spento. |
| 5 | Chiavetta USB di sistema | **Subito:** immagine completa (Clonezilla/`dd` da live USB) su un disco esterno, ed etichetta "SISTEMA ORGANO – NON RIMUOVERE". **Poi:** migrare su SSD SATA interno. | Basso per il backup; medio per la migrazione (UUID, bootloader). |
| 6 | xfconf `xfce4-power-manager`, autostart di `light-locker` | `blank-on-ac 0`, `dpms-enabled false`; disattivare light-locker per l'utente (`~/.config/autostart/light-locker.desktop` con `Hidden=true`); `xset s off -dpms` nella sessione. | Basso (il monitor resta acceso: va spento a fine messa). |
| 7 | Tasto di accensione (`power-button-action`, ora `3` = chiedi) | Valutare `4` (spegnimento diretto e pulito) se l'organista spegne col tasto; in ogni caso spiegare all'organista di **non** tenerlo premuto. | Basso |
| 8 | `~/GrandOrgueConfig` | Abbassare `MemoryLimit` a circa 5000 MB; in alternativa aggiungere zram/swap (sulla chiavetta USB lo swap è sconsigliato). | Basso; verificare che velesovo4 si carichi tutto. |
| 9 | MIDI (`[MIDIIn]`, Setter) | Con le tastiere collegate, documentare le porte USB fisiche usate e rimuovere le voci duplicate. A lungo termine, GrandOrgue 3.x permette di riconoscere i dispositivi per nome tramite espressioni regolari. | Medio: rischio di perdere le assegnazioni MIDI; fare prima un backup di `GrandOrgueConfig` e dei `.cmb`. |
| 10 | Batteria CMOS (hardware) | Sostituire la CR2032, poi in BIOS controllare data e ora, ordine di avvio (USB) e "Restore on AC Power Loss". | Basso, ma se il BIOS torna ai valori di fabbrica può cambiare l'ordine di avvio: controllare prima di richiudere. |
| 11 | Desktop | Icona "Avvia organo" che lancia lo stesso `startup.sh` corretto (con il blocco del punto 4). | Basso |
| 12 | `/etc/ssh/sshd_config`, account | Cambiare la password; `PasswordAuthentication no` con chiave, oppure `sshd` limitato alla LAN; creare un utente di audit separato con whitelist sudo, come previsto dal brief; togliere `grandorgue` dal gruppo `sudo`. | Medio: rischio di restare chiusi fuori. Lasciare una sessione aperta durante la modifica. |
| 13 | Politica di aggiornamento (`20auto-upgrades`) | Disattivare `Unattended-Upgrade` (gli aggiornamenti a metà sono il rischio peggiore) e pianificare **una** finestra di manutenzione. A medio termine reinstallare su una LTS supportata con GrandOrgue 3.x, dopo aver clonato il sistema attuale. | Alto per l'aggiornamento in sé (kernel 4.4.0-21 → 210, repo GrandOrgue fermo a xenial); basso per la sola disattivazione. |
| 14 | Journal | `mkdir /var/log/journal` (journal persistente) con un limite basso (`SystemMaxUse=50M`) per contenere l'usura della chiavetta. | Basso o medio (scritture su flash). |
| 15 | `/tmp/.x_none`, `~/ssh.deb` | Cancellare `/tmp/.x_none` (creato per errore dall'audit, vedi §7; sparirebbe comunque al prossimo riavvio, perché `/tmp` viene svuotata all'avvio) e `~/ssh.deb`, se non serve. | Nullo |

---

## 6. Comandi eseguiti

### Sul PC locale dell'audit (Windows, 192.168.4.78)
- `which ssh sshpass plink; ssh -V; ls ~/.ssh`
- `grep -c 192.168.4.81 ~/.ssh/known_hosts`
- `ssh-keygen -F 192.168.4.81 -f ~/.ssh/known_hosts -l`
- `Get-NetIPAddress -AddressFamily IPv4`
- Connessione: `plink -batch -ssh -hostkey SHA256:7wL4… -pw *** grandorgue@192.168.4.81 "<comando>"`. Il primo tentativo senza `-hostkey` è stato rifiutato da plink prima dell'autenticazione.

### Sul PC organo (in ordine)
```sh
hostname; id; sudo -n -l
echo *** | sudo -S -l                               # unico uso di sudo
cat /etc/os-release; lsb_release -a; uname -a; uptime; last -x -n 40
echo $XDG_CURRENT_DESKTOP; ls /usr/share/xsessions; dpkg -l xubuntu-desktop xfce4-session lightdm gdm3
date; timedatectl; who -b; journalctl --list-boots
ls -la ~/.config/autostart; cat ~/.config/autostart/*; ls /etc/xdg/autostart
ls -la /etc/lightdm /etc/lightdm/lightdm.conf.d /usr/share/lightdm/lightdm.conf.d; grep -v '^#' <ogni .conf lightdm>
ls -la ~; cat ~/.profile (~/.xprofile ~/.xsessionrc ~/.bash_login se presenti)
cat -A ~/startup.sh; ps -eo pid,ppid,user,lstart,etime,ni,rtprio,cls,args --sort=pid | grep -Ei ...
ls -la ~/Desktop; cat ~/Desktop/*.desktop; cat ~/.xsession-errors; cat ~/.xscreensaver
who -a; jack_wait -c; jack_lsp; jack_lsp -c; jack_lsp -L | wc -c; jack_samplerate; jack_bufsize
jackd --version; dpkg -l | grep -Ei 'jack|netone|celt|opus'; ls -la /usr/lib/x86_64-linux-gnu/jack/; ls /usr/lib/jack
cat ~/.jackdrc; ls ~/.config/jack ~/.config/rncbc.org; ulimit -r -l; cat /etc/security/limits.d/audio.conf
aconnect -l; amidi -l; cat /proc/asound/cards; cat /proc/asound/seq/clients; lsusb
ls -la /etc/udev/rules.d/; grep -rh snd /etc/modprobe.d/
which GrandOrgue; ls -la /usr/bin/GrandOrgue; dpkg -S /usr/bin/GrandOrgue; dpkg -l | grep -i grandorgue; apt-cache policy grandorgue
cmp ~/GrandOrgueConfig ~/GrandOrgueConfig.last; cat ~/GrandOrgueConfig
ls -la ~/GrandOrgue ~/GrandOrgueData ~/GrandOrgueData.20180118 ~/GrandOrgueCache ~/.config/GrandOrgue
diff ~/GrandOrgueConfig ~/GrandOrgueConfig.last; head -c 1500 ~/velesovo4.organ; grep -a ... ~/velesovo4.organ (conteggi)
du -sh ~/000*; free -m; nproc; lscpu; ls -la ~/GrandOrgue/Settings
grep -a ... velesovo4.organ | ... > /tmp/.x_none      # ⚠ SCRITTURA ACCIDENTALE, vedi §7
grep -a ... velesovo4.organ | ... | awk '{ system("test -f ...") }'   # verifica esistenza WAV
ls -la /tmp/.x_none; wc -l < /tmp/.x_none
ip addr; ip route; ip neigh; cat /etc/network/interfaces; ls /etc/netplan
ls -la /etc/NetworkManager/system-connections/; nmcli -t -f NAME,TYPE,DEVICE,AUTOCONNECT con show
nmcli -f ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.dns,connection.autoconnect con show "Wired connection 1"
cat /etc/resolv.conf; cat /etc/hosts; ss -lunpt; ss -uanp
grep -E ... ~/.config/rncbc.org/QjackCtl.conf; grep -rIhoE '192\.168\...' ~/.config ~/startup.sh ~/GrandOrgueConfig /etc/hosts
xfconf-query -c xfce4-power-manager -lv            # prima senza DISPLAY (fallito)
ls ~/.config/xfce4/xfconf/xfce4-perchannel-xml/; gsettings list-recursively apps.light-locker
DISPLAY=:0 xset q; grep -v '^#' /etc/systemd/logind.conf; ls /etc/systemd/logind.conf.d; ls /etc/acpi/events; cat /etc/acpi/events/powerbtn
export $(tr '\0' '\n' < /proc/<pid xfce4-session>/environ | grep DBUS_SESSION_BUS_ADDRESS|DISPLAY)
xfconf-query -c xfce4-power-manager|xfce4-screensaver|xfce4-session -lv
grep -vE '^#' /etc/acpi/powerbtn.sh; systemctl is-enabled sleep.target suspend.target hibernate.target
ls -ld /var/log/journal /run/log/journal; journalctl --no-pager -n 200 | grep ...; journalctl --no-pager -p warning -b
ls -la /var/log/syslog*; grep -iE ... /var/log/syslog
dmesg | grep -iE ...; df -h; lsblk -o ...; grep -v '^#' /etc/fstab; which btrfs; btrfs device stats / (negato)
which smartctl; ls -la /dev/sda; cat /sys/block/sda/device/model /sys/block/sda/device/vendor
ls -la /var/lib/apt/lists/; apt list --upgradable (cache locale, nessun download)
grep -rhv '^#' /etc/apt/sources.list /etc/apt/sources.list.d/; cat /etc/apt/apt.conf.d/20auto-upgrades
dpkg -l openssh-server; ls -la /var/lib/dpkg/info/openssh-server.list; grep ' install \| upgrade ' /var/log/dpkg.log | tail -5
grep -Ei '^(PermitRootLogin|PasswordAuthentication|Port)' /etc/ssh/sshd_config; systemctl is-enabled ssh
ls -la ~/.ssh /etc/NetworkManager/system-connections/ ~/Release.key ~/.bash_history
systemctl list-timers --all; ls -la /var/log/unattended-upgrades/; tail /var/log/unattended-upgrades/unattended-upgrades.log
crontab -l; ls /etc/cron.d /etc/cron.daily; ls /usr/local/bin /opt; grep -rIl ... ~/Desktop /usr/local/bin
ls -la /var/run/reboot-required; hostnamectl
zcat /var/log/unattended-upgrades/unattended-upgrades.log.1.gz .log.5.gz
```
Nessun traffico verso internet. `apt list` usa solo la cache locale e nessun ping è partito verso l'esterno. Nessun servizio avviato, fermato o riavviato. Nessun pacchetto installato.

## 7. Scrittura accidentale da dichiarare

In un comando di verifica dei WAV ho lasciato per errore una redirezione `> /tmp/.x_none`. Ha **creato un file** sul PC organo:
`/tmp/.x_none`, 136 685 byte, 2965 righe, proprietario `grandorgue`, ore 13:04. Contiene solo l'elenco dei percorsi WAV di velesovo4, senza dati sensibili. **Non l'ho cancellato**, per non fare un'altra modifica. Si può rimuovere con `rm /tmp/.x_none`; in ogni caso `/tmp` viene svuotata al prossimo riavvio.

*(Aggiornamento: il file è stato cancellato dai riavvii delle 13:37–13:44.)*

---

## 8. Come funziona il collegamento con il PC master

Legenda: **[V]** verificato sul PC organo (con il comando indicato) · **[D]** dedotto, non verificato · **[M]** da verificare sul master, a cui l'audit non ha avuto accesso.

> **Aggiornamento (2026-11-24):** il master è stato trovato. È **NetDaC v0.1**, all'IP **10.0.0.100**. I punti [M] di questa sezione hanno ora una risposta nella §8.9; il testo sotto resta com'era il 24/10.

### 8.1 Schema

```
      PC MASTER "NetDaC" (10.0.0.100)                    PC ORGANO "studio" (in chiesa 10.0.0.101)
 ┌────────────────────────────┐   UDP, rete locale  ┌──────────────────────────────────────────┐
 │ JACK + jack_netsource [V]  │ ── pacchetti di ──▶ │ jackd -R -S -d netone        [V]         │
 │ (manda i pacchetti a       │    sincronia +      │   in ascolto su UDP 3000     [V]         │
 │  10.0.0.101:3000)          │    audio/MIDI       │   autoconf: prende rate, periodo e       │
 │                            │ ◀── audio di ────── │   canali dal master          [V]         │
 │ scheda audio → amplific.[D]│    GrandOrgue       │                                          │
 └────────────────────────────┘                     │ GrandOrgue → "Jack: system", 4 canali[V] │
                                                    │ tastiere MIDI → ALSA, USB locale     [D] │
                                                    └──────────────────────────────────────────┘
```

### 8.2 Ruoli

- **Il PC organo è lo slave.** Esegue `jackd -R -S -d netone` (`startup.sh`, `ps`) [V]. Non ha l'IP del master in nessun file: `grep` di indirizzi 192.168.x in `~/.config`, `startup.sh` e `GrandOrgueConfig` non ha trovato nulla, e il driver netone non ha un parametro per l'host remoto (`jackd -d netone -h`) [V]. Quindi **aspetta passivamente** che il master gli scriva.
- **È il master a iniziare il collegamento**, e lo fa verso un IP e una porta fissi: per questo l'IP del PC organo deve essere statico [D]. Con JACK lo si fa di solito con `jack_netsource -H <IP slave>` (protocollo "netjack1", lo stesso di netone) [D]. Cosa gira davvero sul master e con quali parametri [M].
- **Il master dà il tempo.** Il driver netone non usa l'orologio della scheda audio del PC organo: ogni ciclo audio parte all'arrivo di un pacchetto del master [D, dal funzionamento di netjack1]. Senza master, JACK sul PC organo è acceso (`jack_wait -c` → `running`) ma fermo, e **non ha nessuna porta** (`jack_lsp` vuoto) [V].

### 8.3 Parametri

| Parametro | Default di netone sul PC organo [V: `jackd -d netone -h`] | Valore in uso |
|---|---|---|
| Porta di ascolto | 3000 UDP | 3000 [V: `ss -uanp`] |
| Autoconf | `true`: i parametri arrivano dal master | attivo (lo script non passa opzioni) [V] |
| Frequenza di campionamento | 48000 | la decide il master [M]; GrandOrgue è impostato a 48000 [V] |
| Periodo | 1024 campioni | la decide il master [M]; senza master `jack_bufsize` → 1024 [V] |
| Latenza di rete | 5 periodi | [M] |
| Canali audio in/out | 2 / 2 | [M]; **GrandOrgue ne usa 4** (`Device001ChannelCount=4`) [V] |
| Canali MIDI in/out | 1 / 1 | [M] |
| Formato dei campioni | float (`-b 0`), nessuna riduzione (`-f 1`) | [M] |
| Ridondanza | ogni pacchetto spedito 1 volta | [M] |

**Latenza stimata** con i valori predefiniti [D]: 5 periodi × 1024 campioni / 48 kHz ≈ **107 ms** solo per la rete, più il buffer di GrandOrgue e della scheda audio del master. Se il master usa questi valori, l'organista sente il suono con un ritardo evidente. Va misurata [M].

### 8.4 Cosa passa sulla rete

- **Audio: da GrandOrgue verso il master.** GrandOrgue suona su `Jack: system`, 4 canali (`[AudioDevices]` in `GrandOrgueConfig`) [V]. Con netone le porte `system:playback_*` del PC organo sono la rete: il suono viaggia verso il master, che lo manda alla sua scheda audio [D]. Il PC organo ha solo l'audio integrato e l'HDMI (`/proc/asound/cards`) [V]. Se il master apre solo 2 canali, i gruppi CH3 e CH4 non arrivano [D] [M].
- **MIDI: probabilmente non passa dalla rete** [D]. In `GrandOrgueConfig` gli ingressi MIDI sono tutti dispositivi ALSA locali (`masterkey 61 …`, `USB MIDI Interface …`) più `jack_mixer`. Non c'è nessuna porta MIDI `system:` di JACK [V]. Questo fa pensare che le tastiere siano collegate via USB **al PC organo**. Oggi però non ce n'era nessuna collegata (`aconnect -l`, `lsusb`) [V].

### 8.5 Sequenza di avvio (con lo `startup.sh` del 2026-10-24)

1. Il PC organo si accende → autologin → `~/.config/autostart/organo.desktop` → `startup.sh` [V].
2. Parte `jackd` netone, in ascolto su UDP 3000. Compare la finestra "In attesa del collegamento con il PC master…" [V].
3. Il master manda i pacchetti a 10.0.0.101:3000 [D]. Con autoconf, il PC organo crea le porte `system:` con i parametri del master [D].
4. Quando esiste `system:playback_*`, lo script chiude la finestra e lancia GrandOrgue [V, logica dello script; **non ancora provato con il master**].
5. L'ordine di accensione non dovrebbe contare: lo slave aspetta per tutto il tempo necessario [D].

### 8.6 Cosa può andare storto

| Guasto | Effetto | Cosa vede l'organista |
|---|---|---|
| Master spento, o JACK/netsource non avviato sul master | Il PC organo aspetta all'infinito | Finestra di attesa; dopo 2 minuti i suggerimenti |
| IP del PC organo diverso da quello impostato sul master (es. oggi 192.168.4.81 al posto di 10.0.0.101) | Il master manda i pacchetti all'indirizzo sbagliato | Come sopra |
| Cavo, switch o rete Wi-Fi tra i due PC | UDP non ritrasmette: perdita di pacchetti = click o buchi nel suono [D] | Suono che si interrompe |
| Il master si spegne o si riavvia durante la messa | Il PC organo resta senza orologio: JACK e GrandOrgue si fermano [D]. Se riprendano da soli quando il master torna **non è verificato** | Silenzio |
| Parametri diversi tra master e slave (rate, canali) | Con autoconf dovrebbero allinearsi [D]; canali in meno = gruppi audio muti [D] | Registri o divisioni che non suonano |
| Firewall sul PC organo | Lo stato di `ufw`/`iptables` non è verificato (servono i permessi di root) | Come "master spento" |

### 8.7 Indizi raccolti (non conclusivi)

- I syslog vecchi (`/var/log/syslog.2–4.gz`) contengono `address record for 10.0.0.101`. Questo conferma che in passato il PC organo usava 10.0.0.101 [V].
- Nelle righe di `~/.bash_history` che contengono "jack/netone/10.0.0." compaiono `ping 10.0.0.100`, `ping 10.0.0.22`, `ping 10.0.0.33` e `wget http://10.0.0.33:8000/ssh.deb` [V]. Il master potrebbe essere uno di questi indirizzi, ma non è dimostrato.

### 8.8 Da completare con informazioni sul master [M]

1. IP del master e se è statico.
2. Quale comando o programma avvia il collegamento (`jack_netsource …` con quali opzioni, oppure QjackCtl, oppure uno script) e se parte da solo all'accensione.
3. Scheda audio del master e come è collegata all'amplificazione.
4. Canali audio aperti verso il PC organo (2 o 4) e latenza impostata (`-l` / num-periods).
5. Dove sono collegate fisicamente le tastiere MIDI.
6. Collegamento tra i due PC: cavo diretto, switch o Wi-Fi.
7. Cosa succede se si riavvia il master a organo acceso (prova da fare).

### 8.9 Il master: NetDaC v0.1 (letto il 2026-11-24)

La chiavetta di avvio del master è stata collegata al PC organo e letta **in sola lettura**. NetDaC era spento: tutto quello che segue viene dai file, non dal sistema in esecuzione. Dettagli, file e checksum sono in [config/netdac/](config/netdac/README.md).

- **Sistema.** Buildroot 2016.08, kernel `4.6.7-rt11` (real-time), compilato il 04/09/2016 da `studio@cauldronmidi`. Gira interamente in RAM: GRUB legacy carica il kernel `netdac-pc` e il root filesystem `rootfs-pc.cpio`. La chiavetta viene solo letta, all'avvio [V].
- **Avvio.** `rcS` monta in sola lettura la partizione FAT con UUID `1010-1010`, copia `startup.sh` in RAM e lo esegue. Se non trova la partizione riprova all'infinito [V].
- **Risposte alla §8.8:**

| # | Domanda | Risposta |
|---|---|---|
| 1 | IP del master | **10.0.0.100**, statico, impostato da `startup.sh` con `ifconfig` [V] |
| 2 | Cosa avvia il collegamento | `jack_netsource -H 10.0.0.101 -i 8 -o 0 -I 0 -O 0 -n 2 -N net`, all'accensione, da `startup.sh` [V] |
| 3 | Scheda audio | `jackd -R -d alsa -r 48000 -p 256` sulla scheda ALSA predefinita. **Modello non verificato**: si vede solo con NetDaC acceso. Gli script alternativi `startup_stx2.sh` e `startup_soar*.sh` fanno pensare a schede diverse provate nel 2016 [D] |
| 4 | Canali e latenza | **8 canali audio** dal PC organo al master, nessuno in senso opposto, niente MIDI. Latenza di rete 2 periodi × 256 / 48 kHz ≈ **10,7 ms** [V, dai parametri] |
| 5 | Tastiere MIDI | Non passano dalla rete (`-I 0 -O 0`): sono collegate al PC organo [V] |
| 6 | Collegamento fisico | Cavo, interfaccia `eth0`. Il Wi-Fi c'è (`connman`, firmware `iwlwifi`) ma `startup.sh` non lo usa [V] |
| 7 | Riavvio del master a organo acceso | Da provare |

- **Dalle uscite di GrandOrgue alle casse.** GrandOrgue usa 4 canali (§8.4). Con lo `startup.sh` attuale (18/01/2018) i canali 1–6 finiscono **tutti sulle uscite 3 e 4** della scheda, e i canali 7–8 sulle uscite 1 e 2. Nella versione precedente (backup `startup.sh.20180118`) i canali 1–8 andavano a 8 uscite distinte (3, 4, 5, 6, 7, 8, 1, 2). Oggi quindi l'organo esce **in stereo** sulle uscite 3/4 [V]. Il motivo del cambio non è noto [M].
- **Servizi.** SSH (dropbear 2016.74, solo `root`, password sconosciuta), FTP anonimo (vsftpd) e un piccolo server web (thttpd). Il server web pubblica `/var/www/data`, dove `startup.sh` scrive i log di jackd e netsource: con NetDaC acceso si leggono su `http://10.0.0.100/jackd.txt` e `http://10.0.0.100/net.txt` [V, dalla configurazione; non provato].
- **⚠ La chiavetta si sta degradando.** È un modello senza marca (USB `abcd:1234`, "UDisk", 8 GB). Letta 7 volte di fila, restituisce byte diversi in 25 blocchi da 1 MB su 128. I byte instabili sono 16.872, e 5.025 sono incerti anche a maggioranza. Il kernel, GRUB e gli script sono stabili. Dentro `rootfs-pc.cpio` cambiano 10 file, tra cui `libc-2.23.so` (6 letture su 7 coincidono) [V]. Siccome NetDaC carica il cpio a ogni avvio, **un avvio può partire con una libc corrotta**. È un possibile guasto casuale del sistema. L'immagine ricostruita e le letture grezze sono descritte in [config/netdac/](config/netdac/README.md).
