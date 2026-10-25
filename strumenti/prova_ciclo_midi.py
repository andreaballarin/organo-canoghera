#!/usr/bin/env python3
# Prove del passo 0 di "Registra e ascolta" (piano_registra_ascolta.md), da lanciare sul PC
# dell'organo con un'istanza di prova di GrandOrgue che ha i canali di servizio:
# 15 = comandi verso GrandOrgue, 16 = annunci di GrandOrgue (strumenti/aggiungi-*.awk).
#   python3 prova_ciclo_midi.py [canali] [ripristino] [sincronia] [registratore_go]   (senza argomenti: tutte)
# Python 3.5 (niente f-string).
# Autore: Andrea Ballarin
import os
import random
import signal
import subprocess
import sys
import time

sys.path.insert(0, "/home/grandorgue/organo")
import midi_file   # noqa: E402
import seq         # noqa: E402

THROUGH = (14, 0)
COMANDI, ANNUNCI = 15, 16
INTERRUTTORI = list(range(1, 59)) + list(range(61, 68)) + list(range(71, 75))   # registri, unioni, tremoli
CASSE = {1: 125, 2: 126}                       # valore di partenza delle casse (raffica iniziale, fase 0)
ATTESA = 3.0                                   # secondi massimi per una conferma


def comando_cassa(annunciato):
    """GrandOrgue annuncia una cassa con il valore ricevuto meno 1 (0 resta 0, misurato il 25/10):
    per ottenere l'annuncio `annunciato` si manda annunciato + 1."""
    return min(annunciato + 1, 127) if annunciato > 0 else 0


class Organo:
    """Porta collegata a Midi Through: manda comandi sul 15 e tiene lo stato dagli annunci del 16."""

    def __init__(self):
        self.p = seq.Porta("prova-registra")
        self.p.collega_da(*THROUGH)
        self.p.collega_verso(*THROUGH)
        self.stato = {}                         # elemento -> valore (interruttori 0/1, casse 0-127)
        self.annunci = []

    def leggi(self, attesa=0.0):
        for t, tipo, ch, a, b, src in self.p.ricevi(attesa):
            if ch != ANNUNCI:
                continue
            chiave = ("cc", a) if tipo == "cc" else ("n", a)
            self.stato[chiave] = b if tipo == "cc" else int(b > 0)
            self.annunci.append((t, chiave, self.stato[chiave]))

    def attendi(self, condizione, attesa=ATTESA):
        fine = time.monotonic() + attesa
        while time.monotonic() < fine:
            self.leggi(0.05)
            if condizione():
                return True
        return False

    def imposta(self, desiderato):
        """Manda lo stato desiderato completo sul canale 15 (idempotente)."""
        for (tipo, n), v in sorted(desiderato.items()):
            if tipo == "n":
                self.p.nota(COMANDI, n, 100 if v else 0)
            else:
                self.p.controller(COMANDI, n, comando_cassa(v))

    def coincide(self, desiderato):
        return all(self.stato.get(k) == v for k, v in desiderato.items())


def tutto_spento():
    d = {("n", n): 0 for n in INTERRUTTORI}
    d.update({("cc", c): v for c, v in CASSE.items()})
    return d


def prova_canali(o):
    """Ogni elemento acceso e spento dal canale 15, con conferma sul 16."""
    mancano, tempi = [], []
    for n in INTERRUTTORI:
        for v in (1, 0):
            o.leggi()
            t0 = time.monotonic()
            o.p.nota(COMANDI, n, 100 if v else 0)
            if o.attendi(lambda: o.stato.get(("n", n)) == v, 1.0):
                tempi.append(time.monotonic() - t0)
            else:
                mancano.append("%d=%d" % (n, v))
    for c, v0 in CASSE.items():
        for v in (40, v0):
            t0 = time.monotonic()
            o.p.controller(COMANDI, c, comando_cassa(v))
            if o.attendi(lambda: o.stato.get(("cc", c)) == v, 1.0):
                tempi.append(time.monotonic() - t0)
            else:
                mancano.append("cassa%d=%d" % (c, v))
    print("canali: %d conferme su %d, senza conferma: %s" % (len(tempi), 2 * (len(INTERRUTTORI) + len(CASSE)),
                                                        ", ".join(mancano) or "nessuno"))
    if tempi:
        print("canali: tempo di conferma medio %.1f ms, massimo %.1f ms" %
              (1000 * sum(tempi) / len(tempi), 1000 * max(tempi)))
    return not mancano


