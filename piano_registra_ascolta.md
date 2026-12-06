> Documento storico, fermo al 2026-11-24: può essere superato. Per lo stato attuale vedi [README](README.md) e [docs/](docs/).

# Piano — "Registra e ascolta": registrazioni MIDI dell'organista e riproduzione

Autore: **Andrea Ballarin**

Stato: **piano approvato** (2026-10-25). **Passo 0 superato** il 25/10 (risultati sotto). **24/11:** passo 1 a metà (ascolto del canale 16 attivo sul sistema vero; **comandi del canale 15 nel `.cmb` vero NON ancora aggiunti**), passi 2–4 scritti e provati (sotto), **non ancora installati** sul PC organo.

## Realizzazione dei passi 2–4 (24/11)

- **`organo/brani.py`**, il motore. Comandi `registra`, `ascolta N`, `ferma`, `azzera`, `ripara`. Ogni azione è un processo a sé in una sessione propria, con lo stato in RAM (`/run/user/1000/organo/registratore`, JSON). Una sola azione alla volta (lock). La procedura di arresto è unica e idempotente: ferma `aplaymidi`, rilascia le note, manda lo stato desiderato sul canale 15, attende la conferma dall'ascoltatore `registri.py` (3 s) e riprova una volta, poi FERMO o ERRORE. Vale anche la regola dello stato desiderato: un cambio di registri fatto dalla console durante l'ascolto vince. Brani in `organo/brani/N.mid` + `N.json`; le categorie si cambiano solo in `brani.CATEGORIE`.
- **Una correzione al piano.** Quando l'ascolto si ferma perché l'organista suona, **non** si rilasciano tutte le note 36–96. Un rilascio arriverebbe a GrandOrgue sulla stessa tastiera e toglierebbe la nota che l'organista sta tenendo. Si rilasciano solo le note che il brano ha accese in quell'istante (calcolate dal file), esclusi i tasti premuti dall'organista. Negli altri arresti (fine, Ferma, riparazione) il rilascio resta completo.
- **`organo/registra_ui.py`**, l'interfaccia dentro `splash.py`:
  - barra rossa "REGISTRAZIONE IN CORSO m:ss" o blu "▶ titolo · m:ss / m:ss", con "■ Ferma" in alto a destra;
  - in ERRORE il messaggio in chiaro con "Ho sistemato";
  - pulsanti "Suona un brano" e "Registra e ascolta" accanto a "Chiudi";
  - pannello con REGISTRA / FERMA E SALVA, elenco filtrabile, Ascolta, Nome (tastiera), Categoria (pulsanti grandi), Elimina con secondo clic di conferma;
  - dopo 5 s di registrazione il pannello torna alla schermata principale;
  - vista "Suona un brano" con i momenti e i riquadri ▶ (solo brani con categoria).
- **Prove sul PC organo con GrandOrgue vero e una console simulata**, da `/tmp`, senza toccare la configurazione né la schermata in uso:
  - file MIDI (2b): rilascio orfano, tasto tenuto alla fine, note doppie su Midi Through ignorate, placchette non salvate, stato iniziale in testa, cassa +1, registro prima della nota a parità di istante, silenzio iniziale tolto;
  - ciclo (14/14): registra e salva; console suonata durante l'ascolto → fermato in **6 ms** e **nota dell'organista non rilasciata**; ascolto fino alla fine; Ferma a metà chiamato due volte; processo ucciso con `kill -9` e poi `ripara`; seconda registrazione rifiutata; registrazione senza note non salvata;
  - ripristino che fallisce (2d) → ERRORE, nuove azioni rifiutate, "Ho sistemato" → FERMO;
  - interfaccia: 13 schermate di una copia separata della schermata guidata passo per passo.
- **Manca:**
  - **i comandi del canale 15 nel `.cmb` vero** (passo 1). Senza, la riproduzione suona le note ma non rimette i registri del brano, e il ripristino riesce solo se i registri non sono cambiati;
  - l'installazione sul PC organo e le prove in chiesa (verifiche 1, 4, 5, 6, 7);
  - la documentazione (passo 5).

