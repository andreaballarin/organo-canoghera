# Perché è fatto così: scelte e vincoli

Questa pagina raccoglie le decisioni dell'impianto, con la fonte di ciascuna. Le voci sono quelle che il repository permette di documentare. L'autore non ha ancora scritto le motivazioni delle altre: dove manca, c'è scritto **incompleto**. Non sono state inventate.

Per ogni voce: **verificato** significa che c'è una prova datata nelle fonti citate; **non verificato** significa che è scritto ma non è stato controllato. Gli indirizzi e i valori tecnici sono in [panoramica.md](panoramica.md).

## Il master audio non è su Wi-Fi

- **Contesto**: il suono va dal PC organo a NetDaC sulla rete locale, senza ritrasmissioni (UDP). Un pacchetto perso si sente come un click.
- **Scelta**: collegamento via cavo (da `TODO.md`: il Wi-Fi tra master e PC organo è un rischio).
- **Alternativa scartata**: Wi-Fi tra i due computer.
- **Motivo**: nelle prove del 24/10/2026, a 256 campioni con il master su Wi-Fi, più della metà dei blocchi andava persa; a 1024 circa l'1% (`piano_dashboard.md`, tabella "Vincoli misurati").
- **Conseguenza**: serve un cavo tra i due computer; in `TODO.md` il Wi-Fi è indicato come rischio.
- **Stato**: **verificato** (misure del 24/10/2026). Come sono collegati oggi i due computer in chiesa non è descritto nel repository: **incompleto**.

## Blocchi da 256 campioni

- **Contesto**: la latenza di rete di netone dipende da periodi × campioni / frequenza.
- **Scelta**: 256 campioni a 48 kHz (`jackd -R -d alsa -r 48000 -p 256` su NetDaC).
- **Motivo**: è un vincolo, non una preferenza: GrandOrgue vuole esattamente 256 campioni (`TODO.md`). La latenza di rete scende da circa 107 ms (1024 campioni) a circa 27 ms.
- **Conseguenza**: con 256 campioni il margine contro i blocchi persi è stretto (vedi la voce sul Wi-Fi) e il margine di CPU del PC organo è basso.
- **Stato**: **verificato** nei log del 24/11/2026; la latenza totale (con i buffer di GrandOrgue e della scheda) non è stata misurata: **non verificato**.

## L'audio passa dalla rete con JACK (netone)

- **Contesto**: il PC organo ha solo l'audio integrato e l'HDMI. La scheda audio da 8 uscite sta su NetDaC.
- **Scelta**: JACK sul PC organo con il driver `netone` (slave), e `jack_netsource` su NetDaC (master).
- **Conseguenza**: finché il master non si collega, JACK non ha porte e GrandOrgue non parte; per questo `startup.sh` aspetta il master e mostra lo stato sullo schermo.
- **Stato**: **verificato** a casa il 24/11/2026 con NetDaC vero. Le alternative valutate all'epoca e il motivo per cui si è scelto netone: **incompleto: motivazione da fornire**.

## NetDaC parte da una chiavetta e vive in RAM

- **Contesto**: NetDaC carica il sistema in RAM da una chiavetta USB a ogni avvio.
- **Conseguenza**: i log si perdono a ogni riavvio, quindi il PC organo li copia ogni minuto (`netdac_log.sh`). La chiavetta originale è risultata instabile in lettura (`config/netdac/README.md`) e il repository contiene un'immagine ricostruita.
- **Stato**: le prove sulla chiavetta nuova sono **verificate** solo in parte (24/11/2026); i motivi originali di questa architettura: **incompleto: motivazione da fornire**.

## Da pianificare (non sono scelte già fatte)

- Passare a Xubuntu 24.04 su un SSD, al posto della chiavetta USB e di Xubuntu 16.04 (`TODO.md`).
- Provare GrandOrgue 3.17 su Windows con i campioni dello zip, in vista di quella reinstallazione (`TODO.md`).

## Altre scelte senza motivazione scritta

Le seguenti non hanno motivazione nel repository: **incompleto: motivazione da fornire**.

- Perché si usa un organo composito (`velesovo4`) e non un organo di un solo costruttore.
- Perché nel 2018 i canali 1–6 sono stati portati tutti sulle uscite 3/4: oggi l'organo esce in stereo (`TODO.md`).
- Perché il PC organo è una macchina con chiavetta USB e non un computer con disco.