def pistone(o, nota):
    o.p.nota(11, nota, 100)
    o.p.nota(11, nota, 0)
    o.attendi(lambda: False, 0.8)                # lascia arrivare tutti gli annunci


def ripristina(o, desiderato, etichetta):
    t0 = time.monotonic()
    o.imposta(desiderato)
    ok = o.attendi(lambda: o.coincide(desiderato))
    if not ok:                                   # secondo tentativo, come nella procedura di arresto
        o.imposta({k: v for k, v in desiderato.items() if o.stato.get(k) != v})
        ok = o.attendi(lambda: o.coincide(desiderato))
    diversi = [k for k, v in desiderato.items() if o.stato.get(k) != v]
    print("ripristino %s: %s in %.0f ms%s" % (etichetta, "confermato" if ok else "NON confermato",
                                             1000 * (time.monotonic() - t0),
                                             "" if ok else " (diversi: %s)" % diversi))
    return ok


def prova_ripristino(o):
    base = tutto_spento()
    risultati = [ripristina(o, base, "di partenza (tutto spento)")]
    for nota, nome in ((53, "memoria 1"), (55, "memoria 3"), (56, "memoria 4")):
        pistone(o, nota)
        accesi = sorted(n for (t, n), v in o.stato.items() if t == "n" and v)
        print("dopo %s: %d elementi accesi %s" % (nome, len(accesi), accesi))
        risultati.append(ripristina(o, base, "dopo %s" % nome))
    random.seed(25)
    for i in range(3):
        caso = dict(base)
        for n in random.sample(INTERRUTTORI, 20):
            caso[("n", n)] = 1
        caso[("cc", 1)], caso[("cc", 2)] = random.randint(0, 127), random.randint(0, 127)
        risultati.append(ripristina(o, caso, "stato a caso %d (20 elementi)" % (i + 1)))
        pistone(o, 54)                           # una combinazione in mezzo, poi di nuovo
        risultati.append(ripristina(o, caso, "stato a caso %d dopo memoria 2" % (i + 1)))
    risultati.append(ripristina(o, base, "finale (tutto spento)"))
    print("ripristino: %d prove su %d riuscite" % (sum(risultati), len(risultati)))
    return all(risultati)


