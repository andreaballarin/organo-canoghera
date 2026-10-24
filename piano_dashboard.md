# Piano — Console di controllo per l'organista

Stato: **bozza da discutere** (2026-10-24). Niente è ancora realizzato.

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
| Software mancante | numpy, header di sviluppo JACK (`libjack-jackd2-dev`), da installare solo per §6.3 | idem |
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

Da verificare in una prova:
- che GrandOrgue 0.3.1 invii davvero gli eventi per ogni tipo di elemento;
- che all'avvio invii lo stato iniziale;
- che il `.cmb` modificato venga accettato.

Se non funziona, il ripiego è **ricostruire lo stato dai comandi della console** (placchette + memorie dei pistoni). È meno preciso: non vede i cambi fatti col mouse.

## 6. Schermata

### 6.1 Dove metterla

| Opzione | Come | Pro | Contro |
|---|---|---|---|
| **A. Stesso monitor** (consigliata per iniziare) | GrandOrgue in alto a sinistra (circa 1484×676); dashboard nella **fascia in basso** (1920×circa 380) e nella **colonna a destra** (circa 430×676) | nessun hardware in più | spazio limitato, lo spettro va ridotto |
| B. Secondo monitor | dashboard a schermo intero su HDMI-1 o VGA-0 | spazio, leggibilità | un monitor da posizionare in chiesa |
| C. Dashboard a schermo intero, GrandOrgue dietro | | massima leggibilità | **sconsigliata**: 14 registri si comandano solo dalla finestra di GrandOrgue |

### 6.2 Schizzo dell'opzione A

```
┌──────────────────────────────────────────────────────────┬─────────────────────┐
│                                                          │ ● ORGANO PRONTO     │
│                                                          │  velesovo4 · rete   │
│                 finestra GrandOrgue                      │  master: 2 h 14 min │
│                 (registri, tastiere)                     │                     │
│                                                          │ AUDIO  ▮▮▮▮▮▮▯▯ L   │
│                                                          │        ▮▮▮▮▮▯▯▯ R   │
│                                                          │  picco −6 dB  CLIP 0│
│                                                          │                     │
│                                                          │ CUFFIE  —           │
│                                                          │ MIDI  III II I P    │
│                                                          │       ●   ●  ●  ○   │
├──────────────────────────────────────────────────────────┴─────────────────────┤
│ P  Subbas16 Octavbas8 │ I  Principal8 Rohrfloet8 Octav2 │ II Gedackt8 KleinG.4 │
│ III Voix céleste Aeoline │ Unioni: I/P II/I │ Trem: — │ Comb.: 3 ◄ ►            │
├───────────────────────────────────────────────────────────────────────────────┤
│ ✓ 15:02 master collegato   ✓ 15:03 organo caricato   ⚠ 15:40 3 xrun in 1 min   │
└───────────────────────────────────────────────────────────────────────────────┘
```

- **In alto a destra:** stato generale, con un solo colore e una sola frase (verde "ORGANO PRONTO", giallo "ATTENZIONE: …", rosso "PROBLEMA: …").
- **Fascia centrale:** registri accesi per divisione, unioni, tremoli, combinazione corrente. È la parte musicale.
- **Riga in basso:** gli ultimi eventi con orario e livello.
- **Spettro:** a comando (pulsante o area cliccabile), non sempre visibile.

### 6.3 Livelli di allarme

| Condizione | Livello | Soglia (da tarare) | Fonte |
|---|---|---|---|
| In attesa del master | attenzione → critico dopo 2 min | file di stato | |
| Master perso durante l'esecuzione | critico | porte `system:` sparite | |
| Organo in caricamento | informazione (con %) | `/proc` | |
| GrandOrgue in crash o riavviato | critico → informazione dopo il riavvio | log | |
| xrun | attenzione se >2 al minuto, critico se >10 | log jackd | |
| Clip in uscita | attenzione | organo-meter | |
| Cuffie inserite (impianto muto) | **attenzione fissa** | amixer | |
| Nessun MIDI da una tastiera per tutta la sessione | informazione | aseqdump | |
| Nota bloccata | attenzione | aseqdump | |
| Temperatura CPU alta | attenzione | sensors | |
| Memoria libera < 500 MB | attenzione | psutil | |

