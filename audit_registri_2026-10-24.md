> Documento storico, fermo al 2026-10-24: può essere superato. Per lo stato attuale vedi [README](README.md) e [docs/](docs/).

# Audit registri e suoni — organo GrandOrgue di Santa Caterina, Ca' Noghera

- **Data:** 2026-10-24
- **Fonti:** file dell'organo e impostazioni di GrandOrgue copiati nel repository (`config/home/grandorgue/`), elenco e definizioni dei pacchetti di campioni nello zip di backup (`D:\organo-canoghera-backup\campioni_organo_2026-10-24.zip`).
- **Metodo:** analisi dei file con `strumenti/organo-audit.awk` (rigenerabile, vedi in fondo). Nessuna modifica all'organo.
- **Cosa questo audit non vede:** la console fisica (quante placchette e pulsanti ha e come sono etichettati) e la qualità reale del suono in chiesa. Vedi §8.

---

## 1. In breve

1. All'avvio si carica **velesovo4**: un organo **composito** di **58 registri**, su 3 manuali da 61 tasti più una pedaliera da 32, assemblato con "Organ Builder" a partire da campioni di **almeno tre organi diversi**.
2. I suoni vengono da raccolte **commerciali per Hauptwerk** (Sonus Paradisi: Litomyšl, Prague Baroque) più altre tre non identificate con certezza. Le licenze vanno verificate (§3).
3. **Gli ultimi 5 tasti in alto di ogni manuale (G#6–C7) e gli ultimi 2 della pedaliera (F#4–G4) non suonano**: i campioni coprono solo 56 e 30 note.
4. **14 registri, 2 unioni e 2 tremoli non hanno un comando MIDI**: si attivano solo col mouse sullo schermo o con le combinazioni. C'è inoltre **un conflitto MIDI**: una placchetta comanda due registri.
5. Combinazioni: sono usate **4 memorie del sequencer** (registrazione progressiva da 4 a 14 registri). Con ogni probabilità si richiamano da 4 pistoni, più un pistone "annulla" (GC).

---

## 2. Organi installati

| Organo | File | Impostazioni | Registri | Uso |
|---|---|---|---|---|
| **velesovo4** | `~/velesovo4.organ` | `GrandOrgueData/62384FAC…-0.cmb` (modificato nel 2020) | 58 | **Caricato all'avvio** da `startup.sh` |
| pb-original2 | `~/pb-original2.organ` | `GrandOrgueData/37D0D9F1…-0.cmb` (identico al backup del trasloco 2016) | 64 | Alternativo; **canali MIDI diversi dalla console** (§7) |
| GrandOrgue demo | pacchetto di sistema | — | — | Demo di GrandOrgue, non usato |

Entrambi i file `.organ` portano il commento `Generated using Organ Builder v1.0.2.0` e non hanno nome di chiesa né costruttore.

---

## 3. Da dove vengono i suoni

| Cartella | Raccolta | Fornitore | Identificazione | Usata da velesovo4 | Usata da pb-original2 |
|---|---|---|---|---|---|
| `000322` | **Litomyšl** "24 bit dry" v1.00 | Jiří Žůrek – Sonus Paradisi | file `packageid000322…hauptwerk.xml` | 11 registri (Choir) | 16 registri |
| `000371` | **Prague Baroque** "Core Media" v2.00 | Sonus Paradisi | file di definizione + `prague_baroque.txt` | — | 3 (rumori di meccanica) |
| `000375` | **Prague Baroque** "dry samples" v2.00 | Sonus Paradisi | file di definizione | — | 29 registri |
| `000878` | non identificata: divisioni HW / Positiv / Pedal, nomi tedeschi; probabilmente l'organo di **Velesovo** (Slovenia), dal nome del file | ? | **nessun file di definizione** | 41 registri (Pedal, Great, Swell) + 3 rumori | — |
| `001302` | non identificata: Borst / HW / Ped, nomi **olandesi** | ? | nessun file di definizione | 2 (regal 8', regal 16') | 2 |
| `001303` | non identificata: Pos / Swell / **Chamade** spagnola (trompeta batalla, orlos, trompeta magna) | ? | nessun file di definizione | 4 (Choir) | 14 |

Spazio occupato (`du -sh` sul PC organo): 000322 4,4 GB · 000371 0,6 GB · 000375 3,5 GB · 000878 1,8 GB · 001302 4,3 GB · 001303 4,4 GB. **Le raccolte Prague Baroque (4,1 GB) servono solo a pb-original2.**

> **Licenze (da verificare, non è un parere legale).** Sono raccolte commerciali vendute per Hauptwerk, qui convertite per GrandOrgue con Organ Builder. Conviene recuperare le licenze d'acquisto e controllare che permettano questo uso e questa installazione. Per lo stesso motivo il backup dei campioni (zip su D:) va tenuto privato.

---

## 4. Com'è fatto velesovo4

| Divisione | Tasti | Registri | Provenienza dei suoni | Espressiva | Tremolo |
|---|---|---|---|---|---|
| Pedal | 32 (C2–G4), suonano 30 | 11 + rumore meccanica | 000878 Pedal | no | sì |
| Great | 61 (C2–C7), suonano 56 | 13 + rumore meccanica | 000878 HW | no | sì |
| Swell | 61, suonano 56 | 14 + rumore meccanica | 000878 **Positiv** (il nome "Swell" è di GrandOrgue) | **sì** (cassa "Swell") | sì |
| Choir | 61, suonano 56 | 17 | **misto**: 11 Litomyšl, 2 regal olandesi, 4 da 001303 (chamade e trombe) | **sì** (cassa "Choir") | sì |

- **Unioni:** I/P, II/P, III/P, II/I, III/I, III/II, II/III. Nessuna trasposizione.
- **Tremoli:** 4, uno per somiere, tutti con periodo 180 ms e profondità 15.
- **Casse espressive:** 2, con livello minimo 50% (a cassa chiusa il suono scende a metà, non si spegne).
- **Rumori di meccanica** (`*_suchy_simple_36-96`, registri 39–41): presenti ma **spenti** e assenti dalle combinazioni, quindi di fatto non si sentono mai.
- **Modifiche di intonazione salvate:** solo **1303trumpet8 a +6 dB**. Nessun registro riaccordato. Volume generale dell'organo −20 dB (nel `.cmb`), volume di GrandOrgue −15 dB (in `GrandOrgueConfig`).

### 4.1 Distribuzione sulle 4 uscite audio

Ogni registro ha le canne **distribuite a rotazione sui 4 canali** (`Default audio group`, `CH2`, `CH3`, `CH4`, circa un quarto delle canne ciascuno). Tutti i registri seguono lo stesso schema. È una disposizione **spaziale**, come le canne di un organo vero sparse sul somiere: i 4 canali non corrispondono alle divisioni. Ne derivano due conseguenze:

- con il master in chiesa, i 4 canali dovrebbero andare a 4 diffusori diversi (da verificare sul master, audit §8.8);
- in cuffia o con l'audio di riserva i 4 canali vengono mixati in stereo (1+3 a sinistra, 2+4 a destra), e la spazializzazione si riduce.

---

## 5. Console MIDI (come le placchette e i pulsanti comandano l'organo)

GrandOrgue accetta questi comandi da **qualsiasi dispositivo MIDI** (campo dispositivo vuoto), tranne un'eccezione (§6.3).

| Funzione | Canale MIDI | Messaggio |
|---|---|---|
| Tastiera **Choir** (III) | 1 | note |
| Tastiera **Swell** (II) | 2 | note |
| **Pedaliera** | 5 | note |
| Tastiera **Great** (I) | 7 | note |
| Placchette registri, unioni, tremoli | **4** e **6** | una nota per comando (note 39–99, elenco completo nell'allegato A) |
| Cassa espressiva Swell | 4 | CC1 |
| Cassa espressiva Choir | 1 | CC2 |
| Pistoni combinazioni | **11** | nota 52 = annulla tutto (`SetterGC`); note 53–56 = pulsanti `SetterL0`–`L3`, cioè le prime 4 posizioni del banco corrente: **con il banco iniziale sono le memorie 1–4**. Verificato il 24/10 per la nota 53: richiama la memoria 1 (prova di fase 0 della dashboard) |

Nella configurazione globale di GrandOrgue (`GrandOrgueConfig`, sezioni `[Setter004]`, `[Setter007]`–`[Setter010]`) c'è inoltre una **seconda mappatura dei pistoni**, del 2016: canale 1, note 52–56, solo dal dispositivo `USB MIDI Interface 20:0`. Se quel dispositivo prende un altro numero ALSA smette di funzionare (audit P3); se invece funziona, ogni pistone viene comandato da due mappature.

---

## 6. Problemi e osservazioni

### 6.1 Le note acute non suonano
- **Manuali:** tutti i registri hanno 56 canne (C2–G6) su 61 tasti, quindi **G#6, A6, A#6, B6 e C7 sono muti** su Great, Swell e Choir. L'unica eccezione sono i rumori di meccanica, che però sono spenti.
- **Pedaliera:** 30 canne su 32 tasti, quindi **F#4 e G4 sono muti**.
- **Prova:** nel file `.organ`, `NumberOfLogicalPipes=56` (o 30) per ogni registro, contro `NumberOfAccessibleKeys=61` (o 32) dei manuali.
- **Cosa fare:** i campioni originali coprono probabilmente solo 56 note, quindi non si possono "aggiungere". Si possono però limitare i manuali a 56 tasti in GrandOrgue, oppure accettare la cosa e avvisare l'organista. Da decidere con lui.

### 6.2 Comandi che mancano sulla console
Non hanno un comando MIDI, quindi si attivano solo dallo schermo o con le combinazioni:
- **Great:** Cymbal3x
- **Swell:** Nassat3
- **Choir:** i_konzertflete8, i_engetrompete8, ii_holzkrummhorn8, iii_oboe8, iii_voxhumana8, iii_waldfloete2, iv_trompetareal8, regal8, regal16, 1303voxhumana8 (10 registri su 17)
- **Unioni:** III/P, II/III
- **Tremoli:** Swell, Choir
- (più i 3 rumori di meccanica)

Probabilmente la console fisica ha meno placchette dei registri disponibili. Da verificare alla console.

### 6.3 Conflitto MIDI
- **Canale 4, nota 65** comanda sia **Sesquialtera2x** (da qualsiasi dispositivo) sia **Sesquinta223** (solo da `USB MIDI Interface 24:0`). Se la placchetta è collegata a quell'interfaccia, si inseriscono **due registri insieme**.
- In più, la Sesquinta223 è l'unico comando legato a un dispositivo con numero ALSA, quindi è fragile (audit P3).

### 6.4 Nomi dei registri
Sullo schermo molti registri mostrano il nome della cartella dei campioni (`i_konzertflete8`, `1303trump8`, `ii_akuta`, `violadigamba8`…). Per l'organista sarebbe più chiaro "Konzertflöte 8'", "Trompete 8'" e così via. È una modifica del solo file `.organ` (campo `Name=`).

### 6.5 Coerenza timbrica
Il Choir mescola registri di tre organi diversi (Litomyšl, organo olandese, chamade). Le registrazioni sono tutte "dry", quindi possono convivere. È però la divisione da ascoltare con più attenzione in chiesa per volumi e accordatura reciproca: nessun registro è stato riaccordato (§4).

### 6.6 pb-original2 non è pronto per la console
I manuali sono mappati su altri canali (pedaliera 2, Great 8, Swell 4, Choir 9) e non ci sono combinazioni memorizzate. Caricandolo, le tastiere della console suonerebbero manuali sbagliati o niente. Va riconfigurato, oppure tolto: liberebbe 4,1 GB di Prague Baroque e il relativo carico sulla chiavetta.

---

## 7. Combinazioni memorizzate

Sequencer di velesovo4: **4 memorie usate su 1000**, probabilmente richiamate dai pistoni sul canale 11 (§5).

| Memoria | Registri | Contenuto |
|---|---|---|
| 1 | 4 | Subbas16 (P), Rohrfloet8 (I), Gedackt8 (II), Voix céleste 8 (III) |
| 2 | 8 | + Octavbas8 (P), Principal8 (I), KleinGedackt4 (II), Traversflöte 4 (III) |
| 3 | 12 | + Octav2, Spitzfloet4 (I), Waldfloet2 (II), Aeoline 8 (III), unione I/P |
| 4 | 14 | + Scharf4x (II), Akuta (III), unioni II/I e III/I |

È un **crescendo per gradi** su registri dolci e principali. Nessuna memoria usa ance (trombe, Fagot, Posaun) né misture del Great. Il crescendo automatico di GrandOrgue (`SetterCrescendo`) non è configurato.

---

## 8. Da verificare alla console (non si vede dai file)

1. Quante placchette e pistoni ha la console fisica e con quali etichette: corrispondono ai nomi in §5 e nell'allegato A?
2. Quali comandi passano dalla "USB MIDI Interface" e quali da altre tastiere (masterkey 61): serve a capire il conflitto §6.3 e la fragilità dei numeri ALSA.
3. Se l'organista usa i tasti acuti (§6.1).
4. Ascolto in chiesa: equilibrio fra le divisioni, Choir composito, livello della 1303trumpet8 (+6 dB).
5. Se i 4 canali audio arrivano davvero a 4 diffusori distinti (§4.1).

## 9. Proposte (non applicate)

| # | Cosa | File | Rischio |
|---|---|---|---|
| 1 | Togliere a Sesquinta223 la nota 65 o spostarla su una nota libera | `.cmb` di velesovo4 (o da GrandOrgue: tasto destro sul registro) | Basso |
| 2 | Dare un comando MIDI ai registri senza placchetta più usati, se la console ha pulsanti liberi | `.cmb` | Basso |
| 3 | Rinominare i registri con nomi leggibili | `velesovo4.organ` (`Name=`) | Basso; cambiare il `.organ` cambia l'hash: **verificare che combinazioni e MIDI restino associati** prima di farlo in chiesa |
| 4 | Decidere se limitare i manuali a 56 tasti e la pedaliera a 30 | `velesovo4.organ` | Basso / medio, come sopra |
| 5 | Memorizzare qualche combinazione in più (per esempio un pieno con ance) e/o configurare il crescendo | da GrandOrgue | Nullo |
| 6 | Togliere pb-original2 e le raccolte Prague Baroque, se non servono | file e campioni | Basso (sono nel backup) |
| 7 | Recuperare le licenze delle raccolte Sonus Paradisi e identificare 000878 / 001302 / 001303 | — | — |

---

## Come rigenerare questo audit

```sh
cd config/home/grandorgue
gawk -f ../../../strumenti/organo-audit.awk velesovo4.organ GrandOrgueData/62384FACC7196D338401A42279A95811EBE7B845-0.cmb
```

---

## Allegato A — Disposizione completa di velesovo4 (generata)

### Tastiere

| Manuale | Nome | Estensione | Registri | Unioni | Comando MIDI |
|---|---|---|---|---|---|
| 0 | Pedal | 32 tasti, C2–G4 | 12 | 3 | ch 5 (tasti) |
| 1 | Great | 61 tasti, C2–C7 | 14 | 2 | ch 7 (tasti) |
| 2 | Swell | 61 tasti, C2–C7 | 15 | 1 | ch 2 (tasti) |
| 3 | Choir | 61 tasti, C2–C7 | 17 | 1 | ch 1 (tasti) |

### Pedal (manuale 0)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 1 | Bourdon32 | 30 | 000878 pedal/Bourdon32 | Pedal, Tremulant Pedal | ch 6 nota 64 | CH2:8, CH3:7, CH4:7, Default audio group:8 | — |
| 2 | Clarin4 | 30 | 000878 pedal/Clarin4 | Pedal, Tremulant Pedal | ch 6 nota 74 | CH2:8, CH3:8, CH4:7, Default audio group:7 | — |
| 3 | Gedacktbas8 | 30 | 000878 pedal/Gedacktbas8 | Pedal, Tremulant Pedal | ch 6 nota 68 | CH2:7, CH3:8, CH4:8, Default audio group:7 | — |
| 4 | Mixtur | 30 | 000878 pedal/Mixtur | Pedal, Tremulant Pedal | ch 6 nota 71 | CH2:7, CH3:7, CH4:8, Default audio group:8 | — |
| 5 | Nachthorn2 | 30 | 000878 pedal/Nachthorn2 | Pedal, Tremulant Pedal | ch 6 nota 70 | CH2:8, CH3:7, CH4:7, Default audio group:8 | — |
| 6 | Octavbas4 | 30 | 000878 pedal/Octavbas4 | Pedal, Tremulant Pedal | ch 6 nota 69 | CH2:8, CH3:8, CH4:7, Default audio group:7 | — |
| 7 | Octavbas8 | 30 | 000878 pedal/Octavbas8 | Pedal, Tremulant Pedal | ch 4 nota 85 | CH2:7, CH3:8, CH4:8, Default audio group:7 | — |
| 8 | Posaun16 | 30 | 000878 pedal/Posaun16 | Pedal, Tremulant Pedal | ch 4 nota 84 | CH2:7, CH3:7, CH4:8, Default audio group:8 | — |
| 9 | Subbas16 | 30 | 000878 pedal/Subbas16 | Pedal, Tremulant Pedal | ch 4 nota 87 | CH2:8, CH3:7, CH4:7, Default audio group:8 | — |
| 10 | Trompet8 | 30 | 000878 pedal/Trompet8 | Pedal, Tremulant Pedal | ch 6 nota 73 | CH2:8, CH3:8, CH4:7, Default audio group:7 | — |
| 11 | Violon16 | 30 | 000878 pedal/Violon16 | Pedal, Tremulant Pedal | ch 4 nota 86 | CH2:7, CH3:8, CH4:8, Default audio group:7 | — |
| 39 | ped_suchy_simple_36-96 | 61 | 000878 ped_suchy_simple_36-96 | Pedal, Tremulant Pedal | — | CH2:15, CH3:16, CH4:15, Default audio group:15 | — |

### Great (manuale 1)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 12 | Bourdon16 | 56 | 000878 HW/Bourdon16 | Great, Tremulant Great | ch 4 nota 76 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 13 | Cymbal3x | 56 | 000878 HW/Cymbal3x | Great, Tremulant Great | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 14 | Fagot16 | 56 | 000878 HW/Fagot16 | Great, Tremulant Great | ch 4 nota 83 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 15 | Gemshorn8 | 56 | 000878 HW/Gemshorn8 | Great, Tremulant Great | ch 6 nota 39 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 16 | Mixtur4x | 56 | 000878 HW/Mixtur4x | Great, Tremulant Great | ch 6 nota 44 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 17 | Octav2 | 56 | 000878 HW/Octav2 | Great, Tremulant Great | ch 4 nota 81 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 18 | Principal8 | 56 | 000878 HW/Principal8 | Great, Tremulant Great | ch 4 nota 77 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 19 | Octav4 | 56 | 000878 HW/Octav4 | Great, Tremulant Great | ch 4 nota 79 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 20 | Rohrfloet8 | 56 | 000878 HW/Rohrfloet8 | Great, Tremulant Great | ch 4 nota 78 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 21 | Sesquialtera2x | 56 | 000878 HW/Sesquialtera2x | Great, Tremulant Great | ch 4 nota 65 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 22 | Sesquinta223 | 56 | 000878 HW/Sesquinta223 | Great, Tremulant Great | ch 4 nota 65 [USB MIDI Interface 24:0] | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 23 | Spitzfloet4 | 56 | 000878 HW/Spitzfloet4 | Great, Tremulant Great | ch 4 nota 80 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 24 | Trompeta8 | 56 | 000878 HW/Trompeta8 | Great, Tremulant Great | ch 4 nota 67 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 40 | kl1_suchy_simple_36-96 | 61 | 000878 kl1_suchy_simple_36-96 | Great, Tremulant Great | — | CH2:15, CH3:15, CH4:16, Default audio group:15 | — |

### Swell (manuale 2)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 25 | Gedackt8 | 56 | 000878 positiv/Gedackt8 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 92 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 26 | KleinGedackt4 | 56 | 000878 positiv/KleinGedackt4 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 90 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 27 | Nassat3 | 56 | 000878 positiv/Nassat3 | Swell, espr. Swell, Tremulant Swell | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 28 | Octav2 | 56 | 000878 positiv/Octav2 | Swell, espr. Swell, Tremulant Swell | ch 6 nota 57 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 29 | Octav4 | 56 | 000878 positiv/Octav4 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 91 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 30 | Principal8 | 56 | 000878 positiv/Principal8 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 93 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 31 | Quinta112 | 56 | 000878 positiv/Quinta112 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 73 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 32 | Quintadena8 | 56 | 000878 positiv/Quintadena8 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 70 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 33 | Salicional4 | 56 | 000878 positiv/Salicional4 | Swell, espr. Swell, Tremulant Swell | ch 6 nota 55 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 34 | Scharf4x | 56 | 000878 positiv/Scharf4x | Swell, espr. Swell, Tremulant Swell | ch 4 nota 88 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 35 | Tertia135 | 56 | 000878 positiv/Tertia135 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 72 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 36 | VoxHumana8 | 56 | 000878 positiv/VoxHumana8 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 74 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 37 | Waldfloet2 | 56 | 000878 positiv/Waldfloet2 | Swell, espr. Swell, Tremulant Swell | ch 4 nota 89 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 38 | violadigamba8 | 56 | 000878 positiv/violadigamba8 | Swell, espr. Swell, Tremulant Swell | ch 6 nota 52 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 41 | kl2_suchy_simple_36-96 | 61 | 000878 kl2_suchy_simple_36-96 | Swell, espr. Swell, Tremulant Swell | — | CH2:15, CH3:15, CH4:15, Default audio group:16 | — |

### Choir (manuale 3)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 42 | i_konzertflete8 | 56 | 000322 i_konzertflete8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 43 | i_traversflete4 | 56 | 000322 i_traversflete4 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 97 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 44 | i_engetrompete8 | 56 | 000322 i_engetrompete8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 45 | ii_akuta | 56 | 000322 ii_akuta | Choir, espr. Choir, Tremulant Choir | ch 4 nota 96 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 46 | ii_holzkrummhorn8 | 56 | 000322 ii_holzkrummhorn8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 47 | iii_aeoline8 | 56 | 000322 iii_aeoline8 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 99 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 48 | iii_oboe8 | 56 | 000322 iii_oboe8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 49 | iii_voixceleste8 | 44 | 000322 iii_voixceleste8 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 98 | CH2:11, CH3:11, CH4:11, Default audio group:11 | — |
| 50 | iii_voxhumana8 | 56 | 000322 iii_voxhumana8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 51 | iii_waldfloete2 | 56 | 000322 iii_waldfloete2 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 52 | iv_trompetareal8 | 56 | 000322 iv_trompetareal8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 53 | regal8 | 56 | 001302 BorstDry/regal8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 54 | regal16 | 56 | 001302 BorstDry/regal16 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 55 | orlos8 | 56 | 001303 ChamDry/orlos8 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 95 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 56 | 1303trumpet8 | 56 | 001303 swellDry/trumpet8 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 94 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 57 | 1303voxhumana8 | 56 | 001303 swellDry/voxhumana8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 58 | 1303trump8 | 56 | 001303 PosDry/trump8 | Choir, espr. Choir, Tremulant Choir | ch 4 nota 71 | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |

### Unioni

| Unione | Da → a | Trasposizione | MIDI |
|---|---|---|---|
| I/P | Pedal → Great | — | ch 4 nota 69 |
| II/P | Pedal → Swell | — | ch 4 nota 68 |
| III/P | Pedal → Choir | — | — |
| II/I | Great → Swell | — | ch 4 nota 66 |
| III/I | Great → Choir | — | ch 4 nota 82 |
| III/II | Swell → Choir | — | ch 4 nota 75 |
| II/III | Choir → Swell | — | — |

### Tremoli

| Tremolo | Periodo (ms) | Profondità | MIDI |
|---|---|---|---|
| Tremulant Pedal | 180 | 15 | ch 6 nota 75 |
| Tremulant Great | 180 | 15 | ch 4 nota 64 |
| Tremulant Swell | 180 | 15 | — |
| Tremulant Choir | 180 | 15 | — |

### Casse espressive

| Cassa | Livello minimo | Posizione salvata (0–127) | MIDI |
|---|---|---|---|
| Swell | 50% | 125 | ch 4 CC1 |
| Choir | 50% | 126 | ch 1 CC2 |

### Somieri

| Gruppo | Espressione / tremolo | Uscita audio impostata |
|---|---|---|
| Pedal | Pedal, Tremulant Pedal | predefinita |
| Great | Great, Tremulant Great | predefinita |
| Swell | Swell, espr. Swell, Tremulant Swell | predefinita |
| Choir | Choir, espr. Choir, Tremulant Choir | predefinita |

### Combinazioni memorizzate (sequencer)

- **Memoria 1** (4 registri): Subbas16 (Pedal), Rohrfloet8 (Great), Gedackt8 (Swell), iii_voixceleste8 (Choir)
- **Memoria 2** (8 registri): Octavbas8 (Pedal), Subbas16 (Pedal), Principal8 (Great), Rohrfloet8 (Great), Gedackt8 (Swell), KleinGedackt4 (Swell), i_traversflete4 (Choir), iii_voixceleste8 (Choir)
- **Memoria 3** (12 registri): Octavbas8 (Pedal), Subbas16 (Pedal), Octav2 (Great), Principal8 (Great), Rohrfloet8 (Great), Spitzfloet4 (Great), Gedackt8 (Swell), KleinGedackt4 (Swell), Waldfloet2 (Swell), i_traversflete4 (Choir), iii_aeoline8 (Choir), iii_voixceleste8 (Choir), unione I/P
- **Memoria 4** (14 registri): Octavbas8 (Pedal), Subbas16 (Pedal), Octav2 (Great), Principal8 (Great), Rohrfloet8 (Great), Spitzfloet4 (Great), Gedackt8 (Swell), KleinGedackt4 (Swell), Scharf4x (Swell), Waldfloet2 (Swell), i_traversflete4 (Choir), ii_akuta (Choir), iii_aeoline8 (Choir), iii_voixceleste8 (Choir), unione I/P, unione II/I, unione III/I

### Pulsanti del setter con comando MIDI

- SetterGC: ch 11 nota 52
- SetterL0: ch 11 nota 53
- SetterL1: ch 11 nota 54
- SetterL2: ch 11 nota 55
- SetterL3: ch 11 nota 56

## Allegato B — Disposizione di pb-original2 (generata)

### Tastiere

| Manuale | Nome | Estensione | Registri | Unioni | Comando MIDI |
|---|---|---|---|---|---|
| 0 | Pedal | 32 tasti, C2–G4 | 8 | 3 | ch 2 (tasti) |
| 1 | Great | 61 tasti, C2–C7 | 15 | 2 | ch 8 (tasti) |
| 2 | Swell | 61 tasti, C2–C7 | 9 | 1 | ch 4 (tasti) |
| 3 | Choir | 61 tasti, C2–C7 | 32 | 1 | ch 9 (tasti) |

### Pedal (manuale 0)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 1 | Subbass gedackt 16 | 22 | 000375 pedal/Gedackt16 | Pedal, Tremulant Pedal | ch 3 nota 60 | CH2:6, CH3:5, CH4:5, Default audio group:6 | gain 9dB  |
| 2 | Subbass offen 16 | 22 | 000375 pedal/subbasOffen16 | Pedal, Tremulant Pedal | ch 3 nota 61 | CH2:6, CH3:6, CH4:5, Default audio group:5 | gain 1.4dB  |
| 3 | Octavbass 8 | 22 | 000375 pedal/Octavbas8 | Pedal, Tremulant Pedal | ch 3 nota 62 | CH2:5, CH3:6, CH4:6, Default audio group:5 | gain 1.1dB  |
| 4 | Superoctavbass 4 | 22 | 000375 pedal/Superoctavbas4 | Pedal, Tremulant Pedal | ch 3 nota 64 | CH2:5, CH3:5, CH4:6, Default audio group:6 | gain 1.1dB  |
| 5 | Quintbass 6 | 22 | 000375 pedal/Quintbas6 | Pedal, Tremulant Pedal | ch 3 nota 63 | CH2:6, CH3:5, CH4:5, Default audio group:6 | gain 6dB  |
| 6 | Mixtur 4 fach | 22 | 000375 pedal/Mixtur3x | Pedal, Tremulant Pedal | ch 3 nota 65 | CH2:6, CH3:6, CH4:5, Default audio group:5 | gain 1.2dB  |
| 7 | Fagott 16 | 22 | 000375 pedal/schnarrbas8 | Pedal, Tremulant Pedal | — | CH2:5, CH3:6, CH4:6, Default audio group:5 | gain 9dB  |
| 30 | ped_suchy_simple_36-96 (inserito all'avvio) | 32 | 000371 ped_suchy_simple_36-96 | Pedal, Tremulant Pedal | — | CH2:8, CH3:8, CH4:8, Default audio group:8 | gain -6dB  |

### Great (manuale 1)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 8 | Bordunflauta 16 | 49 | 000375 hw/Bordun16 | Great, Tremulant Great | ch 3 nota 36 | CH2:12, CH3:12, CH4:12, Default audio group:13 | gain 9dB  |
| 9 | Principal 8 | 49 | 000375 hw/Principal8 | Great, Tremulant Great | ch 3 nota 37 | CH2:13, CH3:12, CH4:12, Default audio group:12 | — |
| 10 | Flauta dulcis 8 | 49 | 000375 hw/flautaDulcis8 | Great, Tremulant Great | ch 3 nota 41 | CH2:12, CH3:13, CH4:12, Default audio group:12 | — |
| 11 | Quintatone 8 | 49 | 000375 hw/Quintatone8 | Great, Tremulant Great | ch 3 nota 38 | CH2:12, CH3:12, CH4:13, Default audio group:12 | — |
| 12 | Salicional 8 | 49 | 000375 hw/Salicional8 | Great, Tremulant Great | ch 3 nota 39 | CH2:12, CH3:12, CH4:12, Default audio group:13 | — |
| 13 | Copula major 8 | 49 | 000375 hw/Copula8 | Great, Tremulant Great | ch 3 nota 40 | CH2:13, CH3:12, CH4:12, Default audio group:12 | — |
| 14 | Copula minor 4 | 49 | 000375 hw/Copula4 | Great, Tremulant Great | ch 3 nota 43 | CH2:12, CH3:13, CH4:12, Default audio group:12 | — |
| 15 | Octava 4 | 49 | 000375 hw/Octava4 | Great, Tremulant Great | ch 3 nota 42 | CH2:12, CH3:12, CH4:13, Default audio group:12 | — |
| 16 | Quinta major 3 | 49 | 000375 hw/Quintamajor | Great, Tremulant Great | ch 3 nota 44 | CH2:12, CH3:12, CH4:12, Default audio group:13 | — |
| 17 | Superoctava 2 | 49 | 000375 hw/Superoctava2 | Great, Tremulant Great | ch 3 nota 46 | CH2:13, CH3:12, CH4:12, Default audio group:12 | — |
| 18 | Quinta minor 11/2 | 49 | 000375 hw/Quintaminor | Great, Tremulant Great | ch 3 nota 45 | CH2:12, CH3:13, CH4:12, Default audio group:12 | — |
| 19 | Sedecima 1 | 49 | 000375 hw/Sedecima1 | Great, Tremulant Great | ch 3 nota 47 | CH2:12, CH3:12, CH4:13, Default audio group:12 | — |
| 20 | Mixtura 6 fach | 49 | 000375 hw/Mixtur6x | Great, Tremulant Great | ch 3 nota 48 | CH2:12, CH3:12, CH4:12, Default audio group:13 | — |
| 21 | Cembalo 4 fach | 49 | 000375 hw/Cembalo | Great, Tremulant Great | ch 3 nota 49 | CH2:13, CH3:12, CH4:12, Default audio group:12 | — |
| 31 | kl1_suchy_simple_36-96 (inserito all'avvio) | 61 | 000371 kl1_suchy_simple_36-96 | Great, Tremulant Great | — | CH2:15, CH3:15, CH4:15, Default audio group:16 | gain -6dB  |

### Swell (manuale 2)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 22 | Copula major 8 | 49 | 000375 positiv/Copulamajor8 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 51 | CH2:12, CH3:12, CH4:12, Default audio group:13 | gain 2dB  |
| 23 | Principal 4 | 49 | 000375 positiv/Principal4 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 52 | CH2:13, CH3:12, CH4:12, Default audio group:12 | gain 2dB  |
| 24 | Flauta amabilis 4 | 49 | 000375 positiv/flautaamabilis4 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 53 | CH2:12, CH3:13, CH4:12, Default audio group:12 | gain 2dB  |
| 25 | Octava 2 | 49 | 000375 positiv/Octava2 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 54 | CH2:12, CH3:12, CH4:13, Default audio group:12 | gain 2dB  |
| 26 | Quinta 11/2 | 49 | 000375 positiv/Quinta113 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 55 | CH2:12, CH3:12, CH4:12, Default audio group:13 | gain 2dB  |
| 27 | Mixtura 3 fach | 49 | 000375 positiv/Mixtur4x | Swell, espr. Swell, Tremulant Swell | ch 3 nota 57 | CH2:13, CH3:12, CH4:12, Default audio group:12 | gain 2dB  |
| 28 | Rauschquint 2 fach | 49 | 000375 positiv/Rauschquinta2x | Swell, espr. Swell, Tremulant Swell | ch 3 nota 58 | CH2:12, CH3:13, CH4:12, Default audio group:12 | gain 2dB  |
| 29 | Quintadecima1 | 49 | 000375 positiv/Quintadecima1 | Swell, espr. Swell, Tremulant Swell | ch 3 nota 56 | CH2:12, CH3:12, CH4:13, Default audio group:12 | gain 2dB  |
| 32 | kl2_sucky_simple_36-96 (inserito all'avvio) | 61 | 000371 kl2_sucky_simple_36-96 | Swell, espr. Swell, Tremulant Swell | — | CH2:16, CH3:15, CH4:15, Default audio group:15 | gain -6dB  |

### Choir (manuale 3)

| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |
|---|---|---|---|---|---|---|---|
| 33 | i_engetrompete8 | 56 | 000322 i_engetrompete8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 34 | i_konzertflete8 | 56 | 000322 i_konzertflete8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 70 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 35 | i_traversflete4 | 56 | 000322 i_traversflete4 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 71 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 36 | i_gemshorn8 | 56 | 000322 i_gemshorn8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 37 | ii_akuta | 56 | 000322 ii_akuta | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 38 | ii_holzkrummhorn8 | 56 | 000322 ii_holzkrummhorn8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 39 | iii_aeoline8 | 56 | 000322 iii_aeoline8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 80 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 40 | ii_salicional8 | 56 | 000322 ii_salicional8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 41 | iii_contrasalicional16 | 56 | 000322 iii_contrasalicional16 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 42 | iii_gemshorn4 | 56 | 000322 iii_gemshorn4 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 43 | iii_oboe8 | 56 | 000322 iii_oboe8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 9dB  |
| 44 | iii_voixceleste8 | 44 | 000322 iii_voixceleste8 | Choir, espr. Choir, Tremulant Choir | — | CH2:11, CH3:11, CH4:11, Default audio group:11 | — |
| 45 | iii_voxhumana8 | 56 | 000322 iii_voxhumana8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 68 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 46 | iii_waldfloete2 | 56 | 000322 iii_waldfloete2 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 72 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 47 | iv_grandcornet8 | 56 | 000322 iv_grandcornet8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 48 | iv_trompetareal8 | 56 | 000322 iv_trompetareal8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 49 | R3-orlos8 | 56 | 001303 ChamDry/orlos8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 67 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 50 | R3-krumhorn8 | 56 | 001303 PosDry/krumhorn8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 51 | R3-trump8 | 56 | 001303 PosDry/trump8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 52 | R3-waudflaut2 | 56 | 001303 PosDry/waudflaut2 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 75 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 53 | R3-trumpet8 | 56 | 001303 swellDry/trumpet8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 79 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 9dB  |
| 54 | R3-voxhumana8 | 56 | 001303 swellDry/voxhumana8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 69 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 55 | R3-clairon4 | 56 | 001303 swellDry/clairon4 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 56 | R3-roerfl4 | 56 | 001303 PosDry/roerfl4 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 74 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 3dB  |
| 57 | R3-bombard16 | 56 | 001303 swellDry/bombard16 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 58 | R3-baarpijp8 | 56 | 001303 swellDry/baarpijp8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 59 | R3-clarin2 | 25 | 001303 ChamDry/clarin2 | Choir, espr. Choir, Tremulant Choir | — | CH2:6, CH3:7, CH4:6, Default audio group:6 | — |
| 60 | R3-tr_brilante8 | 56 | 001303 ChamDry/tr_brilante8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 61 | R3-tr_batalla8 | 56 | 001303 ChamDry/tr_batalla8 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 9dB  |
| 62 | R3-fuerte4 | 56 | 001303 ChamDry/fuerte4 | Choir, espr. Choir, Tremulant Choir | — | CH2:14, CH3:14, CH4:14, Default audio group:14 | — |
| 63 | R2-openfluit8 | 56 | 001302 HWDry/openfluit8 | Choir, espr. Choir, Tremulant Choir | ch 3 nota 73 | CH2:14, CH3:14, CH4:14, Default audio group:14 | gain 6dB  |
| 64 | R2-crumhorn8 | 56 | 001302 BorstDry/crumhorn8 | Choir, espr. Choir, Tremulant Choir | — | CH2:15, CH3:14, CH4:14, Default audio group:13 | gain 9dB  |

### Unioni

| Unione | Da → a | Trasposizione | MIDI |
|---|---|---|---|
| I/P | Pedal → Great | — | ch 3 nota 76 |
| II/P | Pedal → Swell | — | ch 3 nota 77 |
| III/P | Pedal → Choir | — | — |
| II/I | Great → Swell | — | ch 3 nota 78 |
| III/I | Great → Choir | — | — |
| III/II | Swell → Choir | — | — |
| II/III | Choir → Swell | — | — |

### Tremoli

| Tremolo | Periodo (ms) | Profondità | MIDI |
|---|---|---|---|
| Tremulant Pedal | 180 | 15 | ch 3 nota 66 |
| Tremulant Great | 180 | 15 | ch 3 nota 50 |
| Tremulant Swell | 180 | 15 | ch 3 nota 59 |
| Tremulant Choir | 180 | 15 | ch 3 nota 81 |

### Casse espressive

| Cassa | Livello minimo | Posizione salvata (0–127) | MIDI |
|---|---|---|---|
| Swell | 50% | 126 | ch 1 CC1 |
| Choir | 50% | 126 | ch 1 CC2 |

### Somieri

| Gruppo | Espressione / tremolo | Uscita audio impostata |
|---|---|---|
| Pedal | Pedal, Tremulant Pedal | predefinita |
| Great | Great, Tremulant Great | predefinita |
| Swell | Swell, espr. Swell, Tremulant Swell | predefinita |
| Choir | Choir, espr. Choir, Tremulant Choir | predefinita |

### Combinazioni memorizzate (sequencer)


### Pulsanti del setter con comando MIDI

Nessuno.
