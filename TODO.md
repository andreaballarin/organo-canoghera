> Documento storico, fermo al 2026-11-24: può essere superato. Per lo stato attuale vedi [README](README.md) e [docs/](docs/).

# Da fare — organo GrandOrgue Ca' Noghera

Aggiornato al 2026-10-24. Dettagli in `audit_organo_2026-10-24.md` (sistema) e `audit_registri_2026-10-24.md` (registri e suoni).

## Subito

- [ ] Chiudere la prova del 24/10 sul PC organo (slave NetJack2, istanza GrandOrgue "prova" a 1024, sorveglianza in `/tmp`) e riavviare: il PC torna al funzionamento normale con netone.
- [x] **Prima di riportare il PC in chiesa:** rimettere l'IP statico 10.0.0.101 su "Wired connection 1" (verificato il 24/11: `manual`, 10.0.0.101/24).

## NetDaC (master, 10.0.0.100) — vedi `config/netdac/README.md`

- [ ] **Urgente.** La chiavetta di NetDaC si sta degradando (letture instabili, anche in `libc`). Scrivere `netdac-ricostruita-2026-11-24.img` su una chiavetta nuova di marca, provarla su NetDaC e tenere la vecchia come riserva.
- [ ] Accesso SSH a NetDaC con chiave e `startup.sh` più robusto con riquadro di stato sull'HDMI: **pronti** in `config/netdac/proposta/` e nell'immagine `netdac-nuova-2026-11-24.img`, provati solo in simulazione. Da installare sulla chiavetta nuova e provare su NetDaC.
- [ ] Dashboard: leggere `http://10.0.0.100/stato.txt` (o `ssh netdac cat /var/www/data/stato.txt`).
- [ ] **Batteria CMOS del PC organo scarica** (RTC a 27/10/2014): cambiare la CR2032 e ricontrollare il BIOS. Intanto `/etc/cron.d/ora-da-netdac` corregge l'ora da NetDaC se sbaglia di più di un giorno (installato il 24/11).
- [ ] Con NetDaC acceso: modello della scheda audio (`aplay -l`), log su `http://10.0.0.100/jackd.txt`.
- [ ] Chiedere perché nel 2018 i canali 1–6 sono stati portati tutti sulle uscite 3/4 (oggi l'organo esce in stereo).

## Nuovi progetti

- [x] **Documentazione per l'organista** (24/10): `docs/organista/guida_rapida` (2 pagine) e `manuale_organista` (8 pagine), in Markdown e PDF (`python strumenti/md2pdf.py ingresso.md uscita.pdf`).
  - [ ] Da completare sulla copia stampata: tecnico e telefono, dove si accende il computer dell'impianto audio, come si regola il volume, quali pistoni richiamano le combinazioni.
  - [ ] Da verificare in chiesa: sequenza di avvio con il master vero, presa frontale delle cuffie.
  - [ ] Da aggiornare quando sarà pronta la dashboard (oggi dopo "ORGANO PRONTO" si vede la finestra di GrandOrgue).
- [ ] **Manuale tecnico**: architettura (master ↔ PC organo), `startup.sh`, splash, file di configurazione, backup e ripristino, log.
- [ ] **Dashboard per l'organista sullo schermo del PC organo**: vedi `piano_dashboard.md`.

## Prova in chiesa con il master vero

- [ ] Avvio completo con netone: il log deve dire "master collegato" e "avvio GrandOrgue".
- [ ] Riavvio del master a organo acceso. **A casa il 24/11:** al primo riavvio di NetDaC (dopo una caduta del cavo e un altro riavvio) JACK ha **escluso GrandOrgue** ("ProcessWriteSlaves error"): processo vivo, nessuna porta, organo muto. Al secondo, dopo un riavvio pulito della catena, tutto è tornato da solo in 36 s. Ora `startup.sh` chiude con `kill -9` un GrandOrgue senza porte da 10 s (con il master presente) e lo fa ripartire: **ripiego non ancora visto entrare in funzione**. In chiesa: ripetere il riavvio del master più volte.
- [ ] Cuffie: latenza con blocchi da 256 campioni, muto automatico dell'impianto.
- [x] Raccogliere le informazioni sul master (audit §8.8): risposte in audit §8.9, dalla chiavetta (24/11). Manca il modello della scheda audio.
- [x] **Scatti continui dopo un riavvio del PC organo con NetDaC acceso** (trovato il 24/11): il `jack_netsource` di NetDaC resta agganciato al jackd precedente → circa 6 `netxruns` al secondo finché non riparte (1368 in 3,5 min; dopo il riavvio di netsource: 0). Ora `startup.sh`, quando avvia jackd, chiede via SSH a NetDaC di farlo ripartire (`ssh netdac killall jack_netsource`; la sorveglianza di NetDaC lo rilancia entro 5 s). Provato: 0 scatti al minuto dopo il riavvio della catena. Può spiegare gli scatti delle prove di ottobre.
- [x] `startup.sh` (24/11): la sorveglianza non tiene più il lock (`9>&-`; un `jack_lsp` appeso impediva il riavvio dall'icona), `timeout 5` su `jack_lsp`, `jackd.log` ruotato solo se jackd riparte davvero.
- [ ] Schermata, livelli e test (fasi 3–4, 24/11): in chiesa misurare scatti con accordi pieni con e senza `organo-meter`; verificare che "Test" diventi "superato" dopo le prime note alla console.
- [ ] Schermata, registri (attivati il 24/11): alla console provare ogni placchetta, i pistoni GC e memorie 1–4, le due casse espressive per tutta la corsa, e confrontare con la finestra di GrandOrgue. Far confermare all'organista i nomi in `organo/nomi_registri.tsv`. Per tornare indietro: ripristinare `GrandOrgueConfig` e il `.cmb` da `~/backup-20261124/` a organo chiuso.
- [ ] Alla console: placchette e pistoni presenti, uso dei tasti acuti, ascolto delle divisioni (audit registri §8).

## Sistema

- [x] **Fatto il 24/11** (`Prompt=never`, `update-notifier.desktop` con `Hidden=true`). Disattivare il notificatore degli aggiornamenti (`update-notifier`, `check-new-release-gtk`): apre "Software Updater" e ora anche **"Ubuntu 18.04.6 LTS Upgrade Available"** (visto il 24/10). Un clic dell'organista avvierebbe l'aggiornamento di versione. Rimedio: `Prompt=never` in `/etc/update-manager/release-upgrades` e override in `~/.config/autostart` con `Hidden=true`.
- [x] **Fatto il 24/11.** **Disattivare apport** (`/etc/default/apport`: `enabled=0`). Quando GrandOrgue va in crash, apport impiega **circa 2 minuti** a scrivere il rapporto in `/var/crash` (32 MB) prima che lo script possa riavviare l'organo (misurato il 24/10 con un crash simulato).
- [ ] Indagare il crash all'avvio di GrandOrgue (segfault del 24/10 alle 14:32, 1 avvio su 2 dopo l'aggiornamento).
- [ ] Pulsante "Suona con l'audio del PC" (modalità di riserva) in `startup.sh`. Serve un cavo dal PC al mixer, su un'uscita diversa dalla presa verde (che è delle cuffie).
- [ ] Aggiornare l'audit di sistema: GrandOrgue vuole esattamente 256 campioni (latenza di rete circa 27 ms, non 107), il Wi-Fi tra master e PC organo è un rischio, le porte JACK vengono ricreate al riavvio del master, netone non è stato rimosso da JACK2.
- [ ] Immagine completa della chiavetta USB (Clonezilla), poi migrazione su SSD.
- [ ] Batteria CMOS e controllo delle impostazioni del BIOS.
- [ ] Sicurezza: password, SSH solo con chiave, utente di audit separato senza sudo completo.
- [ ] Nomi MIDI legati al numero ALSA (`USB MIDI Interface 20:0`).
- [ ] Provare GrandOrgue 3.17 su Windows con i campioni dello zip, in vista della reinstallazione su Xubuntu 24.04 + SSD.

## Registri e suoni

- [ ] Conflitto MIDI canale 4 nota 65 (Sesquialtera2x / Sesquinta223).
- [ ] Decidere sui tasti acuti muti (manuali 56/61, pedaliera 30/32).
- [ ] Nomi leggibili dei registri nel file `.organ`.
- [ ] Licenze delle raccolte Sonus Paradisi; identificare 000878 / 001302 / 001303.
- [ ] Decidere se tenere pb-original2 e le raccolte Prague Baroque (4,1 GB).
