#!/usr/bin/env python3
# Mini intro all'avvio: appena l'organo è pronto richiama la combinazione 1
# (la più dolce), suona una breve cadenza e annulla i registri, così l'organista
# trova l'organo come prima. Manda i comandi a GrandOrgue sulla porta MIDI
# interna "Midi Through", come farebbe la console.
# Lanciato da startup.sh solo al primo avvio (non dopo un crash).
# Python 3.5 (niente f-string).
import os
import struct
import subprocess
import sys
import time

from splash import (FINESTRA_CARICAMENTO, FINESTRE_ERRORE, STABILE, STATO, caricamento,
                    finestre_grandorgue, log, pid_grandorgue, porte_jack)

PORTA = "14:0"          # Midi Through: GrandOrgue la ascolta (GrandOrgueConfig, [MIDIIn])
ATTESA_MAX = 600        # secondi: se l'organo non è pronto entro questo tempo, niente intro
RITARDO = 1.0           # secondi dopo "pronto", mentre lo splash mostra ORGANO PRONTO

# Canali MIDI della console (audit registri §5), contati da 1
GREAT, PEDALE, PISTONI = 7, 5, 11
ANNULLA, MEMORIA_1 = 52, 53

# Cadenza in Fa maggiore, circa 10 secondi: (durata in secondi, note del Great, nota del pedale)
CADENZA = [
    (1.4, [57, 60, 65, 69], 41),     # Fa
    (1.4, [57, 62, 65, 69], 38),     # Re minore
    (1.4, [58, 62, 65, 70], 46),     # Si bemolle
    (1.4, [58, 62, 67, 70], 43),     # Sol minore
    (1.4, [58, 60, 64, 67], 48),     # Do settima
    (3.0, [57, 60, 65, 69], 41),     # Fa
]


def eventi():
    """Elenco di (secondi, byte MIDI)."""
    def nota(t, canale, n, on):
        return (t, bytes([0x90 | (canale - 1), n, 100 if on else 0]))

    ev = [nota(0.0, PISTONI, MEMORIA_1, True), nota(0.1, PISTONI, MEMORIA_1, False)]
    t = 0.6
    for durata, accordo, pedale in CADENZA:
        for n in accordo:
            ev += [nota(t, GREAT, n, True), nota(t + durata - 0.05, GREAT, n, False)]
        ev += [nota(t, PEDALE, pedale, True), nota(t + durata - 0.05, PEDALE, pedale, False)]
        t += durata
    t += 1.5                                     # lascia finire il riverbero dei campioni
    ev += [nota(t, PISTONI, ANNULLA, True), nota(t + 0.1, PISTONI, ANNULLA, False)]
    return sorted(ev, key=lambda e: e[0])


def file_midi(ev):
    """File MIDI standard (formato 0): 480 tick per semiminima a 120 bpm = 960 tick al secondo."""
    def vlq(n):
        out = [n & 0x7F]
        n >>= 7
        while n:
            out.insert(0, (n & 0x7F) | 0x80)
            n >>= 7
        return bytes(out)

    traccia, prima = b"", 0
    for t, dati in ev:
        tick = int(round(t * 960))
        traccia += vlq(tick - prima) + dati
        prima = tick
    traccia += b"\x00\xff\x2f\x00"
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) +
            b"MTrk" + struct.pack(">I", len(traccia)) + traccia)


def attendi_pronto():
    """True quando l'organo è pronto e stabile, False se compare un errore o passa troppo tempo."""
    inizio, ok_da = time.time(), None
    while time.time() - inizio < ATTESA_MAX:
        porte = porte_jack() or []
        go = pid_grandorgue()
        titoli = finestre_grandorgue()
        if any(ti in FINESTRE_ERRORE for ti in titoli):
            log("intro: finestra di errore, niente intro")
            return False
        pronto = (go and any(p.startswith("GrandOrgue:") for p in porte)
                  and caricamento(go) is None and FINESTRA_CARICAMENTO not in titoli)
        if not pronto:
            ok_da = None
        elif ok_da is None:
            ok_da = time.time()
        elif time.time() - ok_da >= STABILE:
            return True
        time.sleep(1)
    log("intro: organo non pronto dopo %d s, niente intro" % ATTESA_MAX)
    return False


if __name__ == "__main__":
    if not attendi_pronto():
        sys.exit(0)
    time.sleep(RITARDO)
    percorso = os.path.join(os.path.dirname(STATO), "intro.mid")
    with open(percorso, "wb") as f:
        f.write(file_midi(eventi()))
    log("intro: suono")
    subprocess.call(["aplaymidi", "-p", PORTA, percorso])
    log("intro: finita")
