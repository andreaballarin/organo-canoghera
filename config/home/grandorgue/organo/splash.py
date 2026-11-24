#!/usr/bin/env python3
# Schermata dell'organo a schermo intero (piano_dashboard.md, fase 1).
# All'avvio mostra i passi (sistema audio, collegamento con l'impianto, caricamento
# dell'organo); a organo pronto diventa il pannello di stato: impianto audio (NetDaC),
# organo, suono (scatti), cuffie, tastiere, computer, con i problemi in chiaro e gli
# ultimi eventi. Lanciata da startup.sh, oppure con --manuale dall'icona "Stato organo".
# Resta aperta finché non si preme "Chiudi". Solo lettura: non comanda né JACK né
# GrandOrgue, quindi si può chiudere e riaprire in qualsiasi momento.
# Python 3.5 + GTK 3.18 (niente f-string).
# Autore: Andrea Ballarin
import collections
import fcntl
import math
import os
import subprocess
import sys
import threading
import time
import urllib.request

try:
    import psutil
except ImportError:         # senza psutil la riga "Computer" mostra solo "—"
    psutil = None

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

# --- Impostazioni -------------------------------------------------------------
CHIESA = "Santa Caterina · Ca' Noghera"
NOMI_ORGANO = {"velesovo4": "Organo Velesovo", "pb-original2": "Organo Prague Baroque"}
IMPIANTO = "computer dell'impianto audio"      # come l'organista chiama il PC master
TECNICO = ""                                   # "Nome Cognome, telefono": vuoto = riga nascosta
ATTESA_AVVISO = 120                            # come in startup.sh
FINESTRE_ERRORE = ("Error", "Warning", "Midi & Audio Settings")
FINESTRA_CARICAMENTO = "Loading sample set"
CACHE = os.path.expanduser("~/GrandOrgueCache")
STATO = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "organo", "stato")
LOCK = os.path.join(os.path.dirname(STATO), "splash.lock")    # una sola finestra alla volta
MANUALE = "--manuale" in sys.argv
PRONTO_PER = 4          # secondi di "ORGANO PRONTO" prima di chiudere
STABILE = 3             # secondi di condizioni "pronto" continue prima di crederci: GrandOrgue
                        # apre le porte audio circa 1 s prima di mostrare la finestra di caricamento
ERRORE_PER = 15         # secondi del messaggio di errore prima di lasciare vedere la finestra
SPINNER_MS = 80         # ogni quanto ruota lo spinner del passo in corso (ridisegna solo lui)

# Pannello di stato (organo pronto)
NETDAC = "http://10.0.0.100/stato.txt"      # stato del computer dell'impianto audio
NETDAC_OGNI = 5                             # secondi tra due letture
NETDAC_VECCHIO = 15                         # oltre, il dato non vale più (piano §6.5)
JACKD_LOG = os.path.expanduser("~/.log/organo/jackd.log")
CUFFIE = os.path.join(os.path.dirname(STATO), "cuffie")     # scritto da startup.sh
SCATTI_ATTENZIONE = 2   # blocchi audio persi al minuto (piano §6.3)
SCATTI_PROBLEMA = 10
MEMORIA_MIN = 500 * 2 ** 20
CARICO_MAX = 90         # % di CPU media su 5 s
REGISTRI = os.path.join(os.path.dirname(STATO), "registri")    # scritto da registri.py
REGISTRI_VECCHIO = 6    # secondi senza battito: l'ascoltatore non risponde
NOMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomi_registri.tsv")
DIVISIONI = ("PEDALE", "I", "II", "III")    # ordine dello schizzo approvato (piano §6.2)


def leggi_nomi():
    """chiave → (divisione, nome mostrato), da nomi_registri.tsv."""
    try:
        with open(NOMI, encoding="utf-8") as f:
            return {c[0]: (c[1], c[3]) for c in (r.rstrip("\n").split("\t") for r in f)
                    if len(c) >= 4 and not c[0].startswith("#")}
    except OSError:
        return {}


def leggi_registri():
    try:
        with open(REGISTRI) as f:
            return dict(r.rstrip("\n").split("=", 1) for r in f if "=" in r)
    except OSError:
        return {}

FONT = "DejaVu Sans"
SFONDO = (0.07, 0.08, 0.10)
TESTO = (0.92, 0.92, 0.88)
TENUE = (0.55, 0.57, 0.60)
LINEA = (0.25, 0.27, 0.30)
VERDE = (0.20, 0.72, 0.35)
GIALLO = (0.95, 0.75, 0.15)
ROSSO = (0.92, 0.30, 0.25)
GRIGIO = (0.60, 0.62, 0.65)
BLU = (0.35, 0.65, 0.95)


