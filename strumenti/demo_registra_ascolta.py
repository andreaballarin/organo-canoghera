#!/usr/bin/env python3
# Sessione dimostrativa di "Registra e ascolta" (prototipo del motore, piano_registra_ascolta.md):
# avvia l'istanza di prova di GrandOrgue, simula un'esecuzione alla console con cambi di
# registrazione registrandola con arecordmidi, ne ricava un brano (stato iniziale + note della
# console + annunci del canale 16 riscritti come comandi sul 15), cambia registrazione,
# riproduce il brano e ripristina la registrazione di prima verificando le conferme.
# Da lanciare sul PC dell'organo con JACK già avviato. Python 3.5.
# Autore: Andrea Ballarin
import os
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, "/home/grandorgue/organo")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midi_file   # noqa: E402
import seq         # noqa: E402
from prova_ciclo_midi import ANNUNCI, COMANDI, THROUGH, Organo, comando_cassa, pistone   # noqa: E402

DIR = "/tmp/p0"
GREZZO, BRANO = DIR + "/demo-grezzo.mid", DIR + "/demo-brano.mid"
NOTE_CONSOLE = (1, 2, 5, 7)                 # Choir, Swell, pedale, Great
ELEMENTI = 69 + 2                           # interruttori + casse annunciati nella raffica iniziale


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def esecuzione(console):
    """Circa 15 s: melodia sullo Swell, accordi sul Great, pedale; registrazione che cambia."""
    battuta = 0.75
    accordi = [  # (Great, melodia Swell, pedale)
        ([57, 60, 65], 69, 41), ([57, 62, 65], 74, 38), ([58, 62, 65], 70, 46), ([55, 60, 64], 72, 48),
        ([57, 60, 65], 72, 41), ([57, 60, 64], 72, 45), ([58, 62, 65], 70, 46), ([58, 60, 64], 70, 48),
        ([57, 62, 65], 69, 38), ([58, 62, 65], 70, 46), ([58, 60, 64], 67, 48), ([57, 60, 65], 69, 41),
    ]
    console.nota(11, 53, 100); console.nota(11, 53, 0)          # combinazione 1
    console.controller(4, 1, 40)                                 # cassa dello Swell semichiusa
    time.sleep(0.6)
    for i, (great, melodia, pedale) in enumerate(accordi):
        if i == 4:
            console.nota(4, 77, 127)                             # placchetta Principal 8
        if i == 8:
            console.nota(11, 55, 100); console.nota(11, 55, 0)  # combinazione 3
        note = [(7, n) for n in great] + [(2, melodia), (5, pedale)]
        for ch, n in note:
            console.nota(ch, n, 90)
        durata = battuta * (4 if i == len(accordi) - 1 else 1)
        if i >= 8:                                               # crescendo della cassa nell'ultima frase
            for k in range(6):
                console.controller(4, 1, min(126, 40 + (i - 8) * 22 + k * 4))
                time.sleep(durata / 6)
        else:
            time.sleep(durata)
        for ch, n in note:
            console.nota(ch, n, 0)
    time.sleep(1.5)                                              # coda del riverbero


def ricava_brano(stato_iniziale):
    with open(GREZZO, "rb") as f:
        tracce = midi_file.leggi(f.read())
    canale = lambda b: (b[0] & 0x0F) + 1
    t_console = next(t for t in tracce if t and all(canale(b) != ANNUNCI for s, b in t))
    t_through = next(t for t in tracce if t is not t_console)
    eventi = []                                  # (secondi, priorità, byte): a parità di istante prima i registri
    for s, b in t_console:
        if b[0] & 0xF0 in (0x80, 0x90) and canale(b) in NOTE_CONSOLE:
            eventi.append((s, 1, b))
    for s, b in t_through:
        if canale(b) != ANNUNCI:
            continue
        if b[0] & 0xF0 == 0x90 or b[0] & 0xF0 == 0x80:
            acceso = b[0] & 0xF0 == 0x90 and b[2] > 0
            eventi.append((s, 0, bytes([0x90 | (COMANDI - 1), b[1], 100 if acceso else 0])))
        elif b[0] & 0xF0 == 0xB0:
            eventi.append((s, 0, bytes([0xB0 | (COMANDI - 1), b[1], comando_cassa(b[2])])))
    eventi.sort(key=lambda e: (e[0], e[1]))
    inizio = max(0.0, min(e[0] for e in eventi if e[1] == 1) - 0.4)   # via il silenzio iniziale
    brano = []
    for (tipo, n), v in sorted(stato_iniziale.items()):                # stato completo in testa
        if tipo == "n":
            brano.append((0.0, bytes([0x90 | (COMANDI - 1), n, 100 if v else 0])))
        else:
            brano.append((0.0, bytes([0xB0 | (COMANDI - 1), n, comando_cassa(v)])))
    for s, _, b in eventi:
        brano.append((max(s - inizio, 0.0) + 0.2, b))
    # verifica: ogni nota accesa ha il suo rilascio
    aperte = {}
    for s, b in brano:
        if b[0] & 0xF0 in (0x80, 0x90) and canale(b) in NOTE_CONSOLE:
            k = (canale(b), b[1])
            aperte[k] = aperte.get(k, 0) + (1 if b[0] & 0xF0 == 0x90 and b[2] > 0 else -1)
    appese = [k for k, v in aperte.items() if v != 0]
    with open(BRANO, "wb") as f:
        f.write(midi_file.scrivi(brano))
    n_note = sum(1 for s, b in brano if canale(b) in NOTE_CONSOLE)
    n_reg = sum(1 for s, b in brano if canale(b) == COMANDI and s > 0)
    log("brano: %.1f s, %d eventi di nota, %d cambi di registro/cassa, stato iniziale di %d elementi, note appese: %s"
        % (brano[-1][0], n_note, n_reg, len(stato_iniziale), appese or "nessuna"))
    return not appese


