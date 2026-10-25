#!/usr/bin/env python3
# Splash di avvio dell'organo: mostra a schermo intero i passi dell'avvio
# (sistema audio, collegamento con l'impianto, caricamento dell'organo) e i
# problemi in chiaro. Lanciato da startup.sh; si chiude da solo a organo pronto.
# Con --manuale (icona "Stato organo" sul desktop) resta aperto finché non si
# preme "Chiudi". Solo lettura: non comanda né JACK né GrandOrgue, quindi si può
# chiudere e riaprire in qualsiasi momento.
# Python 3.5 + GTK 3.18 (niente f-string).
# Autore: Andrea Ballarin
import fcntl
import math
import os
import subprocess
import sys
import time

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
            m.update(titolo="ORGANO PRONTO", colore=VERDE,
                     riquadro=(["Puoi suonare."], None) if MANUALE else None)
            if self.pronto_da is None:
                self.pronto_da = t
                log("organo pronto")
            elif t - self.pronto_da > PRONTO_PER and not MANUALE:
                Gtk.main_quit()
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
        elif master_ok:
            m.update(titolo="Caricamento dell'organo…", colore=BLU,
                     riquadro=(["Attendi circa 1 minuto."], None))
        else:
            m.update(titolo="Avvio dell'organo…", colore=BLU)

        if m != self.m:
            self.m = m
            self.area.queue_draw()
        return True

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
        size = 64 if len(m["titolo"]) <= 20 else 56
        self.testo(cr, 120, 75 + size * 0.36, m["titolo"], size, m["colore"], True)
        self.testo(cr, w - 560, 72, CHIESA, 34, TESTO)
        sotto = (m["organo"] + " · " if m["organo"] else "") + m.get("ora", "")
        self.testo(cr, w - 560, 118, sotto, 26, TENUE)
        cr.set_source_rgb(*LINEA)
        cr.rectangle(40, 140, w - 80, 2)
        cr.fill()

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

        # Riquadro con cosa fare
        if m["riquadro"]:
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