## 7. Prestazioni: budget e verifica

- **Budget:** dashboard intera **< 5% di CPU** in media; nessun thread realtime tranne la callback minima di `organo-meter`, che fa solo massimo e somma dei quadrati, mai FFT.
- **Priorità:** raccoglitore e interfaccia con `nice 15`. `organo-meter` registrato in JACK ma con la FFT in un thread normale.
- **Verifica a ogni fase:** conteggio degli xrun in 10 minuti, **con e senza dashboard**, con organo fermo e con un accordo pieno tenuto. Si accetta solo se la differenza è zero.
- **Spegnimento automatico:** se gli xrun aumentano mentre lo spettro è attivo, lo spettro si spegne e compare un avviso informativo.

## 8. Fasi

| Fase | Contenuto | Fatto quando |
|---|---|---|
| **0. Decisioni e prove** | layout (A/B), prova della §5 (invio MIDI di GrandOrgue), budget misurato a vuoto | decisioni scritte qui; prova §5 riuscita o ripiego scelto |
| **1. Stato del sistema** | modalità, master, organo e caricamento %, JACK e xrun, CPU/RAM/temp, cuffie, dispositivi MIDI, barra eventi; `startup.sh` scrive il file di stato e lancia la dashboard; gli avvisi zenity passano nella dashboard (zenity resta come ripiego se la dashboard non gira) | avvio a freddo con e senza master: ogni stato si vede correttamente; xrun invariati |
| **2. Registri e MIDI** | pannello dei registri accesi, combinazione corrente, attività per tastiera, note bloccate, "comando senza effetto" | ogni placchetta e pistone si riflette sullo schermo entro 0,5 s |
| **3. Audio** | `organo-meter` in C: livelli e clip; poi spettro a comando | livelli coerenti con l'ascolto; xrun invariati |
| **4. Strumenti per l'organista** | **prova prima della messa** guidata (premi un tasto per manuale, la pedaliera, le casse espressive: spunta verde); riepilogo dopo la messa (xrun, allarmi, durata); modalità concerto (solo stato e registri) | prova eseguibile dall'organista senza aiuto |
| 5. Migrazione | passaggio al nuovo sistema (Xubuntu 24.04, GrandOrgue 3.x) | stesso comportamento sul nuovo sistema |

## 9. Fuori dal perimetro (per ora)

- Comandare GrandOrgue dalla dashboard (accendere registri, cambiare organo): aumenta il rischio e duplica la finestra di GrandOrgue.
- Numero di voci attive (non esposto da GrandOrgue 0.3.1), spettrogramma, correlazione di fase.
- Registrazione audio della messa.

## 10. Decisioni da prendere

1. **Layout:** A (stesso monitor) o B (secondo monitor)?
2. **Cosa vede l'organista sempre** e cosa solo a richiesta: lo spettro è davvero utile in messa?
3. **Lingua e termini:** "registri" o nomi dei registri? Nomi originali o leggibili (vedi audit registri §6.4)?
4. **Dimensione del testo:** a che distanza dallo schermo sta l'organista?
5. **Dove si clicca:** l'organista usa il mouse durante la messa? Lo schermo è touch?
6. **Chi lo usa:** solo un organista o più persone (sostituti)? Cambia quanto deve essere autoesplicativa.

## 11. Rischi

| Rischio | Mitigazione |
|---|---|
| La dashboard rovina l'audio | budget misurato a ogni fase, priorità bassa, spettro solo a comando e spento automaticamente |
| La dashboard mostra uno stato sbagliato (per esempio un registro creduto acceso) | fonte esatta (§5) o, col ripiego, segnalare chiaramente "stato stimato" |
| Distrazione dell'organista | niente animazioni inutili, un solo colore di stato, niente finestre a comparsa |
| Lavoro buttato con la reinstallazione | tecnologie portabili (Python 3, GTK 3, MIDI ALSA) |
| Schermo sempre acceso | i salvaschermi sono disattivati: valutare uno sfondo scuro per non affaticare il monitor |