## Risultati del passo 0 (25/10, istanza di prova `fase0`, JACK `dummy`)

Strumenti:
- `strumenti/prova_ciclo_midi.py`, le prove;
- `organo/seq.py`, accesso diretto al sequencer ALSA con ctypes, niente da installare;
- `organo/midi_file.py`, lettura e scrittura dei file MIDI;
- `strumenti/aggiungi-comandi-servizio.awk`, i comandi del canale 15.

Il `.cmb` di prova si ottiene da quello vero con i due script awk.

| Prova | Esito |
|---|---|
| (a) Canale 15 → conferma sul 16 | **142/142**: tutti i 69 interruttori accesi e spenti, e le 2 casse. Conferma in media in **2,9 ms**, al massimo 21,5 ms |
| (b) Ripristino dello stato completo | **11/11**: dopo le memorie 1, 3 e 4, e da 3 stati a caso con 20 elementi più le casse, anche dopo la memoria 2. Confermato in **3–67 ms**, molto sotto il limite di 3 s |
| (c) Sincronia di `arecordmidi` su console simulata e `Midi Through` | **superata**: gli eventi della console coincidono sulle due tracce (scarto 0,0 ms) e l'annuncio di Principal 8 arriva 1 ms dopo la placchetta, nell'ordine giusto |
| (d) Registratore interno di GrandOrgue | **escluso.** Registra via MIDI (canale 14), ma il file è proprietario: temporizzazione SMPTE e 255 sysex. Nel `.cmb` non c'è nessun comando per scegliere e riprodurre un file, quindi il criterio 2 non è soddisfatto. Si usa la soluzione esterna |

**Scoperta importante, le casse espressive:** GrandOrgue annuncia sempre **il valore ricevuto meno 1**; lo 0 resta 0. Vale anche per il pedale della console, ed è stato misurato su tutti i 128 valori. Di conseguenza:
- per rimettere l'annuncio `a` si manda `a+1`;
- in registrazione si salvano gli annunci e si convertono allo stesso modo;
- la conferma confronta valori annunciati.

Il valore 127 non viene mai annunciato: il massimo è 126.

Da notare: **un elemento già nello stato richiesto non viene annunciato.** La conferma quindi si basa sullo stato tenuto dall'ascoltatore, che lo conosce dalla raffica iniziale, e non sull'attesa di un annuncio per ogni elemento.

## Contesto

L'organista vuole **registrarsi mentre suona** (in formato MIDI, non audio) e poter **riascoltare** le registrazioni. La riproduzione serve anche ad **altre persone** (sacrestano, parroco) per far suonare un brano registrato quando l'organista non c'è (funerali, messe feriali).

Siccome l'organo è GrandOrgue, una registrazione MIDI riprodotta **suona con l'organo vero**: stessi campioni, stesso impianto, stesso volume, cuffie comprese. La mini intro di avvio (`organo/intro.py`) ha già dimostrato il meccanismo: comandi MIDI inviati a GrandOrgue sulla porta interna `Midi Through 14:0`.

