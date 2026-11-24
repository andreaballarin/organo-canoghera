#!/usr/bin/env python3
# "Registra e ascolta": il motore (piano_registra_ascolta.md, passi 2-3).
#
#   brani.py registra          registra finché non riceve "ferma" (SIGTERM), poi salva il brano
#   brani.py ascolta N         riproduce il brano N, poi rimette i registri di prima e li verifica
#   brani.py ferma             ferma registrazione o riproduzione; se il processo non c'è più, ripara
#   brani.py azzera            esce dallo stato ERRORE (dopo che l'organista ha sistemato i registri)
#   brani.py ripara            controlli alla riapertura della schermata e all'avvio dell'organo
#
# Registra e ascolta sono processi a sé, lanciati in una sessione propria: se la schermata si chiude
# continuano. Lo stato sta in RAM ($XDG_RUNTIME_DIR/organo/registratore, JSON) e la schermata lo legge.
# Ogni passaggio si chiude solo quando GrandOrgue conferma sul canale 16 (letto da registri.py):
# "comando inviato" non vuol dire "fatto". I registri si comandano sul canale 15 (comandi aggiunti
# al .cmb da strumenti/aggiungi-comandi-servizio.awk), sempre via Midi Through, come farebbe la console.
# Python 3.5 (niente f-string).
# Autore: Andrea Ballarin
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import midi_file    # noqa: E402
import registri     # noqa: E402
import seq          # noqa: E402

THROUGH = (14, 0)
COMANDI, ANNUNCI = 15, 16
NOTE_CONSOLE = (1, 2, 5, 7)             # canali dei tasti: III, II, PEDALE, I
CARTELLA = os.path.join(QUI, "brani")   # sulla chiavetta: si scrive una volta, alla fine
RAM = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "organo")
STATO = os.path.join(RAM, "registratore")
LOCK = os.path.join(RAM, "brani.lock")
REGISTRI = os.path.join(RAM, "registri")
DURATA_MAX = 2 * 3600
SPAZIO_MIN = 50 * 2 ** 20
ATTESA_CONFERMA = 3.0
# I momenti della celebrazione (decisi il 25/10): nome e colore. Si cambiano solo qui.
CATEGORIE = (("Ingresso", (0.35, 0.65, 0.95)), ("Offertorio", (0.95, 0.75, 0.15)),
             ("Comunione", (0.20, 0.72, 0.35)), ("Meditazione", (0.62, 0.45, 0.90)),
             ("Uscita", (0.95, 0.50, 0.25)), ("Esequie", (0.60, 0.62, 0.65)))
# Solo per le prove senza console: porte "client:porta" che contano come console
PROVA = [tuple(int(x) for x in p.split(":")) for p in os.environ.get("ORGANO_CONSOLE_PROVA", "").split(",") if p]

_fermati = False


def adesso():
    with open("/proc/uptime") as f:
        return float(f.read().split()[0])


def log(msg):
    print(time.strftime("%F %T"), "brani:", msg, flush=True)


# --- Stato in RAM -------------------------------------------------------------
def leggi_stato():
    try:
        with open(STATO) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"stato": "fermo"}


def scrivi_stato(**kv):
    os.makedirs(RAM, exist_ok=True)
    kv["agg"] = adesso()
    with open(STATO + ".tmp", "w") as f:
        json.dump(kv, f)
    os.replace(STATO + ".tmp", STATO)
    log("stato: %s%s" % (kv.get("stato"), (" · " + kv["messaggio"]) if kv.get("messaggio") else ""))


def vivo(pid, parola):
    """Il processo esiste ed è proprio quello (riga di comando), non un PID riusato."""
    try:
        with open("/proc/%d/cmdline" % int(pid), "rb") as f:
            return parola.encode() in f.read()
    except (OSError, ValueError, TypeError):
        return False


# --- Registri: stato da registri.py, comandi sul canale 15 ----------------------
def registri_ora():
    """(noto, pid di GrandOrgue, {chiave: valore}) dall'ascoltatore."""
    try:
        with open(REGISTRI) as f:
            r = dict(x.rstrip("\n").split("=", 1) for x in f if "=" in x)
    except OSError:
        return False, None, {}
    el = {k: int(v) for k, v in r.items() if k[:1] in "SUTE" and k[1:].isdigit()}
    return r.get("noto") == "1", r.get("grandorgue") or None, el


def comando_cassa(annunciato):
    """GrandOrgue annuncia una cassa con il valore ricevuto meno 1 (0 resta 0, misurato il 25/10)."""
    return min(annunciato + 1, 127) if annunciato > 0 else 0