def arresta(o, desiderato):
    """Procedura di arresto unica: rilascio di tutte le note, stato desiderato, conferma."""
    for ch in NOTE_CONSOLE:
        for n in range(36, 97):
            o.p.nota(ch, n, 0)
    t0 = time.monotonic()
    o.imposta(desiderato)
    ok = o.attendi(lambda: o.coincide(desiderato))
    if not ok:
        o.imposta({k: v for k, v in desiderato.items() if o.stato.get(k) != v})
        ok = o.attendi(lambda: o.coincide(desiderato))
    log("ripristino della registrazione di prima: %s in %.0f ms" %
        ("CONFERMATO" if ok else "NON confermato", 1000 * (time.monotonic() - t0)))
    return ok


def cambi(annunci, da, a):
    return [(k[1] if k[0] == "n" else "cassa%d" % k[1], v) for t, k, v in annunci if da <= t <= a]


def main():
    o = Organo()                                  # in ascolto prima del caricamento: serve la raffica iniziale
    log("avvio di GrandOrgue (istanza di prova)")
    go = subprocess.Popen(["GrandOrgue", "--instance=fase0", "/home/grandorgue/velesovo4.organ"],
                          stdout=open(DIR + "/demo-go.log", "w"), stderr=subprocess.STDOUT,
                          cwd=os.path.expanduser("~"), start_new_session=True)
    fine = time.monotonic() + 300
    while len(o.stato) < ELEMENTI and time.monotonic() < fine:
        o.leggi(0.5)
    if len(o.stato) < ELEMENTI:
        log("raffica iniziale incompleta (%d elementi): stato non noto, mi fermo" % len(o.stato))
        return 1
    log("stato dei registri noto: %d elementi" % len(o.stato))
    import intro                                  # stessi criteri di "pronto" dello splash
    intro.attendi_pronto()
    for i in range(4):
        subprocess.call(["jack_connect", "GrandOrgue:outport %d" % i, "system:playback_%d" % (i + 1)],
                        stderr=subprocess.DEVNULL)
    time.sleep(2)

    # 1. esecuzione dal vivo, registrata
    console = seq.Porta("console-simulata")
    console.collega_verso(*THROUGH)
    o.leggi()
    iniziale = dict(o.stato)
    rec = subprocess.Popen(["arecordmidi", "-p", "%s,%d:%d" % ((console.indirizzo,) + THROUGH), GREZZO])
    time.sleep(0.5)
    log(">>> ESECUZIONE DAL VIVO (registrata)")
    t_vivo = time.monotonic()
    esegue = threading.Thread(target=esecuzione, args=(console,))
    esegue.start()
    while esegue.is_alive():                      # le conferme si leggono mentre arrivano
        o.leggi(0.05)
    o.leggi(0.2)
    t_vivo_fine = time.monotonic()
    rec.send_signal(signal.SIGINT)
    rec.wait(5)
    console.chiudi()
    if not ricava_brano(iniziale):
        return 1

    # 2. registrazione diversa, quella "dell'organista" da ritrovare alla fine
    pistone(o, 52)
    pistone(o, 56)                                # combinazione 4
    o.p.controller(COMANDI, 1, comando_cassa(100))
    o.attendi(lambda: False, 0.5)
    prima = dict(o.stato)
    accesi = sorted(n for (t, n), v in prima.items() if t == "n" and v)
    log("registrazione prima dell'ascolto: combinazione 4, %d elementi accesi, cassa Swell %d" %
        (len(accesi), prima[("cc", 1)]))
    time.sleep(3)

    # 3. riproduzione e arresto con ripristino
    log(">>> RIPRODUZIONE del brano registrato")
    t_rip = time.monotonic()
    play = subprocess.Popen(["aplaymidi", "-p", "%d:%d" % THROUGH, BRANO])
    while play.poll() is None:
        o.leggi(0.05)
    o.leggi(0.2)
    t_rip_fine = time.monotonic()
    log("fine del brano")
    ok = arresta(o, prima)

    # 4. confronto dei cambi di registrazione: dal vivo e in riproduzione devono essere gli stessi
    vivo = cambi(o.annunci, t_vivo, t_vivo_fine)
    ripr = [c for c in cambi(o.annunci, t_rip, t_rip_fine)]
    # in riproduzione il brano prima rimette lo stato iniziale: si confrontano i cambi dopo quel punto
    coda = ripr[len(ripr) - len(vivo):] if len(ripr) >= len(vivo) else ripr
    log("cambi dal vivo: %d, in riproduzione (dopo lo stato iniziale): %d, uguali: %s" %
        (len(vivo), len(coda), "SI" if coda == vivo else "NO"))
    if coda != vivo:
        log("dal vivo: %s" % vivo)
        log("riprodotti: %s" % coda)
    if o.p.persi:
        log("ATTENZIONE: coda MIDI traboccata %d volte" % o.p.persi)
    log("demo %s" % ("riuscita" if ok and coda == vivo else "con differenze"))
    return 0 if ok and coda == vivo else 1


if __name__ == "__main__":
    sys.exit(main())
