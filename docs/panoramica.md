# Panoramica dell'impianto

Questa pagina descrive l'impianto dell'organo di Santa Caterina a Ca' Noghera e contiene i valori (indirizzi, versioni, hardware) a cui rimandano le altre pagine. I valori reali stanno anche in `config/`, in `snapshot/` e nel codice: sono copie del PC organo e non vengono modificate. Gli indirizzi e i nomi sono **valori di un solo impianto**, da sostituire con i propri.

Stato: l'impianto funziona in una chiesa. Non è un prodotto. La procedura di ripristino non è stata provata (vedi [ripristino.md](ripristino.md)).

## La catena del suono

```text
 console dell'organo        PC organo "studio"                     rete locale       NetDaC (master audio)
 (tastiere, placchette, ->  GrandOrgue suona i campioni  -> JACK  ──────────────►  jackd + jack_netsource  ->  scheda audio  ->  amplificatore e casse
  pedaliera: MIDI)          (4 canali)                      (netone)  UDP, 48 kHz     (8 canali)                 Asus Xonar STX II + H6
      │                         ▲
      └── MIDI via USB ─────────┘      schermata di stato sul monitor del PC organo
```

- **Console MIDI**: le tastiere, le placchette dei registri e i pistoni mandano comandi MIDI al PC organo. Secondo l'audit il collegamento è via USB, ma non è stato verificato.
- **PC organo ("studio")**: esegue GrandOrgue, che trasforma i comandi MIDI in suono usando i campioni. Il suono esce su JACK, il sistema audio di Linux.
- **JACK con il driver netone**: il PC organo è lo *slave*; è il master a iniziare il collegamento e a dare il tempo. Il suono viaggia sulla rete locale, senza scheda audio sul PC organo.
- **NetDaC**: il computer dell'impianto audio ("master"). Riceve i canali e li manda alle uscite della scheda audio, che porta il suono all'amplificatore e alle casse.

## Hardware e software

| Cosa | Valore | Fonte |
|---|---|---|
| PC organo | host `studio`, AMD Athlon 5350 (4 core), 7,4 GB di RAM, nessuno swap | `snapshot/system.txt` |
| Disco del PC organo | chiavetta USB SanDisk Ultra Fit da 58 GB (USB 2.0), btrfs con `@` e `@home` | `snapshot/system.txt`, audit §C4 |
| Sistema del PC organo | Xubuntu 16.04 (Xenial), kernel 4.4.0-21 | `snapshot/system.txt` |
| GrandOrgue | 0.3.1.2217, da un repository personale su OBS | audit §P2 |
| Indirizzo del PC organo in chiesa | 10.0.0.101 (statico) | `TODO.md` (verificato il 24/11/2026 su "Wired connection 1") |
| Indirizzo di NetDaC | 10.0.0.100 (statico) | `config/netdac/README.md` |
| NetDaC: sistema | Buildroot 2016.08, kernel 4.6.7-rt11, tutto in RAM, avvio da chiavetta USB | `config/netdac/README.md` |
| NetDaC: audio | Asus Xonar STX II + H6 (8 uscite), JACK 1.9.10, `jackd -R -d alsa -r 48000 -p 256` e `jack_netsource -H 10.0.0.101 -i 8 -n 2` | `config/netdac/README.md` |
| Organo caricato | `velesovo4.organ`: composito, 58 registri, 3 manuali da 61 tasti, pedaliera da 32 | `audit_registri_2026-10-24.md` |
| Console (modello, interfaccia MIDI) | da compilare (nella configurazione compaiono "masterkey 61" e "USB MIDI Interface") | `audit_organo_2026-10-24.md` §P3 |
| Amplificatore e casse | da compilare | non nel repository |

Nota: `TODO.md` dice ancora che il modello della scheda audio manca. È superato: il modello è stato letto su NetDaC il 24/11/2026.

## Latenza

La latenza di rete di netone è: periodi × campioni per periodo / frequenza. Con i valori predefiniti, 5 × 1024 / 48 000 s è circa **107 ms**. Con blocchi da 256 campioni, 5 × 256 / 48 000 s è circa **27 ms** (`audit_organo_2026-10-24.md` §8.3, `TODO.md`). Si aggiungono i buffer di GrandOrgue e della scheda audio.

## Glossario

- **GrandOrgue**: programma che suona organi a canne campionati.
- **Campioni**: registrazioni audio di ogni canna. Occupano circa 10 GB e non sono nel repository.
- **`.organ`, ODF**: file di definizione dell'organo per GrandOrgue (registri, tastiere, quali campioni usare). ODF è la sigla inglese.
- **`.cmb`**: file delle combinazioni, cioè le memorie dei registri.
- **JACK, `jackd`**: sistema audio di Linux che collega programmi e schede.
- **netone, netjack1, netjack2**: driver e protocolli di JACK per mandare l'audio su una rete. `netone` è il driver usato sul PC organo; `jack_netsource` su NetDaC è il suo corrispondente per il protocollo `netjack1` (`config/netdac/README.md`). `netjack2` è un protocollo diverso, provato solo il 24/10/2026 con GrandOrgue come slave (`TODO.md`); non è quello in uso.
- **xrun**: un blocco audio perso o in ritardo, che si sente come un click o un buco.
- **NetDaC**: il computer dell'impianto audio, il master.
- **Console**: la parte con tastiere e comandi che l'organista suona.
- **Pistoni GC**: pistoni delle combinazioni; il pistone "GC" (`SetterGC` nel file `.organ`) annulla tutti i registri inseriti (`audit_registri_2026-10-24.md`).
- **Casse espressive**: pedali che aprono e chiudono le persiane delle casse e variano il volume.
- **Schermata di stato**: pannello a schermo intero sul PC organo; vedi [software.md](software.md).
- **Registra/Ascolta**: funzione per registrare e riascoltare un brano suonato; **in sviluppo**, non ancora installata.
- **Dashboard**: lo stesso materiale visto come prototipi e schermate di prova in `dashboard/`.