def adesso():
    """Secondi dall'accensione: non salta quando l'orologio di sistema si corregge."""
    with open("/proc/uptime") as f:
        return float(f.read().split()[0])


def log(msg):
    print(time.strftime("%F %T"), msg, flush=True)


def leggi_stato():
    try:
        with open(STATO) as f:
            return dict(r.rstrip("\n").split("=", 1) for r in f if "=" in r)
    except OSError:
        return {}


def vivo(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (ValueError, OSError):
        return False


def pid_grandorgue():
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                with open("/proc/%s/comm" % p) as f:
                    if f.read().strip() == "GrandOrgue":
                        return p
            except OSError:
                pass
    return None


def caricamento(pid):
    """Frazione letta del file di cache aperto da GrandOrgue, oppure None se non ce n'è."""
    try:
        for fd in os.listdir("/proc/%s/fd" % pid):
            try:
                dest = os.readlink("/proc/%s/fd/%s" % (pid, fd))
            except OSError:
                continue
            if dest.startswith(CACHE) and dest.endswith(".cache"):
                with open("/proc/%s/fdinfo/%s" % (pid, fd)) as f:
                    pos = int(f.readline().split()[1])
                return min(1.0, pos / float(os.path.getsize(dest)))
    except (OSError, ValueError, ZeroDivisionError):
        pass
    return None


def porte_jack():
    """Elenco delle porte JACK, oppure None se JACK non risponde."""
    try:
        out = subprocess.check_output(["jack_lsp"], stderr=subprocess.DEVNULL, timeout=2,
                                      env=dict(os.environ, JACK_NO_START_SERVER="1"))
        return out.decode("utf-8", "replace").splitlines()
    except (subprocess.SubprocessError, OSError):
        return None


def finestre_grandorgue():
    """Titoli delle finestre di GrandOrgue aperte (escluse quelle nascoste di servizio)."""
    try:
        out = subprocess.check_output(["xwininfo", "-root", "-tree"], stderr=subprocess.DEVNULL, timeout=2)
    except (subprocess.SubprocessError, OSError):
        return []
    titoli = []
    for r in out.decode("utf-8", "replace").splitlines():
        if '("GrandOrgue" "GrandOrgue")' in r and '"' in r:
            titolo = r.split('"')[1]
            if titolo != "GrandOrgue" and not titolo.startswith("GrandOrgue v"):
                titoli.append(titolo)
    return titoli


def tastiere():
    """Nomi dei dispositivi MIDI della console: client ALSA del kernel, esclusi System e Midi Through."""
    nomi = []
    try:
        with open("/proc/asound/seq/clients") as f:
            for r in f:
                if r.startswith("Client") and "[Kernel]" in r:
                    nome = r.split('"')[1]
                    if nome not in ("System", "Midi Through"):
                        nomi.append(nome)
    except (OSError, IndexError):
        pass
    return nomi


def cuffie():
    try:
        with open(CUFFIE) as f:
            return f.read().strip()         # "inserite" / "staccate"
    except OSError:
        return None


class Netdac(threading.Thread):
    """Legge ogni NETDAC_OGNI secondi lo stato del computer dell'impianto audio (chiave=valore)."""
    def __init__(self):
        super().__init__(daemon=True)
        self.dati = None
        self.quando = None          # adesso() dell'ultima lettura riuscita
        self.visto = False          # letto almeno una volta: solo allora la sua assenza è un problema

    def run(self):
        while True:
            try:
                with urllib.request.urlopen(NETDAC, timeout=2) as r:
                    testo = r.read().decode("utf-8", "replace")
                self.dati = dict(x.split("=", 1) for x in testo.splitlines() if "=" in x)
                self.quando = adesso()
                self.visto = True
            except Exception:       # rete giù, NetDaC spento o con il vecchio startup.sh
                pass
            time.sleep(NETDAC_OGNI)

    def fresco(self, t):
        return self.dati if self.quando is not None and t - self.quando < NETDAC_VECCHIO else None


class Scatti:
    """Blocchi audio persi nell'ultimo minuto: righe "xrun" nuove nel log di jackd del PC organo
    più l'aumento del contatore di NetDaC. Quelli precedenti all'apertura della schermata non contano."""
    def __init__(self):
        self.pos = None
        self.netdac_prec = None
        self.tempi = collections.deque()
        self.totale = 0

    def leggi_log(self, t):
        try:
            dim = os.path.getsize(JACKD_LOG)
            if self.pos is None or dim < self.pos:      # prima lettura, o log ruotato da startup.sh
                self.pos = dim if self.pos is None else 0
            with open(JACKD_LOG, errors="replace") as f:
                f.seek(self.pos)
                nuove = f.read()
                self.pos = f.tell()
        except OSError:
            return
        self.aggiungi(t, sum(1 for r in nuove.splitlines() if "xrun" in r.lower()))

    def netdac(self, t, valore):
        try:
            v = int(valore)
        except (TypeError, ValueError):
            return
        if self.netdac_prec is not None and v >= self.netdac_prec:   # minore = NetDaC riavviato
            self.aggiungi(t, v - self.netdac_prec)
        self.netdac_prec = v

    def aggiungi(self, t, n):
        self.tempi.extend([t] * n)
        self.totale += n

    def al_minuto(self, t):
        while self.tempi and t - self.tempi[0] > 60:
            self.tempi.popleft()
        return len(self.tempi)


class Splash:
    def __init__(self):
        self.m = {"titolo": "Avvio dell'organo…", "colore": BLU, "passi": [], "barra": None,
                  "riquadro": None, "organo": ""}
        self.ok_da = None
        self.pronto_da = None
        self.errore_da = None
        self.titoli_visti = set()
        self.ultimo_lento = 0
        self.porte = None
        self.titoli = []
        self.pulsante = None        # (x, y, larghezza, altezza) di "Chiudi", calcolato da disegna
        # pannello di stato
        self.netdac = Netdac()
        self.netdac.start()
        self.scatti = Scatti()
        self.tastiere = []
        self.tastiere_viste = set()
        self.cuffie = None
        self.carico = None
        self.memoria = None
        self.ultimo_computer = 0
        self.eventi = collections.deque(maxlen=3)
        self.ultimo_titolo = None
        self.nomi = leggi_nomi()
        if psutil:
            psutil.cpu_percent(None)        # la prima chiamata fa solo da riferimento

        self.win = Gtk.Window(title="Stato organo" if MANUALE else "Avvio organo")
        self.win.set_keep_above(True)
        self.win.set_accept_focus(False)
        self.win.set_skip_taskbar_hint(True)
        self.win.connect("destroy", Gtk.main_quit)
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.disegna)
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.area.connect("button-press-event", self.clic)
        self.win.add(self.area)
        self.win.fullscreen()
        self.win.show_all()
        self.aggiorna()
        GLib.timeout_add(500, self.aggiorna)
        GLib.timeout_add(SPINNER_MS, self.anima)

    # --- Modello --------------------------------------------------------------
    def aggiorna(self):
        t = adesso()
        st = leggi_stato()
        fase = st.get("fase", "")
        if t - self.ultimo_lento >= 1:              # controlli che avviano processi: 1 volta al secondo
            self.ultimo_lento = t
            self.porte = porte_jack()
            self.titoli = finestre_grandorgue()
            for ti in self.titoli:
                if ti not in self.titoli_visti:
                    self.titoli_visti.add(ti)
                    log("finestra di GrandOrgue: %r" % ti)
            self.scatti.leggi_log(t)
            nd = self.netdac.fresco(t)
            if nd:
                self.scatti.netdac(t, nd.get("xrun"))
            self.tastiere = tastiere()
            self.tastiere_viste.update(self.tastiere)
            self.cuffie = cuffie()
            if psutil and t - self.ultimo_computer >= 5:     # media su 5 s, arrotondata: meno ridisegni
                self.ultimo_computer = t
                self.carico = int(round(psutil.cpu_percent(None) / 5.0) * 5)
                self.memoria = psutil.virtual_memory().available
        porte = self.porte
        go = pid_grandorgue()
        jack_ok = porte is not None
        master_ok = jack_ok and any(p.startswith("system:playback") for p in porte)
        frazione = caricamento(go) if go else None
        # GrandOrgue può aprire le porte audio prima di aver finito di caricare:
        # pronto solo con porte presenti, senza finestra di caricamento e senza cache in lettura
        in_caricamento = frazione is not None or FINESTRA_CARICAMENTO in self.titoli
        go_ok = jack_ok and not in_caricamento and any(p.startswith("GrandOrgue:") for p in porte)
        if go_ok:
            if self.ok_da is None:
                self.ok_da = t
            go_ok = t - self.ok_da >= STABILE
        else:
            self.ok_da = None
            self.pronto_da = None
        organo = os.path.basename(st.get("organo", "")).replace(".organ", "")
        m = {"organo": NOMI_ORGANO.get(organo, organo), "barra": None, "riquadro": None,
             "ora": time.strftime("%H:%M")}   # nel modello: così il cambio di minuto ridisegna

        # Passi dell'avvio: (testo, stato) con stato in fatto / corso / attesa
        def passo(ok, in_corso):
            return "fatto" if ok else ("corso" if in_corso else "attesa")
        if go_ok:
            testo_car = "Caricamento dell'organo"
        elif frazione is not None:
            testo_car = "Caricamento dell'organo  %d%%" % int(frazione * 100)
            m["barra"] = frazione
        elif in_caricamento:
            testo_car = "Caricamento dell'organo…"     # senza cache: percentuale non disponibile
        elif go:
            testo_car = "Avvio dell'organo…"
        else:
            testo_car = "Caricamento dell'organo"
        m["passi"] = [
            ("Avvio del sistema audio", passo(jack_ok, True)),
            ("Collegamento con l'impianto audio", passo(master_ok, jack_ok)),
            (testo_car, passo(go_ok, master_ok)),
        ]

        errore = [ti for ti in self.titoli if ti in FINESTRE_ERRORE]
        if errore:
            if self.errore_da is None:
                self.errore_da = t
                log("errore di GrandOrgue: %s" % ", ".join(errore))
            m.update(titolo="ERRORE DELL'ORGANO", colore=ROSSO,
                     riquadro=(["Chiama il tecnico.",
                                "Tra poco questa schermata si chiude e il tecnico vede il messaggio dell'organo."],
                               "Finestra dell'organo: " + ", ".join(errore)))
            if t - self.errore_da > ERRORE_PER and not MANUALE:
                Gtk.main_quit()
        elif go_ok:
            if self.pronto_da is None:
                self.pronto_da = t
                log("organo pronto")
            titolo, colore, riquadro, righe = self.pannello(t, master_ok, m["organo"], st)
            m.update(titolo=titolo, colore=colore, riquadro=riquadro, righe=righe, passi=[],
                     eventi=list(self.eventi), registri=self.modello_registri(t, go))
        elif fase == "chiuso":
            if not MANUALE:
                Gtk.main_quit()
            m.update(titolo="ORGANO CHIUSO", colore=GRIGIO,
                     riquadro=(["La finestra dell'organo è stata chiusa.",
                                "Per riaprirla: doppio clic su «Avvia organo» sul desktop."], None))
        elif fase == "errore_organo":
            m.update(titolo="L'ORGANO NON RIESCE A PARTIRE", colore=ROSSO,
                     riquadro=(["Spegni e riaccendi il computer dell'organo.",
                                "Se il problema resta, chiama il tecnico."], None))
        elif not vivo(st.get("startup", "")):
            m.update(titolo="STATO NON DISPONIBILE", colore=GRIGIO,
                     riquadro=(["L'avvio dell'organo si è interrotto.",
                                "Spegni e riaccendi il computer dell'organo."], None))
        elif self.pronto_da is not None and not jack_ok:      # era pronto e JACK non risponde più
            m.update(titolo="IL SISTEMA AUDIO NON RISPONDE", colore=ROSSO,
                     riquadro=(["L'organo potrebbe non suonare.",
                                "Spegni e riaccendi il computer dell'organo."], None))
        elif jack_ok and not master_ok:
            attesa = t - float(st.get("inizio", t)) if fase == "attesa_master" else 0
            if attesa >= ATTESA_AVVISO:
                m.update(titolo="LE CASSE NON SONO COLLEGATE", colore=ROSSO,
                         riquadro=(["Controlla che il %s sia acceso." % IMPIANTO,
                                    "Controlla il cavo di rete tra i due computer.",
                                    "Quando il collegamento torna, l'organo parte da solo."], None))
            else:
                m.update(titolo="Collegamento con l'impianto audio…", colore=BLU,
                         riquadro=(["Attendi. L'organo parte da solo."], None))
        elif st.get("riavvii", "0") not in ("", "0"):
            m.update(titolo="L'ORGANO SI È RIAVVIATO", colore=GIALLO,
                     riquadro=(["Attendi il caricamento (circa 1 minuto).",
                                "Se succede di nuovo, chiama il tecnico."], None))
        elif self.pronto_da is not None and go and master_ok and not in_caricamento:
            # escluso da JACK dopo un riavvio del master: startup.sh lo fa ripartire entro 10 s
            m.update(titolo="L'ORGANO SI STA RICOLLEGANDO", colore=GIALLO,
                     riquadro=(["Attendi: riparte da solo in circa 2 minuti.",
                                "Se non riparte, spegni e riaccendi il computer dell'organo."], None))
        elif master_ok:
            m.update(titolo="Caricamento dell'organo…", colore=BLU,
                     riquadro=(["Attendi circa 1 minuto."], None))
        else:
            m.update(titolo="Avvio dell'organo…", colore=BLU)

        if m["titolo"] != self.ultimo_titolo:          # ogni cambio di stato è un evento
            self.ultimo_titolo = m["titolo"]
            self.eventi.append((m["ora"], m["titolo"], m["colore"]))
            log("stato: " + m["titolo"])
            if m.get("righe") is not None:
                m["eventi"] = list(self.eventi)
        if m != self.m:
            self.m = m
            self.area.queue_draw()
        return True

    def modello_registri(self, t, go):
        """Registri accesi per divisione, oppure {"noto": False, "motivo": ...}.
        Regola (piano §5): mai mostrare acceso un registro di cui non si conosce lo stato."""
        r = leggi_registri()
        try:
            battito = float(r.get("battito", "-1e9"))
        except ValueError:
            battito = -1e9
        if t - battito > REGISTRI_VECCHIO:
            return {"noto": False, "motivo": "l'ascolto dei registri non risponde"}
        if r.get("grandorgue") != go:
            return {"noto": False, "motivo": "in attesa dell'elenco da GrandOrgue"}
        if r.get("noto") != "1":
            return {"noto": False, "motivo": "in attesa dell'elenco completo da GrandOrgue (%s/%s)"
                    % (r.get("ricevuti", "0"), r.get("attesi", "?"))}
        divisioni = {d: [] for d in DIVISIONI}
        extra = {d: [] for d in DIVISIONI}
        unioni = []
        for chiave, (div, nome) in sorted(self.nomi.items(), key=lambda kv: (kv[0][0], int(kv[0][1:]))):
            v = r.get(chiave)
            if v is None:
                continue
            if chiave[0] == "E":
                extra.setdefault(div, []).append("espr. %d%%" % round(int(v) * 100 / 127.0))
            elif v == "1":
                if chiave[0] == "S":
                    divisioni.setdefault(div, []).append(nome)
                elif chiave[0] == "U":
                    unioni.append(nome)
                elif chiave[0] == "T":
                    extra.setdefault(div, []).insert(0, nome)
        return {"noto": True, "divisioni": divisioni, "extra": extra, "unioni": unioni}

    def pannello(self, t, master_ok, organo, st):
        """Righe del pannello (simbolo, colore, etichetta, valore, dettaglio) e il problema più grave."""
        righe, problemi = [], []        # problemi: (gravità 2 = rosso / 1 = giallo, titolo, riquadro)
        ok = lambda et, val, det="": righe.append(("✓", VERDE, et, val, det))
        no = lambda et, val, det="": righe.append(("—", GRIGIO, et, val, det))
        attenzione = lambda et, val, det="": righe.append(("⚠", GIALLO, et, val, det))
        guasto = lambda et, val, det="": righe.append(("✗", ROSSO, et, val, det))
        casse = (["Controlla che il %s sia acceso." % IMPIANTO,
                  "Controlla il cavo di rete tra i due computer.",
                  "Il suono torna da solo quando il collegamento riprende."], None)

        # Impianto audio (NetDaC)
        nd = self.netdac.fresco(t)
        if nd:
            male = [nome for chiave, nome in (("jack", "audio"), ("ricezione", "ricezione"),
                                              ("uscite", "uscite"), ("scheda_stato", "scheda"),
                                              ("pc_organo_ping", "rete")) if nd.get(chiave) != "OK"]
            det = "%s · rete %s Mb/s · riavvii automatici %s" % (
                nd.get("scheda", "?"), nd.get("velocita_mbs") or "?", nd.get("riavvii", "?"))
            if male:
                guasto("Impianto audio", "problema: " + ", ".join(male), det)
                problemi.append((2, "LE CASSE NON RICEVONO IL SUONO",
                                 (["Spegni e riaccendi il %s." % IMPIANTO,
                                   "Attendi un minuto: l'organo si ricollega da solo."],
                                  "Impianto audio: " + ", ".join(male))))
            else:
                ok("Impianto audio", "collegato", det)
        elif self.netdac.visto:
            guasto("Impianto audio", "non risponde", "nessuna notizia da %d s" % (t - self.netdac.quando))
            problemi.append((2, "LE CASSE NON RICEVONO IL SUONO", casse))
        else:
            no("Impianto audio", "stato non disponibile", "nessuna risposta da " + NETDAC)
        if not master_ok:
            problemi.append((2, "LE CASSE NON RICEVONO PIÙ IL SUONO", casse))

        # Organo
        riavvii = st.get("riavvii", "0") or "0"
        ok("Organo", "%s caricato" % (organo or "organo"),
           "" if riavvii == "0" else "riavviato %s volte dopo un errore" % riavvii)

        # Suono: blocchi persi
        s = self.scatti.al_minuto(t)
        det = "blocchi persi nell'ultimo minuto: %d · da quando è aperta la schermata: %d" % (s, self.scatti.totale)
        if s > SCATTI_PROBLEMA:
            guasto("Suono", "si interrompe", det)
            problemi.append((2, "IL SUONO SI INTERROMPE",
                             (["Evita i registri pieni finché non migliora.",
                               "Avvisa il tecnico dopo la messa."], None)))
        elif s > SCATTI_ATTENZIONE:
            attenzione("Suono", "piccoli scatti", det)
            problemi.append((1, "IL SUONO PUÒ AVERE PICCOLI SCATTI",
                             (["Puoi continuare a suonare.",
                               "Se peggiora, avvisa il tecnico dopo la messa."], None)))
        else:
            ok("Suono", "regolare", det)

        # Cuffie
        if self.cuffie == "inserite":
            attenzione("Cuffie", "inserite: le casse della chiesa sono spente")
            problemi.append((1, "CUFFIE INSERITE: CASSE SPENTE",
                             (["Togli le cuffie dalla presa verde dietro il computer per suonare in chiesa."], None)))
        elif self.cuffie == "staccate":
            ok("Cuffie", "staccate")
        else:
            no("Cuffie", "—")

        # Tastiere (solo un dispositivo sparito è un guasto: non usarlo non vuol dire niente)
        mancanti = sorted(self.tastiere_viste - set(self.tastiere))
        if mancanti:
            attenzione("Tastiere", "scollegata: " + ", ".join(mancanti), ", ".join(self.tastiere))
            problemi.append((1, "UNA TASTIERA È STATA SCOLLEGATA",
                             (["Controlla che i cavi USB della console siano inseriti.",
                               "Prova a premere un tasto."], "Dispositivo sparito: " + ", ".join(mancanti))))
        elif self.tastiere:
            n = len(self.tastiere)
            ok("Tastiere", "1 collegata" if n == 1 else "%d collegate" % n, ", ".join(self.tastiere))
        else:
            no("Tastiere", "nessuna rilevata")

        # Computer
        if self.carico is None:
            no("Computer", "—")
        else:
            val = "carico %d%% · memoria libera %.1f GB" % (self.carico, self.memoria / 2.0 ** 30)
            if self.carico > CARICO_MAX or self.memoria < MEMORIA_MIN:
                attenzione("Computer", val)
                problemi.append((1, "IL COMPUTER DELL'ORGANO È SOTTO SFORZO",
                                 (["Puoi continuare.", "Avvisa il tecnico dopo la messa."], None)))
            else:
                ok("Computer", val)

        if problemi:
            gravita, titolo, riquadro = max(problemi, key=lambda p: p[0])   # a parità, il primo
            return titolo, ROSSO if gravita == 2 else GIALLO, riquadro, righe
        return "ORGANO PRONTO", VERDE, None, righe

    def anima(self):
        """Ridisegna solo il quadratino dello spinner dei passi in corso."""
        for i, (_, stato) in enumerate(self.m["passi"]):
            if stato == "corso":
                cx, cy = self.centro_spinner(i)
                self.area.queue_draw_area(cx - 30, cy - 30, 60, 60)
        return True

    def clic(self, widget, ev):
        if self.pulsante:
            x, y, larg, alt = self.pulsante
            if x <= ev.x <= x + larg and y <= ev.y <= y + alt:
                log("chiuso con il pulsante")
                Gtk.main_quit()
        return True

    # --- Disegno --------------------------------------------------------------
    @staticmethod
    def centro_spinner(i):
        return 142, 260 + 90 * i - 16       # al centro del simbolo del passo i

    def spinner(self, cr, i):
        """Arco blu che ruota su un cerchio tenue; l'angolo dipende dal tempo, non dai ridisegni."""
        cx, cy = self.centro_spinner(i)
        a = (time.monotonic() * 1.2 % 1.0) * 2 * math.pi       # 1,2 giri al secondo
        cr.set_line_width(6)
        cr.set_source_rgb(*LINEA)
        cr.new_path()                       # altrimenti l'arco parte da dove è finito l'ultimo testo
        cr.arc(cx, cy, 18, 0, 2 * math.pi)
        cr.stroke()
        cr.set_source_rgb(*BLU)
        cr.new_path()
        cr.arc(cx, cy, 18, a, a + 0.6 * math.pi)
        cr.stroke()

    def testo(self, cr, x, y, s, size, colore, grassetto=False):
        cr.select_font_face(FONT, 0, 1 if grassetto else 0)
        cr.set_font_size(size)
        cr.set_source_rgb(*colore)
        cr.move_to(x, y)
        cr.show_text(s)
        return cr.text_extents(s)[4]

    def disegna(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        m = self.m
        cr.set_source_rgb(*SFONDO)
        cr.paint()

        # Intestazione
        cr.set_source_rgb(*m["colore"])
        cr.arc(70, 75, 24, 0, 2 * math.pi)
        cr.fill()
        size = 64 if len(m["titolo"]) <= 20 else (56 if len(m["titolo"]) <= 28 else 46)
        self.testo(cr, 120, 75 + size * 0.36, m["titolo"], size, m["colore"], True)
        self.testo(cr, w - 560, 72, CHIESA, 34, TESTO)
        sotto = (m["organo"] + " · " if m["organo"] else "") + m.get("ora", "")
        self.testo(cr, w - 560, 118, sotto, 26, TENUE)
        cr.set_source_rgb(*LINEA)
        cr.rectangle(40, 140, w - 80, 2)
        cr.fill()

        if m.get("righe") is not None:
            self.disegna_pannello(cr, w, h)
        else:
            self.disegna_avvio(cr, w)

        # Pulsante "Chiudi" in basso a destra: chiude solo questa schermata, l'organo resta acceso
        larg, alt = 260, 84
        x, y = w - larg - 50, h - alt - 50
        self.pulsante = (x, y, larg, alt)
        cr.set_source_rgb(0.18, 0.20, 0.22)
        cr.rectangle(x, y, larg, alt)
        cr.fill()
        cr.set_source_rgb(*TENUE)
        cr.set_line_width(2)
        cr.rectangle(x, y, larg, alt)
        cr.stroke()
        self.testo(cr, x + 62, y + 55, "Chiudi", 36, TESTO)
        self.testo(cr, 50, h - 70, "Per riaprire questa schermata: icona «Stato organo» sul desktop.", 24, TENUE)
        return False

    def disegna_pannello(self, cr, w, h):
        """Organo pronto: eventuale riquadro del problema, registri, righe di stato, ultimi eventi."""
        m = self.m
        eventi = m.get("eventi", [])
        y_eventi = h - 90 - 38 * len(eventi)
        y_tecnico = y_eventi - 40
        y_stato = y_tecnico - 40 - 44 * 2            # 3 righe di stato su 2 colonne
        y = 180
        compatte = bool(m["riquadro"])
        if compatte:
            y = self.disegna_riquadro(cr, w, y - 10) + 40
        self.disegna_registri(cr, w, y, y_stato - 60, compatte)

        # Stato del sistema: 6 voci in 2 colonne, poi i dettagli per il tecnico in una riga
        col = (w - 120) // 2
        for i, (simbolo, colore, etichetta, valore, dettaglio) in enumerate(m["righe"]):
            x, yy = 60 + col * (i // 3), y_stato + 44 * (i % 3)
            self.testo(cr, x, yy, simbolo, 28, colore, True)
            x += 45 + self.testo(cr, x + 45, yy, etichetta, 28, TESTO, True) + 18
            self.testo(cr, x, yy, self.taglia(cr, valore, 28, col - (x - 60 - col * (i // 3)) - 30), 28,
                       TESTO if colore in (VERDE, GRIGIO) else colore)
        dettagli = " · ".join(r[4] for r in m["righe"] if r[4])
        self.testo(cr, 60, y_tecnico, self.taglia(cr, dettagli, 20, w - 420), 20, TENUE)

        # Ultimi eventi, il più recente in basso
        y = y_eventi
        for ora, titolo, colore in m.get("eventi", []):
            self.testo(cr, 50, y, ora, 26, TENUE)
            cr.set_source_rgb(*colore)
            cr.new_path()
            cr.arc(145, y - 9, 8, 0, 2 * math.pi)
            cr.fill()
            self.testo(cr, 170, y, titolo.capitalize(), 26, TENUE)
            y += 38

    def larghezza(self, cr, s, size, grassetto=False):
        cr.select_font_face(FONT, 0, 1 if grassetto else 0)
        cr.set_font_size(size)
        return cr.text_extents(s)[4]

    def taglia(self, cr, s, size, larg):
        while s and self.larghezza(cr, s, size) > larg:
            s = s[:-2] + "…"
        return s

    def a_capo(self, cr, nomi, size, larg):
        """Nomi separati da spazi, mandati a capo quando non stanno nella larghezza."""
        linee, cur = [], ""
        for n in nomi:
            prova = cur + "     " + n if cur else n
            if cur and self.larghezza(cr, prova, size) > larg:
                linee.append(cur)
                cur = n
            else:
                cur = prova
        return linee + ([cur] if cur else [])

    def disegna_registri(self, cr, w, y, limite, compatte):
        """Registri accesi per divisione, unioni, tremoli e casse; "stato non noto" se manca."""
        r = self.m.get("registri") or {"noto": False, "motivo": ""}
        if not r["noto"]:
            f = 28 if compatte else 36
            self.testo(cr, 60, y + f, "Registri: stato non noto", f, GRIGIO, True)
            self.testo(cr, 60, y + f + 44, r["motivo"], 24, TENUE)
            return
        righe = [(d, r["divisioni"].get(d, []), r["extra"].get(d, [])) for d in DIVISIONI]
        righe.append(("UNIONI", r["unioni"], []))
        x_nomi, x_extra = 250, w - 380
        for f in ((26, 22) if compatte else (36, 30, 26, 22)):     # il più grande che ci sta
            passo = int(f * 1.45)
            disposte = [(et, self.a_capo(cr, nomi, f, x_extra - x_nomi - 40), ex) for et, nomi, ex in righe]
            if y + sum(max(1, len(l)) * passo + 10 for _, l, _ in disposte) <= limite:
                break
        for et, linee, extra in disposte:
            yy = y + f
            if yy > limite:
                break
            self.testo(cr, 60, yy, et, int(f * 0.8), TENUE, True)
            if extra:
                self.testo(cr, x_extra, yy, "  ·  ".join(extra), int(f * 0.8), TENUE)
            if not linee:
                self.testo(cr, x_nomi, yy, "—", f, LINEA)
            for l in linee:
                if yy > limite:
                    break
                self.testo(cr, x_nomi, yy, l, f, TESTO)
                yy += passo
            y += max(1, len(linee)) * passo + 10

    def disegna_avvio(self, cr, w):
        m = self.m
        # Passi dell'avvio
        y = 260
        for i, (testo_passo, stato) in enumerate(m["passi"]):
            if stato == "corso":
                self.spinner(cr, i)
            else:
                simbolo, colore = ("✓", VERDE) if stato == "fatto" else ("○", TENUE)
                self.testo(cr, 120, y, simbolo, 44, colore, True)
            self.testo(cr, 200, y, testo_passo, 44, TESTO if stato != "attesa" else TENUE)
            y += 90

        # Barra di caricamento
        if m["barra"] is not None:
            x0, larg, alt = 200, w - 400, 36
            cr.set_source_rgb(0.18, 0.20, 0.22)
            cr.rectangle(x0, y - 40, larg, alt)
            cr.fill()
            cr.set_source_rgb(*BLU)
            cr.rectangle(x0, y - 40, larg * m["barra"], alt)
            cr.fill()
        y += 40
        if m["riquadro"]:
            self.disegna_riquadro(cr, w, y)

    def disegna_riquadro(self, cr, w, y):
        """Riquadro "cosa fare" a partire da y; restituisce la y del bordo inferiore."""
        m = self.m
        righe, nota = m["riquadro"]
        problema = m["colore"] in (ROSSO, GIALLO, GRIGIO)
        alto = 110 + 60 * len(righe) + (50 if (problema and TECNICO) or nota else 0)
        if problema:
            cr.set_source_rgb(*m["colore"])
            cr.set_line_width(4)
            cr.rectangle(50, y, w - 100, alto)
            cr.stroke()
            self.testo(cr, 90, y + 60, "COSA FARE", 30, m["colore"], True)
        yy = y + (120 if problema else 50)
        for i, r in enumerate(righe):
            prefisso = "%d.  " % (i + 1) if problema and len(righe) > 1 else ""
            self.testo(cr, 90, yy, prefisso + r, 36, TESTO)
            yy += 60
        if nota:
            self.testo(cr, 90, yy, nota, 24, TENUE)
        elif problema and TECNICO:
            self.testo(cr, 90, yy, "Se non si risolve: chiama il tecnico — " + TECNICO, 26, TENUE)
        return y + alto


def unica_istanza():
    """Tiene il lock per tutta la vita del processo; False se un'altra schermata è già aperta."""
    global _lock
    try:
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        _lock = open(LOCK, "w")
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


if __name__ == "__main__":
    if not unica_istanza():
        log("schermata già aperta")
        sys.exit(0)
    log("splash avviato" + (" (manuale)" if MANUALE else ""))
    Splash()
    Gtk.main()
    log("splash chiuso")
