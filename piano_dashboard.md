> Documento storico, fermo al 2026-11-24: può essere superato. Per lo stato attuale vedi [README](README.md) e [docs/](docs/).

# Piano — Console di controllo per l'organista

Stato: **piano approvato** (2026-10-24, vedi §10). **Fase 1a fatta** (24/10). **Fase 1 in gran parte fatta** (24/11, vedi §8): pannello di stato in `organo/splash.py`, provato a casa con NetDaC vero.

## 1. Obiettivo

Sullo schermo del PC organo, che in chiesa sarà visibile all'organista, una **console di controllo** che si apre da sola all'avvio. Mentre suona, l'organista deve capire con un colpo d'occhio:

1. **se tutto funziona** (master collegato, organo caricato, audio regolare);
2. **cosa sta suonando** (organo, registri, unioni, tremoli, combinazione);
3. **se c'è qualcosa che richiede attenzione**, senza finestre che interrompono.

Regole di progetto:

- **Mai disturbare l'audio.** La dashboard non deve mai causare click o interruzioni. Oggi il margine di CPU è stretto (§2), quindi ogni funzione ha un costo misurato e quelle pesanti si spengono da sole.
- **Solo lettura.** La dashboard osserva e non comanda GrandOrgue. Se si chiude o va in crash, l'organo continua a suonare.
- **Informazioni musicali sempre visibili, problemi subito riconoscibili, dettagli tecnici solo su richiesta.**
- **Niente finestre a comparsa durante l'esecuzione:** una barra di stato fissa che diventa gialla o rossa solo quando serve. (Gli avvisi zenity di oggi, cuffie e attesa del master, passano nella dashboard.)
- **Leggibile a distanza:** testo grande, colori di stato chiari, poche cifre.

## 2. Vincoli misurati

