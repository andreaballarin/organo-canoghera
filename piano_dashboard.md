# Piano — Console di controllo per l'organista

Stato: **piano approvato, decisioni prese** (2026-10-24, vedi §10). Niente è ancora realizzato.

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
| Finestra GrandOrgue | circa 1484×676, va lasciata accessibile: **14 registri si comandano solo dallo schermo** | screenshot, audit registri §6.2 |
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
| Spettro | stesso client, FFT a bassa frequenza | 3 | spegnimento automatico se compaiono xrun |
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
- **Non prende il fuoco della tastiera** e non si mette sopra la finestra di GrandOrgue.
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
│  20 Hz        200 Hz       2 kHz   20k  │  CLIP 0   CUFFIE —   MIDI  III II I P  │
│                                         │                         ●   ●  ●  ○    │
├─────────────────────────────────────────┴────────────────────────────────────────┤
│  ✓ 15:02 master collegato    ✓ 15:03 organo caricato    ⚠ 15:40 3 xrun in 1 min  │  ← eventi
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
| Nessun MIDI da una tastiera per tutta la sessione | informazione | aseqdump | |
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
| Tastiera o pedaliera senza segnale | attenzione | "La tastiera II non risponde" | "Controlla che il cavo USB della tastiera sia inserito. Prova a premere un tasto." |
| Nota bloccata | attenzione | "Una nota resta suonata (II, Do4)" | "Premi e rilascia di nuovo quel tasto." |
| Computer troppo caldo / memoria scarsa | attenzione | "Il computer dell'organo è sotto sforzo" | "Puoi continuare. Avvisa il tecnico dopo la messa." |

Da decidere: **nome e telefono del tecnico** da mostrare, e come l'organista regola il volume in chiesa (mixer? amplificatore?).

## 7. Prestazioni: budget e verifica

- **Budget:** dashboard intera **< 5% di CPU** in media; nessun thread realtime tranne la callback minima di `organo-meter`, che fa solo massimo e somma dei quadrati, mai FFT.
- **Priorità:** raccoglitore e interfaccia con `nice 15`. `organo-meter` registrato in JACK ma con la FFT in un thread normale.
- **Verifica a ogni fase:** conteggio degli xrun in 10 minuti, **con e senza dashboard**, con organo fermo e con un accordo pieno tenuto. Si accetta solo se la differenza è zero.
- **Spettro sempre visibile, ma economico:** FFT nel client C, fuori dalla callback realtime, a circa 10–15 aggiornamenti al secondo; 30 bande a terzi d'ottava (somme sullo spettro, niente disegno di migliaia di punti); disegno cairo solo delle barre cambiate.
- **Riduzione automatica:** se gli xrun aumentano, lo spettro dimezza la frequenza di aggiornamento e, al limite, si congela con la scritta "spettro in pausa". Lo stato e i registri restano sempre aggiornati.

## 8. Fasi

| Fase | Contenuto | Fatto quando |
|---|---|---|
| **0. Prove** | prova della §5 (invio MIDI di GrandOrgue); budget misurato a vuoto; prova dei caratteri a schermo intero sul monitor | **§5 riuscita** (24/10). Prova caratteri: `dashboard/prototipi/prova_caratteri.py` mostrata sul monitor, in attesa di giudizio. Budget: da misurare |
| **1. Stato del sistema** | dashboard a schermo intero; modalità, master, organo e caricamento %, JACK e xrun, CPU/RAM/temp, cuffie, dispositivi MIDI, finestre di GrandOrgue nascoste, barra eventi; `startup.sh` scrive il file di stato e lancia la dashboard; gli avvisi zenity passano nella dashboard (zenity resta come ripiego se la dashboard non gira) | avvio a freddo con e senza master: ogni stato si vede correttamente; xrun invariati |
| **2. Registri e MIDI** | pannello dei registri accesi con **nomi leggibili** (tabella `nomi_registri.tsv`: nome in GrandOrgue → nome mostrato, da far confermare all'organista), casse espressive, combinazione corrente, attività per tastiera, note bloccate, "comando senza effetto" | ogni placchetta e pistone si riflette sullo schermo entro 0,5 s |
| **3. Audio** | `organo-meter` in C: livelli e clip, poi spettro sempre visibile con riduzione automatica | livelli coerenti con l'ascolto; xrun invariati con lo spettro attivo |
| **4. Strumenti per l'organista** | **test automatico all'avvio**, senza intervento: (a) controlli di sistema con una spunta ciascuno: master, JACK e buffer, organo caricato, dispositivi MIDI presenti, cuffie, temperatura, xrun nei primi minuti; (b) **controlli passivi**: la prima volta che arriva una nota da ogni manuale, dalla pedaliera e da ogni cassa espressiva, la sua spunta diventa verde. Il pannello del test resta visibile finché tutto è verde, poi si riduce a una riga "Test superato". Riepilogo dopo la messa (xrun, allarmi, durata). | dopo l'accensione e le prime note, l'organista vede "Test superato" senza aver fatto nulla di speciale; ogni guasto simulato (master spento, tastiera scollegata, cuffie inserite) produce la sua spunta rossa |
| 5. Migrazione | passaggio al nuovo sistema (Xubuntu 24.04, GrandOrgue 3.x) | stesso comportamento sul nuovo sistema |

## 9. Fuori dal perimetro (per ora)

- Comandare GrandOrgue dalla dashboard (accendere registri, cambiare organo): aumenta il rischio e duplica la finestra di GrandOrgue.
- Numero di voci attive (non esposto da GrandOrgue 0.3.1), spettrogramma, correlazione di fase.
- Registrazione audio della messa.

## 10. Decisioni

Prese il 2026-10-24:

1. **Un solo monitor, dashboard a schermo intero.** L'organista non tocca mai GrandOrgue (§6.1).
2. **Spettro sempre visibile durante la messa** (§6.2, §7).
3. **Caratteri grandi:** l'organista è abbastanza vicino, ma il testo resta grande (§6.1).

4. **Registri senza comando MIDI:** si accetta che non siano raggiungibili; l'organista non li usa (§6.1).
5. **Nomi dei registri leggibili** sulla dashboard ("Rohrflöte 8'", non "Rohrfloet8"), da una tabella di corrispondenza (fase 2). Rinominare anche nel file `.organ` resta una decisione separata (audit registri §6.4).
6. **Test automatico all'avvio** (fase 4): controlli di sistema automatici più controlli passivi alle prime note.
7. **Un solo utente: l'organista.** Testi brevi e diretti, senza spiegazioni per utenti occasionali; i dettagli tecnici vanno nel manuale.

Nessuna decisione aperta per iniziare.

## 11. Rischi

| Rischio | Mitigazione |
|---|---|
| La dashboard rovina l'audio | budget misurato a ogni fase, priorità bassa, spettro economico con riduzione automatica |
| Errori di GrandOrgue invisibili dietro la dashboard | rilevamento delle finestre di GrandOrgue (§6.1) come allarme critico |
| La dashboard mostra uno stato sbagliato (per esempio un registro creduto acceso) | fonte esatta (§5) o, col ripiego, segnalare chiaramente "stato stimato" |
| Distrazione dell'organista | niente animazioni inutili, un solo colore di stato, niente finestre a comparsa |
| Lavoro buttato con la reinstallazione | tecnologie portabili (Python 3, GTK 3, MIDI ALSA) |
| Schermo sempre acceso | i salvaschermi sono disattivati: valutare uno sfondo scuro per non affaticare il monitor |