def comandi(stato):
    """Messaggi MIDI sul canale 15 che rimettono lo stato {chiave: valore}."""
    out = []
    for k, v in sorted(stato.items()):
        n = int(k[1:])
        if k[0] == "E":
            out.append(bytes([0xB0 | (COMANDI - 1), n, comando_cassa(v)]))
        else:
            nota = n + {"S": 0, "U": 60, "T": 70}[k[0]]
            out.append(bytes([0x90 | (COMANDI - 1), nota, 100 if v else 0]))
    return out


def manda(porta, messaggi):
    for b in messaggi:
        if b[0] & 0xF0 == 0xB0:
            porta.controller((b[0] & 0x0F) + 1, b[1], b[2])
        else:
            porta.nota((b[0] & 0x0F) + 1, b[1], b[2])


def porte_console():
    return sorted(registri.porte_console() | set(PROVA))


def arresto(desiderato, porta, figlio=None, rilascia=None):
    """Procedura di arresto: una sola, idempotente. Restituisce gli elementi non confermati.
    rilascia: note (canale, nota) da rilasciare; None = tutte (36-96 sui canali dei tasti)."""
    if figlio and vivo(figlio, "aplaymidi"):                       # 1. ferma la riproduzione
        os.kill(int(figlio), signal.SIGTERM)
        time.sleep(0.05)
    if rilascia is None:                                           # 2. rilascio delle note
        rilascia = [(ch, n) for ch in NOTE_CONSOLE for n in range(36, 97)]
    for ch, n in rilascia:
        porta.nota(ch, n, 0)
    diversi = list(desiderato)
    for tentativo in (1, 2):                                       # 3-4. stato desiderato e conferma
        manda(porta, comandi({k: desiderato[k] for k in diversi}))
        fine = time.monotonic() + ATTESA_CONFERMA
        while time.monotonic() < fine:
            time.sleep(0.05)
            noto, _, el = registri_ora()
            diversi = [k for k, v in desiderato.items() if el.get(k) != v]
            if noto and not diversi:
                break
        if not diversi:
            break
        log("ripristino, tentativo %d: %d elementi non confermati" % (tentativo, len(diversi)))
    return diversi


# --- Brani sulla chiavetta ------------------------------------------------------
def elenco():
    """Brani, i più recenti prima: dict con numero, titolo, categoria, data, durata."""
    out = []
    try:
        nomi = os.listdir(CARTELLA)
    except OSError:
        return out
    for f in nomi:
        if f.endswith(".json"):
            try:
                with open(os.path.join(CARTELLA, f), encoding="utf-8") as g:
                    d = json.load(g)
                if os.path.exists(os.path.join(CARTELLA, "%d.mid" % d["numero"])):
                    out.append(d)
            except (OSError, ValueError, KeyError):
                pass
    return sorted(out, key=lambda d: -d["numero"])


def _salva_info(d):
    p = os.path.join(CARTELLA, "%d.json" % d["numero"])
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def info(numero):
    with open(os.path.join(CARTELLA, "%d.json" % numero), encoding="utf-8") as f:
        return json.load(f)


def rinomina(numero, titolo):
    d = info(numero)
    d["titolo"] = titolo.strip() or d["titolo"]
    _salva_info(d)


def cambia_categoria(numero, categoria):
    d = info(numero)
    d["categoria"] = categoria          # None = "da ordinare"
    _salva_info(d)


def elimina(numero):
    for est in (".json", ".mid"):
        try:
            os.remove(os.path.join(CARTELLA, "%d%s" % (numero, est)))
        except OSError:
            pass
    log("eliminato il brano %d" % numero)


def prossimo_numero():
    numeri = [int(f.split(".")[0]) for f in os.listdir(CARTELLA) if f.split(".")[0].isdigit()]
    return max(numeri, default=0) + 1


