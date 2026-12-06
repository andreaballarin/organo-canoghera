# Il software scritto per l'impianto

Questa pagina descrive i programmi che l'autore ha scritto, per comportamento. Il codice non è incollato qui: ogni parte rimanda ai suoi file. Gli indirizzi e le versioni sono in [panoramica.md](panoramica.md).

**Il codice è pensato per una sola macchina**: utente `grandorgue`, percorsi sotto `/home/grandorgue`, l'indirizzo di NetDaC, 8 canali via netjack. Per un altro impianto va adattato.

Per la storia delle decisioni vedi i piani datati [piano_dashboard.md](../piano_dashboard.md) e [piano_registra_ascolta.md](../piano_registra_ascolta.md).

## Avvio dell'organo

`config/home/grandorgue/startup.sh` parte all'accesso (`.config/autostart/organo.desktop`) e dall'icona "Avvia organo". Avvia JACK con il driver netone, aspetta che il master si colleghi, poi lancia GrandOrgue e lo rilancia se va in crash. Scrive i log in `~/.log/organo/`. [`intro.py`](../config/home/grandorgue/organo/intro.py) richiama la combinazione 1 e suona una breve cadenza, poi annulla i registri.

## Schermata di stato

Un pannello a schermo intero sul monitor del PC organo. All'avvio mostra i passi (sistema audio, collegamento con l'impianto, caricamento dell'organo); a organo pronto diventa il pannello di stato: impianto audio, registri accesi, unioni, tremoli, casse espressive, livelli e spettro, e il risultato di un test automatico.

- [`splash.py`](../config/home/grandorgue/organo/splash.py): la schermata.
- [`registri.py`](../config/home/grandorgue/organo/registri.py): ascolta lo stato dei registri da GrandOrgue.
- [`organo-meter.c`](../config/home/grandorgue/organo/organo-meter.c): misura livelli e spettro sulle uscite di GrandOrgue; solo ascolto.
- [`nomi_registri.tsv`](../config/home/grandorgue/organo/nomi_registri.tsv) e [`strumenti/nomi_registri.py`](../strumenti/nomi_registri.py): nomi mostrati dei registri. Sono una proposta automatica, da far confermare all'organista.
- [`netdac_log.sh`](../config/home/grandorgue/organo/netdac_log.sh): copia sul PC organo i log di NetDaC, che li perde a ogni riavvio.

La schermata importa `registra_ui.py`, quindi non è indipendente da Registra/Ascolta.

## Registra/Ascolta (in sviluppo, non ancora installato)

Registrare un brano suonato alla console e riascoltarlo, o farlo suonare a chi non è l'organista. Il commit 3dbe440 lo descrive come non ancora installato sul PC organo.

- [`brani.py`](../config/home/grandorgue/organo/brani.py): il motore (registra, salva, elenca, suona).
- [`registra_ui.py`](../config/home/grandorgue/organo/registra_ui.py): l'interfaccia dentro la schermata.
- [`midi_file.py`](../config/home/grandorgue/organo/midi_file.py) e [`seq.py`](../config/home/grandorgue/organo/seq.py): lettura e scrittura di file MIDI e accesso al sequencer ALSA; li usa anche `intro.py`.
- Prove e dimostrazioni: [`strumenti/demo_registra_ascolta.py`](../strumenti/demo_registra_ascolta.py), [`strumenti/prova_ciclo_midi.py`](../strumenti/prova_ciclo_midi.py), [`dashboard/prototipi/prova_registra.py`](../dashboard/prototipi/prova_registra.py).

## Schermate di prova (dashboard)

- [`dashboard/collaudo/`](../dashboard/collaudo/): sette immagini degli stati della schermata (attesa, caricamento, pronto, errore, riavvio).
- [`dashboard/prototipi/`](../dashboard/prototipi/): prototipi di caratteri e di Registra/Ascolta, con le immagini.

## Strumenti

- [`strumenti/md2pdf.py`](../strumenti/md2pdf.py): crea i PDF di [`docs/organista/`](organista/) da Markdown.
- [`strumenti/organo-audit.awk`](../strumenti/organo-audit.awk): analisi dei file dell'organo, usata per [audit_registri_2026-10-24.md](../audit_registri_2026-10-24.md).
- [`strumenti/aggiungi-comandi-servizio.awk`](../strumenti/aggiungi-comandi-servizio.awk) e [`strumenti/aggiungi-invio-midi.awk`](../strumenti/aggiungi-invio-midi.awk): modificano il file `.organ` per aggiungere comandi.

## NetDaC

Lo script di NetDaC e la chiavetta sono descritti in [`config/netdac/README.md`](../config/netdac/README.md).