def prova_sincronia(o, uscita="/tmp/p0/sincronia.mid"):
    """Console simulata e Midi Through registrati insieme: stessi istanti e ordine giusto?"""
    console = seq.Porta("console-simulata")
    console.collega_verso(*THROUGH)            # GrandOrgue riceve da Midi Through, come dalla console
    rec = subprocess.Popen(["arecordmidi", "-p", "%s,14:0" % console.indirizzo, uscita])
    time.sleep(1.0)
    copione = [                                # (pausa prima, canale, nota, velocity)
        (0.0, 7, 60, 90), (0.0, 7, 64, 90), (0.0, 7, 67, 90),     # accordo tenuto sul Great
        (0.5, 4, 77, 127), (0.0, 7, 72, 90),                      # Principal 8 + nota nello stesso istante
        (0.5, 11, 54, 100), (0.0, 11, 54, 0),                     # memoria 2 durante l'accordo
        (0.5, 7, 72, 0), (0.0, 4, 77, 0),
        (0.3, 7, 60, 0), (0.0, 7, 64, 0), (0.0, 7, 67, 0),
        (0.3, 11, 52, 100), (0.0, 11, 52, 0),                     # annulla
    ]
    for pausa, ch, n, v in copione:
        time.sleep(pausa)
        console.nota(ch, n, v)
    time.sleep(1.0)
    rec.send_signal(signal.SIGINT)
    rec.wait(5)
    console.chiudi()
    with open(uscita, "rb") as f:
        tracce = midi_file.leggi(f.read())
    print("sincronia: %d tracce, eventi per traccia %s" % (len(tracce), [len(t) for t in tracce]))
    if len(tracce) < 2:
        print("sincronia: attese 2 tracce (console e Midi Through)")
        return False
    # la traccia della console è quella senza annunci sul canale 16
    t_console = next(t for t in tracce if t and all((e[1][0] & 0x0F) + 1 != ANNUNCI for e in t))
    t_through = next(t for t in tracce if t is not t_console)
    scarti = []
    for sec, b in t_console:
        uguali = [s for s, bb in t_through if bb == b]
        if uguali:
            scarti.append(min(abs(s - sec) for s in uguali))
    print("sincronia: %d eventi della console ritrovati su Midi Through, scarto massimo %.1f ms" %
          (len(scarti), 1000 * max(scarti) if scarti else -1))
    # ordine: l'annuncio di Principal 8 (registro 18) deve seguire il comando della placchetta
    def primo(tr, ch, n, acceso):
        return next((s for s, b in tr if (b[0] & 0x0F) + 1 == ch and b[1] == n and (b[0] & 0xF0 == 0x90)
                     and (b[2] > 0) == acceso), None)
    t_cmd, t_ann = primo(t_console, 4, 77, True), primo(t_through, ANNUNCI, 18, True)
    print("sincronia: placchetta Principal 8 a %.3f s, annuncio a %.3f s" % (t_cmd or -1, t_ann or -1))
    ordine = t_cmd is not None and t_ann is not None and t_ann >= t_cmd
    n_ann = sum(1 for s, b in t_through if (b[0] & 0x0F) + 1 == ANNUNCI)
    print("sincronia: %d annunci registrati; ordine %s" % (n_ann, "giusto" if ordine else "SBAGLIATO"))
    return bool(scarti) and max(scarti) < 0.005 and ordine


def prova_registratore_go(o):
    """Registratore interno di GrandOrgue comandato dal canale 14 (nota 1 = registra, 2 = ferma)."""
    cartella = os.path.expanduser("~/GrandOrgue/MIDI recordings")
    prima = set(os.listdir(cartella)) if os.path.isdir(cartella) else set()
    o.p.nota(14, 1, 100)
    o.p.nota(14, 1, 0)
    time.sleep(0.5)
    pistone(o, 53)
    for n in (60, 64, 67):
        o.p.nota(7, n, 90)
    time.sleep(1.0)
    for n in (60, 64, 67):
        o.p.nota(7, n, 0)
    pistone(o, 52)
    o.p.nota(14, 2, 100)
    o.p.nota(14, 2, 0)
    time.sleep(1.0)
    nuovi = sorted(set(os.listdir(cartella)) - prima) if os.path.isdir(cartella) else []
    print("registratore_go: file nuovi in %s: %s" % (cartella, nuovi or "nessuno"))
    for nome in nuovi:
        with open(os.path.join(cartella, nome), "rb") as f:
            dati = f.read()
        print("registratore_go: %s, %d byte, %d sysex, intestazione %s" %
              (nome, len(dati), dati.count(b"\xf0"), dati[:14].hex()))
    # criterio 2 del piano: nessun comando MIDI per scegliere e riprodurre un file (nel .cmb
    # esistono solo MidiRecorderRecord/RecordRename/Stop), quindi il registratore interno non basta
    print("registratore_go: registra via MIDI %s; riproduzione senza menu: non prevista in 0.3.1" %
          ("si" if nuovi else "NO"))
    return bool(nuovi)


if __name__ == "__main__":
    # "canali" va per prima: alla fine ogni elemento è confermato spento, cioè lo stato è noto
    prove = [("canali", prova_canali), ("ripristino", prova_ripristino),
             ("sincronia", prova_sincronia), ("registratore_go", prova_registratore_go)]
    scelte = sys.argv[1:] or [nome for nome, _ in prove]
    o = Organo()
    tutte = True
    for nome, prova in prove:
        if nome in scelte:
            esito = prova(o)
            o.leggi()
            print("ESITO %s: %s\n" % (nome, "OK" if esito else "NON SUPERATA"), flush=True)
            tutte = tutte and esito
    if o.p.persi:
        print("ATTENZIONE: coda MIDI traboccata %d volte" % o.p.persi)
    sys.exit(0 if tutte else 1)