Decisioni prese (25/10):
- **Comandi con il mouse** (c'è un mouse alla console).
- **Il pannello sta dentro la dashboard**, non in un'app separata.
- **La riproduzione la usano anche altri**: interfaccia a prova di errore, istruzioni anche per loro.

Conseguenza sul piano della dashboard (`piano_dashboard.md`): cadono due regole, "solo lettura" e "niente mouse" (§1, §6.1), e l'esclusione "comandare GrandOrgue" (§9). Si riformulano così: **la parte di stato resta solo da leggere; gli unici comandi sono registra/ascolta; GrandOrgue si comanda solo via MIDI, come farebbe la console, mai automatizzando la sua finestra.**

## Il problema da risolvere: la registrazione dei registri

Registrare le note è facile. Il difficile è **riprodurre anche la registrazione (i registri accesi)**:

1. i registri già accesi **prima** di premere "Registra" non compaiono in nessun evento MIDI;
2. i cambi fatti con il mouse o con le combinazioni non passano dalla console;
3. 14 registri, 2 unioni e 2 tremoli **non hanno un comando MIDI** sulla console (audit registri §6.2), quindi non si potrebbero rimettere.

**Soluzione:** due canali di servizio, entrambi verso e da `Midi Through`.

| Canale | Direzione | Contenuto | Stato |
|---|---|---|---|
| **16** | GrandOrgue → noi | GrandOrgue annuncia ogni cambio di registri, unioni, tremoli e casse, qualunque sia la causa | è la fase 2 della dashboard, **già verificato in fase 0** (`strumenti/aggiungi-invio-midi.awk`, piano dashboard §5) |
| **15** | noi → GrandOrgue | un comando diretto per **ogni** elemento: nota N = elemento N acceso o spento, CC N = cassa N | **nuovo**: eventi di ricezione aggiunti al `.cmb` con uno script, sullo stesso schema del 16 |

Con i due canali:
- **In registrazione** si salvano le **note della console** (canali 1, 2, 5, 7 e le casse) più gli **annunci di GrandOrgue sul canale 16**. All'inizio si scrive lo **stato completo** di tutti i 71 elementi, preso dall'ascoltatore della fase 2. I comandi della console sui canali 4, 6 e 11 (placchette e pistoni) **non** si salvano: il loro effetto è già negli annunci, e salvarli due volte farebbe richiamare due volte le combinazioni.
- **In riproduzione** gli annunci del 16 si riscrivono come comandi sul 15. Così si rimette **esattamente** la registrazione, anche i registri senza placchetta.

**Perché non il registratore interno di GrandOrgue** (`[MidiRecorderRecord]` e `[MidiRecorderStop]` esistono nel `.cmb`): il suo riproduttore in 0.3.1 sembra comandabile solo dal menu della finestra, che l'organista non usa. Inoltre il formato dei file è interno a GrandOrgue.

Nel passo 0 lo si prova comunque, per non più di 10 minuti. Si adotta solo se supera **tutti e tre** questi criteri:
1. si avvia e si ferma via MIDI;
2. si può **scegliere e riprodurre un file senza usare il menu**;
3. il formato si può elencare, rinominare ed eliminare dal nostro flusso.

Altrimenti si usa la soluzione esterna descritta qui.

## Macchina a stati e recupero dagli errori

Registrazione, riproduzione e arresto **non** sono comandi indipendenti, ma passaggi tra stati ammessi. Il principio è uno: **"comando inviato" non vuol dire "fatto"**. Ogni passaggio si chiude solo quando il canale 16 conferma che l'organo è nello stato previsto.

| Stato | Si entra | Si esce |
|---|---|---|
| **NON PRONTO** | all'avvio, dopo un crash o riavvio di GrandOrgue o dell'ascoltatore | stato dei 71 elementi noto (raffica iniziale ricevuta) → FERMO |
| **FERMO** | stato noto, nessuna attività | clic su Registra → REGISTRAZIONE; clic su Ascolta → RIPRODUZIONE |
| **REGISTRAZIONE** | acquisizione degli eventi; stato iniziale scritto in testa | "Ferma e salva" → **FINALIZZAZIONE** |
| **FINALIZZAZIONE** | post-elaborazione e **verifica del file**: si rilegge, si controllano durata e accoppiamento accensioni/rilasci | file valido → FERMO; file non valido → si conserva il grezzo e si segnala |
| **RIPRODUZIONE** | si fotografa lo **stato da ripristinare**; invio MIDI; si sorveglia la console | fine del brano, "Ferma", console suonata, processo morto o GrandOrgue sparito → RIPRISTINO |
| **RIPRISTINO** | procedura di arresto unica (sotto) | stato confermato dal canale 16 → FERMO; timeout → ERRORE |
| **ERRORE** | ripristino non confermato, o stato incoerente | **nessuna nuova riproduzione o registrazione** finché il problema non è risolto; messaggio chiaro (vedi sotto) |

**Procedura di arresto: una sola, idempotente.** Si può chiamare più volte e da qualunque causa: pulsante, fine del brano, console suonata, processo morto, chiusura della dashboard, uscita di `startup.sh`. Fa sempre gli stessi passi:
1. ferma `aplaymidi`, se c'è ancora;
2. manda i rilasci di tutte le note (36–96) sui canali 1, 2, 5 e 7;
3. invia sul canale 15 lo **stato desiderato** dei 71 elementi e delle casse;
4. **attende la conferma** sul canale 16, con un timeout di 3 s, e ripete l'invio una volta per gli elementi non confermati;
5. scrive l'esito nel log e nel file di stato.

**Stato desiderato, non fotografia fissa.** La fotografia presa prima di "Ascolta" è il punto di partenza. Se durante il brano arriva un cambio **dalla console** (pistone, placchetta), quello è una scelta dell'organista: vince e aggiorna lo stato desiderato. I cambi prodotti dal brano invece non lo toccano. La distinzione si fa guardando la **porta di provenienza**:
- gli eventi della riproduzione arrivano a GrandOrgue da `Midi Through`;
- quelli della console arrivano da "USB MIDI Interface".

Lo stesso criterio impedisce di scambiare la riproduzione per qualcuno che suona.

**Messaggio in caso di ERRORE** (in chiaro, per chi non è l'organista): "I registri non sono tornati come prima. Premi Annulla sulla console, poi richiama la combinazione che ti serve." Sotto, per il tecnico, quanti elementi non sono stati confermati.

**Riapertura della dashboard.** Il file di stato in RAM non basta: si verifica che
- il PID esista e sia proprio `arecordmidi` o `aplaymidi` (`/proc/<pid>/cmdline`), con l'ora di avvio coerente (`/proc/<pid>/stat`);
- GrandOrgue sia lo stesso dell'inizio (stesso PID);
- l'ascoltatore abbia lo stato noto.

Se qualcosa non torna, si esegue la procedura di arresto e si passa a FERMO o a ERRORE. Mai si mostra una registrazione "in corso" che non esiste più.

## Architettura

```
console USB ──► GrandOrgue ──(ch16 annunci)──► Midi Through ──┐
                     ▲                                          │
                     └──(ch15 comandi, note)── aplaymidi ◄──────┤ riproduzione
                                                                │
 arecordmidi (console + Midi Through) ──► file grezzo ──► post-elaborazione ──► brano .mid
```

- **Registrazione:** `arecordmidi -p <console>,14:0` scrive un file grezzo, una traccia per porta. Le due porte usano **un'unica coda del sequencer ALSA**, quindi i tempi sono confrontabili; va comunque **verificato nel passo 0** con cambi di registro durante accordi tenuti. Nella fusione delle tracce, a parità di istante, gli annunci di registro vanno **prima** delle note. Alla fine uno script Python filtra il file grezzo:
  - tiene le note e le casse della console e gli annunci del canale 16;
  - mette in testa lo stato iniziale;
  - toglie il silenzio iniziale e finale;
  - salva un **file MIDI standard** con i comandi sul canale 15.
- **Riproduzione:** `aplaymidi -p 14:0 brano.mid`, come l'intro.
- **Porte della console cercate per nome** ("USB MIDI Interface"), non per numero ALSA, perché il numero cambia (audit P3).
- **Processi figli in una sessione propria** (`setsid`): se la dashboard si chiude o si riavvia, registrazione e riproduzione continuano. Lo stato (`registra`/`ascolta`/fermo, PID, file, inizio) sta in RAM in `/run/user/1000/organo/registratore`, così la dashboard riaperta lo ritrova.
- **Brani salvati sulla chiavetta** in `~/organo/brani/`. Sono pochi KB ciascuno, e si scrive una volta sola alla fine, non di continuo.

## Regole di sicurezza

- **Mai partenze automatiche.** Si parte solo con un clic; l'unica eccezione è l'intro di avvio.
- **"Ferma" sempre visibile** durante registrazione e riproduzione, e grande.
- **Fermando una riproduzione**, comunque avvenga, si esegue la procedura di arresto unica, con ripristino **verificato** (sezione precedente).
- **Se qualcuno suona la console durante una riproduzione**, cioè arriva una nota da una porta "USB MIDI Interface", la riproduzione si ferma da sola e l'organo torna all'organista.
- **Non si registra durante una riproduzione** e non si riproduce durante una registrazione: un'azione alla volta.
- **Registrazione disponibile solo se lo stato dei registri è noto** (piano dashboard §5). Altrimenti il pulsante è grigio con il motivo, per esempio "attendi il caricamento dell'organo".
- **Durata massima** di una registrazione: 2 ore. Si controlla anche lo spazio libero.
- **Eliminare** un brano chiede conferma con un secondo clic su un pulsante rosso. Niente finestre a comparsa.

## Interfaccia (dentro la dashboard, 1920×1080, mouse)

Pulsanti **alti almeno 110 px**, testo 36–44 px, colori della dashboard: rosso per la registrazione, blu per la riproduzione, verde per lo stato normale.

### Schermata principale della dashboard
- In basso a destra un pulsante **"Registra e ascolta"**.
- **Durante una registrazione** la barra in alto diventa **rossa: "● REGISTRAZIONE IN CORSO 02:15"**, con un pulsante **"■ Ferma"** accanto. È visibile da qualunque vista.
- **Durante una riproduzione** la barra diventa **blu: "▶ Preludio in Fa · 1:23 / 3:40"**, sempre con **"■ Ferma"**.
- Il resto della dashboard (stato, registri, che ora si muovono da soli durante la riproduzione) continua a funzionare.

### Pannello "Registra e ascolta"
```
┌──────────────────────────────────────────────────────────────────────────────┐
│  REGISTRA E ASCOLTA                                              [ Chiudi ] │
├───────────────────────────┬──────────────────────────────────────────────────┤
│                           │  BRANI                                           │
│      ┌───────────────┐    │  ▸ Preludio in Fa           25/10  10:30  3:40   │
│      │   ●  REGISTRA  │    │    Registrazione 12          24/10  18:02  1:12  │
│      └───────────────┘    │    Registrazione 11          24/10  17:55  0:48  │
│                           │    …                                             │
│  Registra tutto: note,    │                                                  │
│  registri e combinazioni. │  [ ▶ ASCOLTA ]  [ ✎ RINOMINA ]  [ 🗑 ELIMINA ]    │
│                           │                                                  │
└───────────────────────────┴──────────────────────────────────────────────────┘
```
- **A sinistra**, un solo grande pulsante **REGISTRA**, con una riga che spiega cosa registra. Una volta premuto diventa **"■ FERMA E SALVA"** con il tempo trascorso.
- **A destra**, l'elenco dei brani: i più recenti in alto, righe alte, con nome, data, ora e durata. Clic su una riga = selezione. Sotto l'elenco tre pulsanti grandi:
  - **ASCOLTA**: durante l'ascolto diventa "■ FERMA" e compare la barra di avanzamento;
  - **RINOMINA**: casella di testo grande, perché c'è una tastiera;
  - **ELIMINA**: chiede conferma.
- **Nomi automatici:** "Registrazione N". La data mostrata viene dall'orologio di sistema, che all'avvio può essere sbagliato (audit P4, batteria CMOS). Il numero progressivo invece è sempre affidabile.
- **Pulsanti sotto l'elenco:** Ascolta, Nome, Categoria, Elimina. Elimina è piccolo e solo bordato di rosso: approvato il 25/10.
- **Durante la registrazione**, dopo **5 secondi** il pannello lascia il posto alla dashboard principale. Resta la barra rossa "REGISTRAZIONE IN CORSO" con **Ferma**, così l'organista vede i suoi registri mentre suona (deciso il 25/10).

### Categorie (decise il 25/10)

- **Le categorie sono i momenti della celebrazione:** Ingresso, Offertorio, Comunione, Meditazione, Uscita, Esequie, **confermate così** il 25/10. Ognuna ha un colore. L'elenco si può cambiare in un solo punto del codice.
- **Avvio da remoto** (telefono, pagina web): **non serve per ora**, quindi è fuori dal perimetro. Si fa tutto dal computer dell'organo.
- **Ogni registrazione nuova è "da ordinare".** L'organista le dà un nome e una categoria con i pulsanti **Nome** e **Categoria**. Categoria apre una scelta a pulsanti grandi, al posto dell'elenco e non in una finestra a comparsa.
- **Nell'elenco dell'organista** ogni brano mostra la categoria come etichetta colorata. Il pulsante "Mostra: …" filtra per categoria o per "da ordinare".
- **Dove si salvano:** accanto a ogni `brano.mid` c'è un piccolo `brano.json` con titolo, categoria, data e durata. Rinominare o cambiare categoria non tocca mai il file MIDI.

### "Suona un brano": la vista per il prete e per gli altri (decisa il 25/10)

- **Dalla dashboard principale** c'è un secondo pulsante, **"Suona un brano"**, accanto a "Registra e ascolta".
- **La vista è semplice:**
  - a sinistra i **momenti**, con il numero di brani;
  - a destra i brani del momento scelto, come **riquadri grandi** con un pulsante ▶ rotondo;
  - **un clic sul riquadro e il brano parte**;
  - si torna alla dashboard con la barra blu e **Ferma** in alto.
- **Compaiono solo i brani con una categoria.** Le registrazioni "da ordinare" e le prove dell'organista restano nascoste.
- **Il prete non può registrare, rinominare, cambiare categoria né eliminare.** Quelle funzioni sono solo nel pannello "Registra e ascolta".
- **Valgono le stesse regole di sicurezza:** si ferma se qualcuno suona la console, la registrazione di prima viene ripristinata con verifica, e c'è un solo brano alla volta.
- **Prototipo:** `dashboard/prototipi/registra_*.jpg` (dashboard, pannello, categoria, registrazione, riproduzione, semplice), generati da `prova_registra.py`.

## Fasi di realizzazione

| Passo | Contenuto | Fatto quando |
|---|---|---|
| **0. Prove del ciclo MIDI** (istanza di prova `--instance`, come la fase 0 della dashboard) | (a) **canale 15**: lo script aggiunge al `.cmb` di prova i comandi di ricezione per i 71 elementi; ogni elemento si accende e si spegne da `Midi Through`, compresi quelli senza placchetta, ed è **confermato sul canale 16**. (b) **Ripristino**: da uno stato qualsiasi si invia uno stato completo e si verifica la conferma di tutti i 71 elementi, anche dopo una combinazione. (c) **Sincronia**: `arecordmidi` su console e `Midi Through` insieme, con cambi di registro durante accordi tenuti, controllando l'ordine degli eventi. (d) Registratore interno di GrandOrgue, con i tre criteri di uscita | 71 elementi comandati e confermati; ripristino confermato in meno di 3 s; ordine degli eventi corretto |
| **1. Prerequisito: fase 2 della dashboard** | ascoltatore dello stato dei registri (canale 16), con invii e ricezioni aggiunti al `.cmb` vero (dopo un backup) e `Midi Through` attivo in `[MIDIOut]` | verifiche della §5 del piano dashboard superate |
| **2. Macchina a stati e arresto** | stati e passaggi della sezione "Macchina a stati", procedura di arresto unica e idempotente, stato desiderato con distinzione per porta di provenienza, controllo dei PID alla riapertura, stato ERRORE | prove da riga di comando con **errori provocati**: si uccide `aplaymidi`, si uccide la dashboard, si fa andare in crash GrandOrgue, si perde un annuncio (simulato), si chiama l'arresto due volte. Si finisce sempre in FERMO verificato o in ERRORE dichiarato |
| **3. Motore** | `organo/brani.py`: registra, finalizza e verifica il file, ascolta, sorveglia la console; lettura e scrittura dei file MIDI in un modulo comune con `intro.py` | prove da riga di comando: brano con cambi di registri (placchetta, mouse, combinazione) riascoltato uguale; test dei file (sotto) |
| **4. Interfaccia** (solo a ciclo MIDI dimostrato) | pannello e barre nella dashboard; prima della dashboard completa, nella schermata "Stato organo" (`splash.py --manuale`), che diventa la base della dashboard; stato ERRORE mostrato in chiaro | ciclo completo solo con il mouse: registra, ferma, rinomina, ascolta, ferma, elimina |
| **5. Documentazione** | manuale dell'organista (nuovo capitolo "Registrarsi e riascoltarsi"); **una pagina per gli altri utenti** ("Far suonare un brano registrato"); aggiornamento di `piano_dashboard.md` (regole, §9, nuova fase) | PDF rigenerati |

## File coinvolti

- **Nuovi:**
  - `config/home/grandorgue/organo/brani.py`: il motore;
  - `config/home/grandorgue/organo/midi_file.py`: lettura e scrittura dei file MIDI. Ci si sposta `file_midi()` da `intro.py`, che poi lo importa;
  - `strumenti/aggiungi-comandi-servizio.awk`: comandi di ricezione sul canale 15. In alternativa un'opzione di `strumenti/aggiungi-invio-midi.awk`, che ha già l'elenco degli elementi.
- **Modificati:**
  - il `.cmb` di velesovo4 sul PC dell'organo e `GrandOrgueConfig` (`[MIDIOut]` `Midi Through`), con backup in `~/.backup-modifiche-…`;
  - `startup.sh`: crea `~/organo/brani` e, alla chiusura, ferma un'eventuale riproduzione;
  - `piano_dashboard.md`, `docs/organista/manuale_organista.md` e un nuovo `docs/organista/brani_registrati.md`.
- **Da riusare:**
  - `pid_grandorgue`, `porte_jack`, `finestre_grandorgue` e `log` da `organo/splash.py`, come già fa `intro.py`;
  - lo schema dei comandi dei pistoni (canale 11, note 52–56) e dei canali della console dell'audit registri §5;
  - `strumenti/organo-audit.awk` per l'elenco degli elementi e i loro numeri.

## Verifica

1. **Prova a casa** con il PC Windows come master, come per l'intro.
   - Registrare 1 minuto in cui si suona: si accende un registro dalla placchetta, uno con il mouse, si richiama la combinazione 2, si muove una cassa.
   - Riascoltare con la registrazione iniziale diversa: il suono e la finestra di GrandOrgue devono seguire gli stessi cambi, e alla fine deve tornare la registrazione di prima.
2. **"Ferma" a metà:** nessuna nota appesa; registrazione di prima ripristinata **e confermata** dal canale 16.
2b. **Test dei file MIDI:**
    - note lunghe, note interrotte, sovrapposte, ribattute;
    - cambi di registro nello stesso istante di una nota;
    - ogni accensione ha il suo rilascio;
    - tempo e divisione corretti;
    - durata del file uguale a quella suonata, al netto dei silenzi tolti.
2c. **Cambio dalla console durante la riproduzione** (pistone): diventa lo stato desiderato e resta dopo l'arresto.
2d. **Ripristino che fallisce** (simulato, per esempio GrandOrgue fermo): si arriva allo stato ERRORE con il messaggio in chiaro, e nessuna nuova riproduzione è possibile finché non si risolve.
3. **Toccare un tasto della console durante la riproduzione:** la riproduzione si ferma entro mezzo secondo.
4. **Chiudere e riaprire la dashboard** durante una registrazione: la registrazione continua e la barra rossa ricompare.
5. **Crash simulato di GrandOrgue** durante una registrazione: la registrazione si chiude salvando quello che c'è, e il pulsante resta grigio finché lo stato dei registri non è di nuovo noto.
6. **Audio:** conteggio degli xrun con e senza registrazione attiva (budget del piano dashboard §7). La differenza deve essere zero.
7. **In chiesa con il master vero:** un ciclo completo fatto dall'organista e uno fatto da un'altra persona usando solo la pagina di istruzioni.
