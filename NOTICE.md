# Avvisi sui contenuti di terzi

Questo repository raccoglie la configurazione e il software di un solo impianto. Non tutto ciò che contiene è stato scritto dall'autore. Qui sotto c'è lo stato di ogni parte. Quando l'origine non è nota, è scritto "da confermare" o "non verificata": non vuol dire che il file sia libero.

Le licenze del repository (codice GPL-3.0 in [LICENSE](LICENSE), testi CC BY-SA 4.0 in [LICENSE-TESTI](LICENSE-TESTI); l'elenco dei file è nel [README](README.md)) valgono solo per ciò che ha scritto l'autore. Non valgono per le parti elencate qui sotto come "di terzi" o "da confermare".

## File dell'organo (`.organ` e `.cmb`)

| File | Stato |
|---|---|
| `config/home/grandorgue/velesovo4.organ` | Origine e licenza **non verificate**. |
| `config/home/grandorgue/pb-original2.organ` | Origine e licenza **non verificate**. Nessun nome di chiesa o costruttore nel file. |
| `config/home/grandorgue/GrandOrgueData/`, `GrandOrgueData.20180118/`, `GrandOrgue/Settings/` (file `.cmb`) | Combinazioni dei registri. Seguono lo stato dei due file `.organ`. |

Secondo [audit_registri_2026-10-24.md](audit_registri_2026-10-24.md), `velesovo4.organ` è un organo composito assemblato con Organ Builder a partire da raccolte commerciali di campioni per Hauptwerk (Sonus Paradisi: Litomyšl e Prague Baroque) e da altre tre non identificate con certezza. L'audit dice che le licenze di quelle raccolte vanno controllate e che non è stato fatto.

**I campioni audio non sono nel repository.** Chi vuole ricostruire il suono deve procurarseli per conto suo, rispettando le licenze dei venditori. Non si deve dare per scontato che i file `.organ` e `.cmb` si possano riusare.

## NetDaC (`config/netdac/`)

| Parte | Stato |
|---|---|
| `chiavetta/startup.sh`, `startup.sh.20180118`, `startup_soar.sh`, `startup_soar2.sh`, `startup_stx2.sh`, `grub/menu.lst` | Autore **da confermare**. Sono i file della chiavetta di NetDaC. Il più recente porta la data del 18/01/2018. |
| `proposta/startup.sh` | Scritto dall'autore del repository (intestazione "Autore: Andrea Ballarin"). |
| `proposta/ssh/` | Chiavi **pubbliche** e impronta dell'host dell'autore. |
| `rootfs/`, `rootfs-elenco-file.txt`, `rootfs-md5.txt` | Configurazione ed elenco dei file del sistema della chiavetta di NetDaC (Buildroot 2016.08 con BusyBox, dropbear, vsftpd, thttpd e Python 2.7). Software di terzi, ciascuno con la sua licenza. |

## Sistema del PC organo (`config/etc/`, `config/home/grandorgue/` e `snapshot/`)

Copie dei file di sistema del PC organo (Xubuntu 16.04), così come sono sul computer. Quelli scritti dall'autore portano l'intestazione "Autore: Andrea Ballarin"; gli altri sono file standard della distribuzione, con le loro licenze.

## Segnalazioni

Se sei titolare dei diritti su uno di questi contenuti e vuoi segnalare qualcosa, apri una issue su GitHub.
