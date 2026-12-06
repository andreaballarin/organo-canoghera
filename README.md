# Organo Ca' Noghera: un organo a canne campionato per una chiesa

Configurazione e software dell'impianto dell'organo della chiesa di Santa Caterina a Ca' Noghera: un PC Linux con [GrandOrgue](https://github.com/GrandOrgue/grandorgue) suona un organo campionato, e un secondo computer, **NetDaC**, riceve il suono via rete e lo manda all'amplificatore. Questo repository è la copia dei file di quell'impianto, più le pagine che li spiegano.

```text
console (MIDI) -> PC organo: GrandOrgue + JACK -> rete (UDP) -> NetDaC -> scheda audio -> casse
```

> **Stato.** Funziona in una chiesa. Non è un prodotto: è un solo impianto, descritto così com'è. La procedura di ripristino **non è mai stata provata**. Registra/Ascolta è **in sviluppo**, non ancora installato.

## A chi serve

A un tecnico che ha un impianto simile (GrandOrgue, JACK, un master audio in rete) o a chi cerca idee per costruire un organo per una chiesa. Gli indirizzi e i nomi qui dentro sono quelli di un solo impianto: sostituiscili con i tuoi. Termini come NetDaC, JACK, netone o ODF sono spiegati nel [glossario](docs/panoramica.md#glossario).

## Dove leggere

- [docs/panoramica.md](docs/panoramica.md): hardware, software, indirizzi, glossario.
- [docs/scelte.md](docs/scelte.md): perché è fatto così, e cosa si è scartato.
- [docs/software.md](docs/software.md): schermata di stato, Registra/Ascolta, strumenti.
- [docs/ripristino.md](docs/ripristino.md): come ricostruire l'impianto (non provato).
- [docs/organista/](docs/organista/): guida rapida e manuale per l'organista.
- [NOTICE.md](NOTICE.md): contenuti di terzi e file di cui non si conosce la licenza.

## Contenuto

- `config/`: copie dei file del PC organo, con lo stesso percorso della macchina (`config/etc/...` → `/etc/...`, `config/home/grandorgue/...` → `/home/grandorgue/...`): avvio, impostazioni di GrandOrgue, definizioni degli organi (`.organ`), combinazioni (`.cmb`).
- `config/netdac/`: la chiavetta di avvio di NetDaC (script, configurazione, stato).
- `snapshot/`: output di comandi per le impostazioni che non stanno in un file (rete, pacchetti, hardware).
- `dashboard/`, `strumenti/`: schermate di prova e strumenti di appoggio.
- `audit_*.md`, `piano_*.md`, `TODO.md`: documenti datati, con la storia del lavoro.

## Cosa non c'è

- I campioni audio (circa 10 GB) e la cache di GrandOrgue (circa 6 GB).
- File con possibili segreti: `~/.bash_history`, `/etc/NetworkManager/system-connections/*`.

## Licenza

- **Codice**: [GPL-3.0](LICENSE). Vale per i file che portano l'intestazione "Autore: Andrea Ballarin" (programmi in `config/home/grandorgue/organo/`, `strumenti/`, `dashboard/prototipi/`, `config/netdac/proposta/startup.sh`, `config/usr/local/sbin/ora_da_netdac`).
- **Testi** (questo README, `docs/`, `NOTICE.md`, audit, piani, `TODO.md`): [CC BY-SA 4.0](LICENSE-TESTI).
- **Il resto non è coperto**: i file di terzi o di autore da confermare, i `.organ` e `.cmb`, i file di sistema. Vedi [NOTICE.md](NOTICE.md).

## Contributi

Si possono aprire issue. È un solo impianto, il supporto è come capita e non è promesso. Nelle issue non incollare indirizzi IP o MAC. Gli interventi sull'impianto elettrico sono responsabilità di chi li fa.

## Aggiornare la copia

Ripetere la copia con `pscp` (o `scp`) dagli stessi percorsi e fare il commit: `git diff` mostra cosa è cambiato sul PC organo.