| Vincolo | Valore | Fonte |
|---|---|---|
| CPU | AMD Athlon 5350, 4 core a basso consumo | `lscpu` |
| Margine audio | A 256 campioni (5,3 ms per blocco), con master su Wi-Fi: >50% dei blocchi persi. A 1024: circa 1% | log dello slave, prove del 24/10 |
| RAM | 7,4 GB, GrandOrgue ne usa 2,8; nessuno swap | `free -m`, `ps` |
| Disco | chiavetta USB 2.0: **niente scritture continue** (log e stato in RAM, `/run/user/1000`) | `lsblk` |
| Schermo | 1 monitor 1920×1080 su HDMI-0; **HDMI-1 e VGA-0 libere** | `xrandr` |
| Finestra GrandOrgue | circa 1484×676; resta **dietro** la dashboard (l'organista non la usa, §6.1). 14 registri si comandano solo da lì e non saranno raggiungibili in messa | screenshot, audit registri §6.2 |
| Software disponibile | Python 3.5 con GTK 3.18 + cairo, psutil, `aseqdump`, `jack_cpu_load`, `sensors` (k10temp), gcc/make | controllo del 24/10 |
| Software mancante | numpy, header di sviluppo JACK (`libjack-jackd2-dev`), da installare solo per la fase 3 (livelli e spettro) | idem |
| Browser | Firefox 88: sconsigliato (pesante sulla GPU integrata, rischio per l'audio) | idem |

## 3. Cosa si può sapere davvero

GrandOrgue 0.3.1 **non ha un'interfaccia per altri programmi** (nessuna API, OSC o socket). Ogni informazione va presa da un'altra parte.

| Informazione | Fonte | Fase | Note |
|---|---|---|---|
| Modalità: **attesa master / rete / riserva / cuffie** | file di stato scritto da `startup.sh` | 1 | da aggiungere allo script |
| Master collegato, da quanto | porte `system:playback_*` (`jack_lsp`), file di stato | 1 | |
| Ping e latenza verso il master | `ping` | 1 | serve l'IP del master |
| Organo caricato | riga di comando di GrandOrgue (`/proc/<pid>/cmdline`) | 1 | |
| **Caricamento in corso, %** | posizione di lettura del file di cache (`/proc/<pid>/fdinfo`) ÷ dimensione | 1 | velesovo4 impiega circa 60 s da chiavetta |
| GrandOrgue in crash o riavviato | log di `startup.sh` | 1 | |
| JACK: frequenza, buffer, latenza | `jack_samplerate`, `jack_bufsize` | 1 | |
| **xrun (blocchi persi)** | conteggio nel log di jackd | 1 | è il miglior segnale di "il suono si sta rovinando" |
| Carico DSP di JACK | `jack_cpu_load` | 1 | |
| CPU, RAM, temperatura | psutil, `sensors` | 1 | |
| Cuffie inserite, impianto in muto | `amixer` (presa verde) | 1 | già usato dalla sorveglianza |
| Dispositivi MIDI collegati | `aconnect -l` / `/proc/asound/seq/clients` | 1 | |
| **Attività MIDI** per manuale e pedaliera (ultimo evento, note premute) | `aseqdump` in ascolto sulle porte della console (canali 1/2/5/7) | 2 | sola lettura, non interferisce |
| **Note bloccate** | nota premuta da più di N secondi senza rilascio | 2 | |
| **Registri, unioni, tremoli accesi** | **eventi MIDI che GrandOrgue invia** a ogni cambio (`MIDISendEvents`) verso una porta virtuale, letti con `aseqdump` | 2 | stato esatto anche per mouse e combinazioni; va configurato e provato (§5) |
| Combinazione richiamata | pistoni sul canale 11 (`aseqdump`) + memorie dal `.cmb` | 2 | |
| "Comando senza effetto" | placchetta premuta (MIDI dalla console) senza conferma da GrandOrgue | 2 | |
| **Livelli audio (picco, RMS, clip) per canale** | piccolo client JACK in C | 3 | va compilato (header JACK) |
| Spettro | stesso client, FFT a bassa frequenza | 3 | riduzione automatica se compaiono xrun (§7) |
| Numero di voci attive | — | — | **non disponibile** in GrandOrgue 0.3.1 |
| Errori di caricamento dei campioni | output di GrandOrgue (in `startup.log`) | 1 | solo quello che GrandOrgue scrive |
| Correlazione di fase, spettrogramma | — | — | escluso: costo/beneficio sfavorevole su questa CPU |

## 4. Architettura

```
 startup.sh ──► /run/user/1000/organo/stato  (modalità, eventi; in RAM)
                         │
 /proc, jack_*, amixer, │      aseqdump (console + porta "GrandOrgue out")
 sensors, log jackd ────┤           │
                         ▼           ▼
                 ┌──────────────────────────┐        ┌──────────────────────┐
                 │ raccoglitore (Python 3)  │◄───────│ organo-meter (C,     │  fase 3
                 │ nice 15, mai realtime    │ socket │ client JACK: picco/  │
                 └────────────┬─────────────┘        │ RMS, FFT lenta)      │
                              ▼                      └──────────────────────┘
                 ┌──────────────────────────┐
                 │ interfaccia GTK3 + cairo │  aggiornamento: stato 2–4 volte al
                 │ (stesso processo)        │  secondo, livelli 15 volte al secondo
                 └──────────────────────────┘
```

- **Processo separato** da GrandOrgue e da `startup.sh`, con il proprio file di autostart: se la dashboard si blocca, l'organo non ne risente. `startup.sh` la riavvia se si chiude.
- **Il file di stato sta in RAM** (`/run/user/1000`), così non si scrive continuamente sulla chiavetta.
- **A schermo intero sopra GrandOrgue**, ma **senza prendere il fuoco della tastiera**.
- **L'ascolto MIDI dello stato dei registri è un processo a sé**, avviato da `startup.sh` **prima** di GrandOrgue. Scrive lo stato in RAM e l'interfaccia lo legge. Così un riavvio dell'interfaccia non fa perdere lo stato iniziale dei registri, che GrandOrgue invia solo al caricamento dell'organo (§5).
- **Portabile.** Python 3 + GTK 3 e il MIDI letto con `aseqdump` funzionano uguale sul futuro Xubuntu 24.04 con GrandOrgue 3.x.

## 5. Stato dei registri: come leggerlo

È la funzione più utile e la più delicata.

1. In GrandOrgue si attiva un'uscita MIDI verso una porta virtuale (per esempio `Midi Through`, oggi disattivata nella sezione `[MIDIOut]` di `GrandOrgueConfig`).
2. Per ogni registro, unione e tremolo si aggiunge un **evento di invio** (`MIDISendEvents` nel `.cmb`): per esempio nota N sul canale 16 quando si accende, rilascio quando si spegne. I 58 registri e il resto si generano con uno script dal `.cmb`, non a mano.
3. La dashboard ascolta quella porta e sa sempre cosa è acceso, comunque sia stato acceso: placchetta, mouse o combinazione.

**Verificato il 2026-10-24 (fase 0)** con un'istanza separata (`--instance=fase0`, impostazioni in `~/GrandOrgueData-fase0`, JACK `dummy`) e il `.cmb` generato da `strumenti/aggiungi-invio-midi.awk`:

- Il `.cmb` modificato è accettato: nessun errore, 71 elementi con invio.
- **All'avvio GrandOrgue invia lo stato completo:** 69 "note off" (registri, unioni, tremoli) e la posizione delle 2 casse espressive (CC1 = 125, CC2 = 126).
- **Placchetta** Principal8 (canale 4, nota 77) inserita e tolta: GrandOrgue conferma sul canale 16, nota 18 (registro 18) on/off.
- **Pistone** canale 11, nota 53 (`SetterL0`): GrandOrgue conferma l'accensione dei registri 9, 20, 25 e 49, cioè esattamente la memoria 1.
- Nei messaggi i canali sono numerati da 0 (`aseqdump` mostra il canale 16 come "15").

Il ripiego (ricostruire lo stato dai comandi della console) **non serve**.

Da fare per l'uso reale: aggiungere gli invii al `.cmb` vero di velesovo4 (dopo un backup) e attivare `Midi Through` in `[MIDIOut]` di `GrandOrgueConfig`. `Midi Through` è anche un ingresso di GrandOrgue, ma i messaggi sul canale 16 non comandano nulla, quindi non si creano cicli.

**Regola: un registro mostrato acceso quando è spento è peggio di non mostrarlo.** Quindi:

- **Lo stato si considera noto solo dopo** aver ricevuto la raffica iniziale completa (71 elementi) dal caricamento corrente di GrandOrgue. Prima di allora, e dopo ogni crash o riavvio di GrandOrgue o dell'ascoltatore, la zona registri mostra **"stato dei registri non noto"** in grigio, non registri spenti.
- **Verifiche sul sistema reale** (fase 2, prima di mostrare i registri all'organista):
  1. la porta virtuale (`Midi Through 14:0`) esiste sempre con lo stesso nome dopo ogni riavvio;
  2. numerazione dei canali coerente (16 nel `.cmb` = 15 in `aseqdump`);
  3. raffica iniziale completa dopo un **crash** e riavvio automatico di GrandOrgue, non solo al primo avvio;
  4. **tutti** i pistoni (GC e memorie 1–4): ogni registro acceso e spento come previsto, compresi unioni e tremoli;
  5. casse espressive: il valore segue il pedale per tutta la corsa;
  6. confronto a campione tra dashboard e finestra di GrandOrgue (screenshot) dopo una sequenza di cambi.

## 6. Schermata

### 6.1 Dove metterla (deciso)

**Un solo monitor, dashboard a schermo intero.** L'organista non usa mai la finestra di GrandOrgue: GrandOrgue resta in esecuzione dietro la dashboard. In fase 1 si valuta se ridurlo a icona.

Conseguenze da gestire:
- **Registri senza comando MIDI:** i 14 registri, le 2 unioni e i 2 tremoli che si comandano solo dallo schermo (audit registri §6.2) **non sono raggiungibili durante la messa**, se non dentro le combinazioni. **Accettato:** l'organista non li usa. La dashboard li mostra solo quando sono accesi (per esempio da una combinazione).
- **Finestre di GrandOrgue nascoste:** gli errori di GrandOrgue (per esempio "wants a different samples per buffer", visto il 24/10) e le impostazioni audio comparirebbero dietro la dashboard. La dashboard deve **rilevare le finestre di GrandOrgue diverse da quella principale** (`xwininfo`/`wmctrl`) e mostrarle come allarme critico, con il testo se si riesce a leggerlo.
- **Altre finestre di sistema** (aggiornamenti, zenity di `startup.sh`): il notificatore degli aggiornamenti va disattivato; gli avvisi di `startup.sh` passano nella dashboard.
- **Niente mouse:** la dashboard è **solo da leggere**, senza elementi cliccabili.

**Caratteri grandi:** l'organista è vicino allo schermo, ma si usano comunque caratteri grandi. Stato generale circa 60–72 px, registri circa 32–36 px, dettagli almeno 22 px. Da tarare sul monitor da 27".

### 6.2 Schizzo (1920×1080, a schermo intero)

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│  ●  ORGANO PRONTO                           Santa Caterina · Ca' Noghera          │  ← stato
│                                             Organo Velesovo · 15:47               │
├──────────────────────────────────────────────────────────────────────────────────┤
│  PEDALE   Subbas 16'   Octavbas 8'                                               │
│  I        Principal 8'   Rohrflöte 8'   Octav 2'   Spitzflöte 4'                 │  ← registri
│  II       Gedackt 8'   Klein Gedackt 4'   Waldflöte 2'          ▣ espr. 98%       │
│  III      Voix céleste 8'   Aeoline 8'   Traversflöte 4'        ▣ espr. 99%       │
│  UNIONI   I/P   II/I   III/I        TREMOLI  —           COMBINAZIONE  3          │
├─────────────────────────────────────────┬────────────────────────────────────────┤
│  SPETTRO                                │  LIVELLI        L ▮▮▮▮▮▮▮▮▯▯  −6 dB     │
│  ▁▂▃▅▆▇▇▆▅▅▄▃▃▂▂▁▁▁▁ (bande a 1/3 ott.) │                 R ▮▮▮▮▮▮▮▯▯▯  −8 dB     │
│  20 Hz        200 Hz       2 kHz   20k  │  CLIP 0   CUFFIE —                     │
│                                         │  TASTIERE  ● III  ● II  ● I  ○ P       │
│                                         │  COMPUTER  carico 24% · 42 °C · mem 41%│
├─────────────────────────────────────────┴────────────────────────────────────────┤
│  ✓ 15:02 impianto audio collegato   ✓ 15:03 organo caricato   ⚠ 15:40 piccoli scatti │  ← eventi
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **In alto:** stato generale, con un solo colore e una sola frase in chiaro (verde "ORGANO PRONTO", giallo o rosso con il problema, vedi §6.4). A destra **"Santa Caterina · Ca' Noghera"**, il nome dell'organo (nome leggibile, per esempio "Organo Velesovo", non il nome del file) e l'ora.
- **Centro (la parte più grande):** registri accesi per divisione, con nomi leggibili; posizione delle casse espressive, unioni, tremoli, combinazione corrente. È la parte musicale.
- **Spettro e livelli: sempre visibili** (deciso). Lo spettro ha circa 30 bande a terzi d'ottava.
- **Colonna a destra:** livelli L/R, clip, cuffie, spie delle tastiere (III, II, I, P) e la riga **COMPUTER** con carico, temperatura e memoria in forma semplice ("carico 24% · 42 °C · memoria 41%"). Se un valore supera la soglia diventa giallo e compare il messaggio della §6.4.
- **Prototipi** (dati finti): `dashboard/prototipi/prova_caratteri.py normale|problema`, con gli screenshot `prova_normale.png` e `prova_problema.png`. Approvati il 24/10 per caratteri, colori, spettro e intestazione.
- **Riga in basso:** gli ultimi eventi con orario e livello.
- **Durante il caricamento** la zona dei registri mostra la barra di avanzamento; **in attesa del master** mostra il messaggio e cosa controllare.

### 6.3 Livelli di allarme

| Condizione | Livello | Soglia (da tarare) | Fonte |
|---|---|---|---|
| In attesa del master | attenzione → critico dopo 2 min | file di stato | |
| Master perso durante l'esecuzione | critico | porte `system:` sparite | |
| Organo in caricamento | informazione (con %) | `/proc` | |
| GrandOrgue in crash o riavviato | critico → informazione dopo il riavvio | log | |
| Finestra di GrandOrgue aperta dietro la dashboard (errore, impostazioni) | critico | elenco finestre X | |
| xrun | attenzione se >2 al minuto, critico se >10 | log jackd | |
| Clip in uscita | attenzione | organo-meter | |
| Cuffie inserite (impianto muto) | **attenzione fissa** | amixer | |
| Tastiera mai usata finora | **nessun allarme**: spia grigia "non ancora verificata" | aseqdump | non usarla non vuol dire che sia guasta |
| Dispositivo MIDI della console sparito (era presente, ora non c'è più) | attenzione | `/proc/asound/seq/clients` | solo questo vale come guasto |
| Nota bloccata | attenzione | aseqdump | |
| Temperatura CPU alta | attenzione | sensors | |
| Memoria libera < 500 MB | attenzione | psutil | |

### 6.4 Messaggi all'organista (in chiaro)

Regola: **cosa è successo + cosa fare**, in parole semplici, senza termini tecnici. I termini "master", "xrun", "JACK", "MIDI" non compaiono mai nei messaggi; restano solo nella riga eventi tecnica e nel log.

- **Attenzione e problema:** la barra in alto diventa gialla o rossa con il **titolo**, e il riquadro centrale mostra i **passi numerati** al posto dei registri. I registri restano visibili più in piccolo sotto il riquadro.
- **Quando il problema si risolve**, il riquadro sparisce da solo e nella riga eventi resta "✓ risolto alle …".
- **Ogni messaggio indica cosa succede dopo** ("l'organo ripartirà da solo", "attendi 1 minuto"), così l'organista sa se deve fare qualcosa o solo aspettare.
- **Se non si risolve da sola entro un tempo dato**, il messaggio aggiunge: *"Se non si risolve: chiama il tecnico"* con nome e telefono (da decidere).

Il termine per il PC master è da confermare: qui uso **"computer dell'impianto audio"**, cioè quello a cui sono collegate le casse.

| Situazione | Livello | Titolo (barra in alto) | Cosa fare (riquadro) |
|---|---|---|---|
| In attesa del master all'avvio (< 2 min) | info | "Avvio: collegamento con l'impianto audio…" | "Attendi. L'organo parte da solo." |
| In attesa del master (> 2 min) | **problema** | "Le casse non sono collegate" | 1. Controlla che il computer dell'impianto audio sia acceso. 2. Controlla il cavo di rete tra i due computer. 3. Quando il collegamento torna, l'organo parte da solo. |
| Master perso durante l'esecuzione | **problema** | "Le casse non ricevono più il suono" | stessi passi; "il suono torna da solo quando il collegamento riprende" |
| Organo in caricamento | info | "Caricamento dell'organo… 45%" | "Attendi circa 1 minuto." |
| GrandOrgue riavviato dopo un crash | attenzione | "L'organo si è riavviato" | "Attendi il caricamento (circa 1 minuto). Se succede di nuovo, chiama il tecnico." |
| GrandOrgue fermo dopo troppi crash | **problema** | "L'organo non riesce a partire" | "Spegni e riaccendi il computer dell'organo. Se il problema resta, chiama il tecnico." |
| Finestra di errore di GrandOrgue | **problema** | "Errore dell'organo" | "Chiama il tecnico." + testo dell'errore in piccolo, per il tecnico |
| Cuffie inserite | attenzione fissa | "Cuffie inserite: le casse della chiesa sono spente" | "Togli le cuffie dalla presa verde dietro il computer per suonare in chiesa." |
| Scatti nel suono (xrun > 2/min) | attenzione | "Il suono può avere piccoli scatti" | "Puoi continuare a suonare. Se peggiora, avvisa il tecnico dopo la messa." |
| Scatti gravi (xrun > 10/min) | **problema** | "Il suono si interrompe" | "Evita i registri pieni finché non migliora. Avvisa il tecnico." (da verificare se aiuta davvero) |
| Volume in saturazione (clip) | attenzione | "Volume troppo alto" | "Abbassa il volume sul mixer dell'impianto." (da adattare a come si regola il volume in chiesa) |
| Dispositivo della console scollegato (era presente, ora sparito) | attenzione | "Una tastiera è stata scollegata" | "Controlla che i cavi USB della console siano inseriti. Prova a premere un tasto." (Quale tastiera lo è solo se il dispositivo corrisponde a un solo manuale: da verificare alla console) |
| Dashboard senza dati | — | "STATO NON DISPONIBILE" (grigio) | "La schermata non riceve informazioni. L'organo potrebbe funzionare comunque: prova a suonare." (§6.5) |
| Nota bloccata | attenzione | "Una nota resta suonata (II, Do4)" | "Premi e rilascia di nuovo quel tasto." |
| Computer troppo caldo / memoria scarsa | attenzione | "Il computer dell'organo è sotto sforzo" | "Puoi continuare. Avvisa il tecnico dopo la messa." |

Da decidere: **nome e telefono del tecnico** da mostrare, e come l'organista regola il volume in chiesa (mixer? amplificatore?).

### 6.5 Affidabilità della dashboard

**La dashboard non deve mai dire "ORGANO PRONTO" se ha perso il contatto con le fonti che le permettono di saperlo.**

- **Ogni fonte ha un'ora dell'ultimo aggiornamento:** file di stato di `startup.sh`, JACK, ascoltatore MIDI, misuratore audio, sensori. Ognuna ha anche un tempo massimo oltre il quale il dato è "vecchio" (per esempio 5 s per lo stato, 2 s per i livelli).
- **Stato verde solo se tutte le fonti necessarie sono fresche** (stato di `startup.sh`, JACK, GrandOrgue). Se una manca:
  - la barra in alto diventa **grigia** con "STATO NON DISPONIBILE", mai verde;
  - la parte che dipende da quella fonte si mostra in grigio con "—", senza l'ultimo valore congelato;
  - un **indicatore discreto** in basso a destra dice quale fonte manca, per il tecnico (per esempio "dati registri: nessun aggiornamento da 40 s").
- **Fonti facoltative** (spettro, livelli, temperatura): se mancano si spengono solo i rispettivi riquadri, senza cambiare lo stato generale.
- **Ogni processo della dashboard** (interfaccia, ascoltatore MIDI, misuratore audio) scrive un battito periodico. `startup.sh` lo controlla e riavvia il processo fermo, annotandolo nel log.
- **Orologio di sistema:** all'avvio salta di anni (audit P4), quindi la freschezza si misura con un **orologio monotono**, non con l'ora del giorno.

## 7. Prestazioni: budget e verifica

- **Budget:** dashboard intera **< 5% di CPU** in media. È un **obiettivo da verificare, non una garanzia**. Nessun thread realtime tranne la callback minima di `organo-meter`, che fa solo massimo e somma dei quadrati, mai FFT.
- **Lo spettro sempre visibile è una decisione condizionata alla misura.** Diventa definitivo solo dopo la prova **con il master reale in chiesa**, a 256 campioni, con **accordi pieni e registrazioni ricche** tenuti per diversi minuti, oltre che a organo fermo. Se la misura mostra xrun in più, lo spettro passa a un aggiornamento più lento oppure resta visibile solo fuori dalla messa. Si decide con i numeri alla mano.
- **Priorità:** raccoglitore e interfaccia con `nice 15`. `organo-meter` registrato in JACK ma con la FFT in un thread normale.
- **Verifica a ogni fase:** conteggio degli xrun in 10 minuti, **con e senza dashboard**, con organo fermo e con un accordo pieno tenuto. Si accetta solo se la differenza è zero.
- **Spettro sempre visibile, ma economico:** FFT nel client C, fuori dalla callback realtime, a circa 10–15 aggiornamenti al secondo; 30 bande a terzi d'ottava (somme sullo spettro, niente disegno di migliaia di punti); disegno cairo solo delle barre cambiate.
- **Riduzione automatica:** se gli xrun aumentano, lo spettro dimezza la frequenza di aggiornamento e, al limite, si congela con la scritta "spettro in pausa". Lo stato e i registri restano sempre aggiornati.

## 8. Fasi

| Fase | Contenuto | Fatto quando |
|---|---|---|
| **0. Prove** | prova della §5 (invio MIDI di GrandOrgue); budget misurato a vuoto; prova dei caratteri a schermo intero sul monitor | **§5 riuscita** (24/10); **schermata approvata** (24/10); budget di CPU da misurare con il master vero |
| **1a. Splash di avvio** (fatto 24/10) | `~/organo/splash.py` lanciato da `startup.sh`: passi dell'avvio con spunte, percentuale reale di caricamento (posizione di lettura della cache), messaggi in chiaro (attesa, casse non collegate dopo 2 min, riavvio dopo un crash, errore, avvio interrotto), "ORGANO PRONTO" e chiusura. `startup.sh` scrive lo stato in `/run/user/1000/organo/stato`; zenity resta come ripiego. Per le prove a casa: `ORGANO_JACKD="jackd -R -d dummy …" startup.sh` | **Collaudato il 24/10:** avvio reale senza master (attesa, poi rosso dopo 120 s); avvio a cache fredda (caricamento 0→100% in circa 80 s, poi pronto); crash simulato (SEGV: riavvio e splash giallo); errore provocato (buffer 512: "Midi & Audio Settings" ed "Error" rilevati, splash chiuso dopo 15 s). **Scoperto:** GrandOrgue può aprire le porte audio prima di caricare, quindi "pronto" richiede porte presenti, nessuna finestra "Loading sample set", nessuna cache in lettura, per 3 s continui |
| **1. Stato del sistema** | dashboard a schermo intero; modalità, master, organo e caricamento %, JACK e xrun, CPU/RAM/temp, cuffie, dispositivi MIDI, finestre di GrandOrgue nascoste, barra eventi, **affidabilità dei dati** (§6.5); `startup.sh` scrive il file di stato e lancia la dashboard; gli avvisi zenity passano nella dashboard (zenity resta come ripiego se la dashboard non gira) | avvio a freddo con e senza master: ogni stato si vede correttamente; xrun invariati. **Collaudo del rilevatore di finestre:** (a) errore vero provocato con un'istanza di prova a buffer sbagliato ("wants a different samples per buffer", riprodotto il 24/10): deve comparire l'allarme con il testo; (b) finestra delle impostazioni aperta; (c) un'ora di funzionamento normale senza falsi allarmi. **Collaudo dell'affidabilità:** fermando a turno ogni fonte, lo stato non resta mai verde.<br>**Fatto il 24/11:** `splash.py` non si chiude più a organo pronto: diventa il pannello con le righe Impianto audio (da `http://10.0.0.100/stato.txt` di NetDaC, ogni 5 s, vecchio dopo 15 s), Organo, Suono (blocchi persi al minuto dal log di jackd più il contatore di NetDaC; giallo >2, rosso >10), Cuffie (file `cuffie` scritto da `startup.sh`, che usa zenity solo se la schermata è chiusa), Tastiere (dispositivi MIDI del kernel; giallo solo se uno sparisce), Computer (carico e memoria; **niente temperatura**: il sensore k10temp di questo Athlon segna circa 11 °C, non è affidabile). Messaggi della §6.4 per questi casi, ultimi 3 eventi in basso, riquadro "cosa fare" con le righe compatte. CPU della schermata circa 4–5%. **Provato a casa con NetDaC vero:** pronto in verde; riavvio di NetDaC con l'organo acceso → rosso "Le casse non ricevono più il suono" per 36 s, poi verde da solo. **Manca:** collaudo a freddo senza master, collaudo del rilevatore di finestre (a, b, c), fermo di ogni fonte, xrun con e senza schermata in chiesa |
| **2. Registri e MIDI** | ascoltatore MIDI separato (§4); pannello dei registri accesi con **nomi leggibili** (tabella `nomi_registri.tsv`: nome in GrandOrgue → nome mostrato, da far confermare all'organista), casse espressive, combinazione corrente, attività per tastiera, note bloccate, "comando senza effetto"; "stato non noto" finché manca la raffica iniziale (§5) | tutte le verifiche della §5 superate; ogni placchetta e pistone si riflette sullo schermo entro 0,5 s; dopo un crash simulato di GrandOrgue i registri tornano "non noti" e poi corretti.<br>**Fatto il 24/11 (in parte):** attivati sul sistema vero gli invii nel `.cmb` di velesovo4 (71 elementi, `strumenti/aggiungi-invio-midi.awk`) e `Midi Through` in `[MIDIOut]`; backup dei due file originali sul PC organo in `~/backup-20261124/`. `organo/registri.py` (lanciato e sorvegliato da `startup.sh`, porta di sola ricezione) scrive lo stato in `/run/user/1000/organo/registri`; la schermata mostra i registri accesi per divisione (PEDALE, I, II, III), unioni, tremoli e casse espressive, con i nomi di `organo/nomi_registri.tsv` (generati da `strumenti/nomi_registri.py`, **da far confermare all'organista**). "Stato non noto" se l'ascoltatore tace da 6 s, se GrandOrgue è cambiato o finché la raffica non è completa. **Provato a casa:** raffica completa (71/71) a ogni caricamento; Memoria 1 dell'intro mostrata correttamente; Principal 8' e I/P inseriti e tolti via `Midi Through` → schermata aggiornata entro 1,5 s. **Manca:** combinazione corrente, attività per tastiera, note bloccate, "comando senza effetto"; le verifiche 3–6 della §5 alla console (crash, tutti i pistoni, casse per tutta la corsa, confronto con GrandOrgue) |
| **3. Audio** | `organo-meter` in C: livelli e clip, poi spettro con riduzione automatica | livelli coerenti con l'ascolto; **misura in chiesa con master reale e accordi pieni**: xrun invariati con lo spettro attivo, altrimenti si applica il ripiego della §7.<br>**Fatto il 24/11:** `organo/organo-meter.c`, compilato sul PC organo **senza header di JACK** (prototipi dichiarati nel sorgente, collegato a `libjack.so.0`; il PC è offline). Si collega da solo a `GrandOrgue:outport 0–3` e ci si ricollega dopo un riavvio; nella callback solo picco, somma dei quadrati, saturazioni e buffer circolare; FFT 4096 punti con finestra di Hann nel thread normale, 30 bande a terzi d'ottava; scrive `/run/user/1000/organo/audio` 10 volte al secondo. Lanciato e sorvegliato da `startup.sh`. La schermata mostra spettro e livelli L (canali 1+3) / R (2+4) aggiornando **solo quella zona** 5 volte al secondo (8 costava troppo); con più di 2 scatti al minuto lo spettro va "in pausa"; saturazioni negli ultimi 10 s → giallo "Volume troppo alto". **Misurato a casa (1 min, organo fermo):** schermata 3,6% CPU, ascoltatore registri 0,9%, organo-meter 2,4% (in tutto ~7%, sopra l'obiettivo del 5% ma su 4 core); scatti uguali con e senza organo-meter (184 contro 185 in 30 s, causati da altro, vedi TODO). **Manca:** misura in chiesa con accordi pieni |
| **4. Strumenti per l'organista** | **test automatico all'avvio**, senza intervento, con **tre stati per ogni voce: verde = verificato, grigio = non ancora verificato, rosso = guasto accertato**. (a) Controlli di sistema: master, JACK e buffer, organo caricato, dispositivi MIDI presenti, cuffie, temperatura, xrun nei primi minuti. (b) **Controlli passivi**: la prima nota da ogni manuale, dalla pedaliera e da ogni cassa espressiva la porta da grigio a verde. **Il grigio non è mai un allarme.** Il rosso vale solo per guasti accertati (dispositivo sparito, master assente oltre la soglia). Quando tutto è verde il pannello si riduce a "Test superato"; se resta del grigio, a "Test superato (II non ancora usata)". Riepilogo dopo la messa (xrun, allarmi, durata). | dopo l'accensione e le prime note, l'organista vede "Test superato" senza aver fatto nulla di speciale; ogni guasto simulato (master spento, dispositivo MIDI scollegato, cuffie inserite) produce il suo rosso; **una tastiera non suonata resta grigia e non genera allarmi**.<br>**Fatto il 24/11:** riga "Test" nel pannello. Sistema: impianto audio, JACK a 48 kHz / 256 (`jack_bufsize`), tastiere presenti, scatti nei primi 5 minuti (≤ 10). Passivi (da `registri.py`, che ascolta i dispositivi MIDI della console e ignora Midi Through, cioè l'intro): prima nota di PEDALE (ch 5), I (ch 7), II (ch 2), III (ch 1), primo movimento delle casse II e III. Esito: rosso "guasto: …" / grigio "in corso: …" / verde "superato (non ancora usate: …)" / "superato". Niente temperatura (sensore inaffidabile). Note bloccate oltre 90 s registrate dall'ascoltatore. **Riepilogo** della sessione in `~/.log/organo/riepilogo.txt` (ogni 10 min) e una riga in `~/.log/organo/riepiloghi.log` alla chiusura, anche allo spegnimento (SIGTERM). **Provato a casa:** note finte su Pedale, I e II e movimento della cassa II → segnati; riepiloghi scritti a ogni chiusura. **Manca:** prova alla console vera, guasti simulati (dispositivo scollegato), note bloccate mostrate sullo schermo |
| 5. Migrazione | passaggio al nuovo sistema (Xubuntu 24.04, GrandOrgue 3.x) | stesso comportamento sul nuovo sistema |

## 9. Fuori dal perimetro (per ora)

- Comandare GrandOrgue dalla dashboard (accendere registri, cambiare organo): aumenta il rischio e duplica la finestra di GrandOrgue.
- Numero di voci attive (non esposto da GrandOrgue 0.3.1), spettrogramma, correlazione di fase.
- Registrazione audio della messa.

## 10. Decisioni

Prese il 2026-10-24:

1. **Un solo monitor, dashboard a schermo intero.** L'organista non tocca mai GrandOrgue (§6.1).
2. **Spettro sempre visibile durante la messa** (§6.2, §7), **subordinato alla misura con il master reale** (§7).
3. **Caratteri grandi:** l'organista è abbastanza vicino, ma il testo resta grande (§6.1).

4. **Registri senza comando MIDI:** si accetta che non siano raggiungibili; l'organista non li usa (§6.1).
5. **Nomi dei registri leggibili** sulla dashboard ("Rohrflöte 8'", non "Rohrfloet8"), da una tabella di corrispondenza (fase 2). Rinominare anche nel file `.organ` resta una decisione separata (audit registri §6.4).
6. **Test automatico all'avvio** (fase 4): controlli di sistema automatici più controlli passivi alle prime note.
7. **Un solo utente: l'organista.** Testi brevi e diretti, senza spiegazioni per utenti occasionali; i dettagli tecnici vanno nel manuale.

Integrate il 2026-10-24 dopo la revisione del piano: stato dei registri mostrato solo se noto (§5), tre stati nel test automatico (fase 4), collaudo del rilevatore di finestre (fase 1), affidabilità della dashboard (§6.5), spettro condizionato alla misura (§7).

Aperte, ma non bloccano la fase 1:

- nome e telefono del tecnico da mostrare nei messaggi;
- nome del PC master per l'organista ("computer dell'impianto audio"?);
- come si regola il volume in chiesa (per il messaggio "Volume troppo alto").

## 11. Rischi

| Rischio | Mitigazione |
|---|---|
| La dashboard rovina l'audio | budget misurato a ogni fase, priorità bassa, spettro economico con riduzione automatica |
| Errori di GrandOrgue invisibili dietro la dashboard | rilevamento delle finestre di GrandOrgue (§6.1) come allarme critico |
| La dashboard mostra uno stato sbagliato (per esempio un registro creduto acceso) | fonte esatta (§5); "stato non noto" finché manca la raffica iniziale; verifiche sul sistema reale (§5) |
| La dashboard si ferma o mostra dati vecchi come se fossero attuali | freschezza per ogni fonte, stato grigio "non disponibile", battito controllato da `startup.sh` (§6.5) |
| Falsi allarmi (tastiera "guasta" solo perché non usata, finestre scambiate per errori) | tre stati nel test, rosso solo per guasti accertati; collaudo del rilevatore (fase 1) |
| Distrazione dell'organista | niente animazioni inutili, un solo colore di stato, niente finestre a comparsa |
| Lavoro buttato con la reinstallazione | tecnologie portabili (Python 3, GTK 3, MIDI ALSA) |
| Schermo sempre acceso | i salvaschermi sono disattivati: valutare uno sfondo scuro per non affaticare il monitor |