def finalizza(grezzo, iniziale, numero):
    """Dal file grezzo di arecordmidi al brano: stato iniziale in testa, note della console,
    annunci del canale 16 riscritti come comandi sul 15, silenzio iniziale tolto. Verificato."""
    with open(grezzo, "rb") as f:
        tracce = midi_file.leggi(f.read())
    canale = lambda b: (b[0] & 0x0F) + 1
    # la traccia di Midi Through è quella con gli annunci; le note si prendono solo dalle altre (la console):
    # su Midi Through possono passare anche note che non sono dell'organista (l'intro)
    through = max(tracce, key=lambda tr: sum(1 for _, b in tr if canale(b) == ANNUNCI)) if tracce else []
    eventi = []                 # (secondi, priorità, byte): a parità di istante prima i registri
    for traccia in tracce:
        for s, b in traccia:
            tipo = b[0] & 0xF0
            if traccia is through:
                if canale(b) != ANNUNCI:
                    continue
                if tipo in (0x80, 0x90):
                    acceso = tipo == 0x90 and b[2] > 0
                    eventi.append((s, 0, bytes([0x90 | (COMANDI - 1), b[1], 100 if acceso else 0])))
                elif tipo == 0xB0:
                    eventi.append((s, 0, bytes([0xB0 | (COMANDI - 1), b[1], comando_cassa(b[2])])))
            elif tipo in (0x80, 0x90) and canale(b) in NOTE_CONSOLE:
                # le placchette e i pistoni (4, 6, 11) non si salvano: il loro effetto è negli annunci
                eventi.append((s, 1, bytes([0x90 | (b[0] & 0x0F), b[1], b[2] if tipo == 0x90 else 0])))
    note = [e for e in eventi if e[1] == 1]
    if not note:
        return None, "nessuna nota registrata"
    eventi.sort(key=lambda e: (e[0], e[1]))
    accese = sorted(e[0] for e in note if e[2][2] > 0)
    if not accese:
        return None, "nessuna nota registrata"
    inizio = max(0.0, accese[0] - 0.4)      # via il silenzio iniziale, misurato dalla prima nota suonata
    brano = [(0.0, b) for b in comandi(iniziale)]
    premute = {}
    for s, _, b in eventi:
        t = max(s - inizio, 0.0) + 0.2
        if b[0] & 0xF0 == 0x90 and canale(b) in NOTE_CONSOLE:
            k = (canale(b), b[1])
            if b[2] == 0 and not premute.get(k):
                continue        # rilascio di un tasto premuto prima di "Registra": niente da rilasciare
            premute[k] = premute.get(k, 0) + (1 if b[2] > 0 else -1)
        brano.append((t, b))
    fine = brano[-1][0]
    for (ch, n), v in sorted(premute.items()):      # registrazione fermata a tasto premuto: si rilascia
        for _ in range(max(v, 0)):
            brano.append((fine + 0.1, bytes([0x90 | (ch - 1), n, 0])))
    dati = midi_file.scrivi(brano)
    # verifica: si rilegge il file scritto; ogni accensione ha il suo rilascio, durata coerente
    riletto = [e for tr in midi_file.leggi(dati) for e in tr]
    aperte = {}
    for s, b in riletto:
        if b[0] & 0xF0 in (0x80, 0x90) and canale(b) in NOTE_CONSOLE:
            k = (canale(b), b[1])
            aperte[k] = aperte.get(k, 0) + (1 if b[0] & 0xF0 == 0x90 and b[2] > 0 else -1)
    durata = max(s for s, _ in riletto)
    if any(aperte.values()) or abs(durata - brano[-1][0]) > 0.05:
        return None, "file non valido (note senza rilascio o durata diversa)"
    p = os.path.join(CARTELLA, "%d.mid" % numero)
    with open(p + ".tmp", "wb") as f:
        f.write(dati)
        f.flush()
        os.fsync(f.fileno())
    os.replace(p + ".tmp", p)
    d = {"numero": numero, "titolo": "Registrazione %d" % numero, "categoria": None,
         "data": time.strftime("%Y-%m-%d %H:%M"), "durata": round(durata, 1)}
    _salva_info(d)
    log("brano %d salvato: %.1f s, %d note, %d cambi di registro" % (
        numero, durata, len(note) // 2, sum(1 for e in eventi if e[1] == 0)))
    return d, None


# --- Comandi --------------------------------------------------------------------
def _basta(*_):
    global _fermati
    _fermati = True


def _prendi_lock():
    os.makedirs(RAM, exist_ok=True)
    f = open(LOCK, "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return f


def _puo_partire():
    s = leggi_stato()
    if s.get("stato") == "errore":
        return "prima sistema i registri (stato di errore)"
    if s.get("stato") not in ("fermo", None):
        return "c'è già un'azione in corso"
    noto, go, _ = registri_ora()
    if not noto or not go:
        return "attendi il caricamento dell'organo"
    return None


def cmd_registra():
    lock = _prendi_lock()
    motivo = "c'è già un'azione in corso" if lock is None else _puo_partire()
    os.makedirs(CARTELLA, exist_ok=True)
    if not motivo and shutil.disk_usage(CARTELLA).free < SPAZIO_MIN:
        motivo = "spazio esaurito sulla chiavetta"
    if motivo:
        log("registrazione rifiutata: " + motivo)
        return 1
    _, go, iniziale = registri_ora()
    numero = prossimo_numero()
    grezzo = os.path.join(RAM, "grezzo-%d.mid" % numero)
    porte = ",".join("%d:%d" % p for p in porte_console() + [THROUGH])
    rec = subprocess.Popen(["arecordmidi", "-p", porte, grezzo], stderr=subprocess.DEVNULL)
    t0 = adesso()
    scrivi_stato(stato="registra", pid=os.getpid(), figlio=rec.pid, numero=numero, grezzo=grezzo,
                 inizio=t0, go=go, iniziale=iniziale)
    motivo = "ferma"
    while not _fermati:
        time.sleep(0.1)
        if rec.poll() is not None:
            motivo = "il registratore si è fermato"
            break
        if registri_ora()[1] != go:
            motivo = "l'organo si è riavviato"
            break
        if adesso() - t0 > DURATA_MAX:
            motivo = "durata massima raggiunta"
            break
    if rec.poll() is None:
        rec.send_signal(signal.SIGINT)      # arecordmidi scrive il file e chiude
        try:
            rec.wait(5)
        except subprocess.TimeoutExpired:
            rec.kill()
    scrivi_stato(stato="finalizza", pid=os.getpid(), numero=numero, inizio=t0)
    try:
        d, errore = finalizza(grezzo, iniziale, numero)
    except (OSError, ValueError, IndexError) as e:
        d, errore = None, "file non leggibile (%s)" % e
    if d:
        os.remove(grezzo)
        scrivi_stato(stato="fermo", messaggio="salvato: %s (%s)" % (d["titolo"], motivo), ultimo=numero)
    else:
        if errore == "nessuna nota registrata":
            os.remove(grezzo)
        scrivi_stato(stato="fermo", messaggio="non salvato: %s" % errore)
    return 0


def cmd_ascolta(numero):
    lock = _prendi_lock()
    motivo = "c'è già un'azione in corso" if lock is None else _puo_partire()
    mid = os.path.join(CARTELLA, "%d.mid" % numero)
    if not motivo and not os.path.exists(mid):
        motivo = "brano %d non trovato" % numero
    if motivo:
        log("riproduzione rifiutata: " + motivo)
        return 1
    d = info(numero)
    _, go, desiderato = registri_ora()            # la registrazione dell'organista, da rimettere alla fine
    porta = seq.Porta("organo-brani")
    porta.collega_verso(*THROUGH)
    ascolto = seq.Porta("organo-brani-console", solo_ricezione=True)
    console = porte_console()
    for c in console:
        try:
            ascolto.collega_da(*c)
        except OSError:
            pass
    with open(mid, "rb") as f:                  # note del brano, per sapere quali sono accese in ogni istante
        note_brano = sorted((s, (b[0] & 0x0F) + 1, b[1], b[0] & 0xF0 == 0x90 and b[2] > 0)
                            for tr in midi_file.leggi(f.read()) for s, b in tr
                            if b[0] & 0xF0 in (0x80, 0x90) and (b[0] & 0x0F) + 1 in NOTE_CONSOLE)

    def accese_nel_brano(fino):
        n = {}
        for s, ch, nota, on in note_brano:
            if s > fino:
                break
            n[(ch, nota)] = n.get((ch, nota), 0) + (1 if on else -1)
        return {k for k, v in n.items() if v > 0}

    play = subprocess.Popen(["aplaymidi", "-p", "%d:%d" % THROUGH, mid], stderr=subprocess.DEVNULL)
    t0 = adesso()
    scrivi_stato(stato="ascolta", pid=os.getpid(), figlio=play.pid, numero=numero, titolo=d["titolo"],
                 durata=d["durata"], inizio=t0, go=go, desiderato=desiderato)
    motivo, rilascia = "brano finito", None
    while True:
        eventi = ascolto.ricevi(0.05)
        if any(not (tipo == "nota" and v == 0) for _, tipo, _, _, v, _ in eventi):
            # qualcuno ha toccato la console: si ferma subito e l'organo torna all'organista.
            # Un cambio di registri fatto dalla console è una sua scelta e vince sullo stato di prima.
            prima = registri_ora()[2]
            if play.poll() is None:
                play.terminate()
            # si rilasciano solo le note del brano: un rilascio su un tasto che l'organista tiene premuto
            # arriverebbe a GrandOrgue sulla stessa tastiera e gli toglierebbe la nota
            dell_organista = {(ch, n) for _, tipo, ch, n, v, _ in eventi if tipo == "nota" and v > 0}
            rilascia = sorted(accese_nel_brano(adesso() - t0 + 0.2) - dell_organista)
            for ch, n in rilascia:
                porta.nota(ch, n, 0)
            scrivi_stato(stato="ripristino", pid=os.getpid(), figlio=play.pid, numero=numero, titolo=d["titolo"],
                         go=go, desiderato=desiderato)
            time.sleep(0.6)                         # i cambi di registro fatti dalla console arrivano ora
            dopo = registri_ora()[2]
            cambiati = {k: v for k, v in dopo.items() if prima.get(k) != v}
            if any(tipo != "nota" or ch not in NOTE_CONSOLE for _, tipo, ch, _, _, _ in eventi):
                desiderato.update(cambiati)
            motivo = "console suonata"
            break
        if play.poll() is not None:
            break
        if _fermati:
            motivo = "fermato"
            break
        if registri_ora()[1] != go:
            motivo = "l'organo si è riavviato"
            break
    scrivi_stato(stato="ripristino", pid=os.getpid(), figlio=play.pid, numero=numero, titolo=d["titolo"],
                 go=go, desiderato=desiderato)
    return _chiudi_ripristino(desiderato, porta, play.pid, go, motivo, rilascia)


def _chiudi_ripristino(desiderato, porta, figlio, go, motivo, rilascia=None):
    diversi = arresto(desiderato, porta, figlio, rilascia)
    noto, go_ora, _ = registri_ora()
    if go_ora != go:                # GrandOrgue ripartito: ricarica da solo il suo stato
        scrivi_stato(stato="fermo", messaggio="ascolto interrotto: l'organo si è riavviato")
    elif diversi:
        scrivi_stato(stato="errore", go=go, non_confermati=len(diversi),
                     messaggio="registri non tornati come prima (%s)" % motivo)
    else:
        scrivi_stato(stato="fermo", messaggio="%s, registri di prima confermati" % motivo)
    return 0


def cmd_ferma():
    s = leggi_stato()
    st, pid = s.get("stato"), s.get("pid")
    if st in ("fermo", "errore", None):
        return 0
    if pid and vivo(pid, "brani.py"):
        os.kill(int(pid), signal.SIGTERM)
        fine = time.monotonic() + 15
        while time.monotonic() < fine and leggi_stato().get("stato") not in ("fermo", "errore"):
            time.sleep(0.1)
        return 0
    # il processo non c'è più: si fa qui quello che avrebbe fatto lui
    log("ferma: il processo %s non c'è più, riparo (%s)" % (pid, st))
    lock = _prendi_lock()
    if st in ("registra", "finalizza"):
        if s.get("figlio") and vivo(s["figlio"], "arecordmidi"):
            os.kill(int(s["figlio"]), signal.SIGINT)
            time.sleep(1)
        try:
            d, errore = finalizza(s["grezzo"], s["iniziale"], s["numero"])
        except (OSError, ValueError, KeyError, IndexError) as e:
            d, errore = None, str(e)
        scrivi_stato(stato="fermo", messaggio=("salvato: %s" % d["titolo"]) if d else "non salvato: %s" % errore)
    else:
        porta = seq.Porta("organo-brani")
        porta.collega_verso(*THROUGH)
        _chiudi_ripristino(s.get("desiderato", {}), porta, s.get("figlio"), s.get("go"), "riparato")
    del lock
    return 0


def cmd_azzera():
    if leggi_stato().get("stato") == "errore":
        scrivi_stato(stato="fermo", messaggio="errore chiuso dall'organista")
    return 0


def cmd_ripara():
    """Riapertura della schermata o avvio dell'organo: mai mostrare un'azione che non esiste più."""
    s = leggi_stato()
    st = s.get("stato")
    if st in ("registra", "finalizza", "ascolta", "ripristino") and not vivo(s.get("pid"), "brani.py"):
        return cmd_ferma()
    if st == "errore" and registri_ora()[1] != s.get("go"):
        scrivi_stato(stato="fermo", messaggio="organo ricaricato: errore superato")
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _basta)
    signal.signal(signal.SIGINT, _basta)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    comando = sys.argv[1] if len(sys.argv) > 1 else ""
    if comando == "registra":
        sys.exit(cmd_registra())
    if comando == "ascolta" and len(sys.argv) > 2:
        sys.exit(cmd_ascolta(int(sys.argv[2])))
    if comando in ("ferma", "azzera", "ripara"):
        sys.exit(globals()["cmd_" + comando]())
    print(__doc__ or "uso: brani.py registra | ascolta N | ferma | azzera | ripara")
    sys.exit(2)
