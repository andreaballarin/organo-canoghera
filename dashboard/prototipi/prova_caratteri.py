#!/usr/bin/env python3
# Prova di caratteri e colori della console organista: schermata statica, dati finti.
# Uso: prova_caratteri.py [normale|problema]   — si chiude con Esc o dopo 5 minuti.
# Python 3.5 + GTK 3.18 (niente f-string).
# Autore: Andrea Ballarin
import math
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

MODO = sys.argv[1] if len(sys.argv) > 1 else "normale"

FONT = "DejaVu Sans"
SFONDO = (0.07, 0.08, 0.10)
TESTO = (0.92, 0.92, 0.88)
TENUE = (0.55, 0.57, 0.60)
LINEA = (0.25, 0.27, 0.30)
VERDE = (0.20, 0.72, 0.35)
GIALLO = (0.95, 0.75, 0.15)
ROSSO = (0.92, 0.30, 0.25)
ACCESO = (0.98, 0.86, 0.55)

REGISTRI = [
    ("PEDALE", ["Subbas 16'", "Octavbass 8'"], None),
    ("I", ["Principal 8'", "Rohrflöte 8'", "Spitzflöte 4'", "Octav 2'"], None),
    ("II", ["Gedackt 8'", "Klein Gedackt 4'", "Waldflöte 2'"], "espr. 98%"),
    ("III", ["Voix céleste 8'", "Aeoline 8'", "Traversflöte 4'"], "espr. 99%"),
]


def testo(cr, x, y, s, size, colore, grassetto=False):
    cr.select_font_face(FONT, 0, 1 if grassetto else 0)
    cr.set_font_size(size)
    cr.set_source_rgb(*colore)
    cr.move_to(x, y)
    cr.show_text(s)
    return cr.text_extents(s)[4]


def linea(cr, y, w):
    cr.set_source_rgb(*LINEA)
    cr.rectangle(40, y, w - 80, 2)
    cr.fill()


def intestazione(cr, w, colore, titolo, size):
    cr.set_source_rgb(*colore)
    cr.arc(70, 75, 24, 0, 2 * math.pi)
    cr.fill()
    testo(cr, 120, 75 + size * 0.36, titolo, size, colore, True)
    testo(cr, w - 560, 72, "Santa Caterina · Ca' Noghera", 34, TESTO)
    testo(cr, w - 560, 118, "Organo Velesovo · 15:47", 26, TENUE)
    linea(cr, 140, w)


def registri(cr, w):
    y = 215
    for divisione, nomi, espr in REGISTRI:
        testo(cr, 60, y, divisione, 34, TENUE, True)
        x = 260
        for nome in nomi:
            x += testo(cr, x, y, nome, 34, ACCESO) + 48
        if espr:
            testo(cr, w - 330, y, espr, 30, TENUE)
        y += 70
    testo(cr, 60, y, "UNIONI", 30, TENUE, True)
    testo(cr, 260, y, "I/P   II/I   III/I", 34, ACCESO)
    testo(cr, 760, y, "TREMOLI", 30, TENUE, True)
    testo(cr, 960, y, "—", 34, TENUE)
    testo(cr, w - 560, y, "COMBINAZIONE", 30, TENUE, True)
    testo(cr, w - 260, y, "3", 40, ACCESO, True)


def riquadro_problema(cr, w):
    cr.set_source_rgb(*ROSSO)
    cr.set_line_width(4)
    cr.rectangle(50, 165, w - 100, 330)
    cr.stroke()
    testo(cr, 90, 225, "COSA FARE", 30, ROSSO, True)
    passi = [
        "1.  Controlla che il computer dell'impianto audio sia acceso.",
        "2.  Controlla il cavo di rete tra i due computer.",
        "3.  Quando il collegamento torna, l'organo parte da solo.",
    ]
    for i, p in enumerate(passi):
        testo(cr, 90, 290 + i * 58, p, 36, TESTO)
    testo(cr, 90, 470, "Se non si risolve: chiama il tecnico — Nome Cognome, 000 000 0000", 26, TENUE)
    testo(cr, 60, 548, "REGISTRI", 26, TENUE, True)
    testo(cr, 260, 548, "nessuno inserito", 28, TENUE)


def spettro(cr, piatto):
    top, base = 620, 900
    testo(cr, 60, top - 4, "SPETTRO", 26, TENUE, True)
    larghezza = (1000 - 60) / 30.0
    for i in range(30):
        if piatto:
            v = 0.02
        else:
            v = 0.25 + 0.6 * math.exp(-((i - 9) / 7.0) ** 2) + 0.1 * math.sin(i * 1.7)
        hb = max(6, v * (base - top - 30))
        cr.set_source_rgb(0.30, 0.55 + 0.3 * v, 0.85)
        cr.rectangle(60 + i * larghezza, base - hb, larghezza - 6, hb)
        cr.fill()
    for i, etichetta in ((0, "20 Hz"), (10, "200 Hz"), (20, "2 kHz"), (29, "20 kHz")):
        testo(cr, 60 + i * larghezza - 10, base + 32, etichetta, 22, TENUE)


def colonna_destra(cr, silenzio):
    top, x0 = 620, 1100
    testo(cr, x0, top - 4, "LIVELLI", 26, TENUE, True)
    livelli = (("L", 0.0, "−∞ dB"), ("R", 0.0, "−∞ dB")) if silenzio else (("L", 0.78, "−6 dB"), ("R", 0.70, "−8 dB"))
    for j, (canale, val, db) in enumerate(livelli):
        yy = top + 25 + j * 62
        testo(cr, x0, yy + 30, canale, 30, TESTO, True)
        for k in range(20):
            acceso = k < val * 20
            colore = (GIALLO if k >= 16 else VERDE) if acceso else (0.18, 0.20, 0.22)
            cr.set_source_rgb(*colore)
            cr.rectangle(x0 + 50 + k * 26, yy, 22, 36)
            cr.fill()
        testo(cr, x0 + 590, yy + 30, db, 28, TESTO)
    testo(cr, x0, top + 190, "CLIP 0", 28, TESTO)
    testo(cr, x0 + 180, top + 190, "CUFFIE —", 28, TESTO)
    testo(cr, x0, top + 245, "TASTIERE", 26, TENUE, True)
    for k, (nome, ok) in enumerate((("III", True), ("II", True), ("I", True), ("P", True))):
        xx = x0 + 190 + k * 100
        cr.set_source_rgb(*(VERDE if ok else TENUE))
        cr.arc(xx, top + 235, 12, 0, 2 * math.pi)
        cr.fill()
        testo(cr, xx + 20, top + 245, nome, 28, TESTO)
    testo(cr, x0, top + 300, "COMPUTER", 26, TENUE, True)
    testo(cr, x0 + 190, top + 300, "carico 24%  ·  42 °C  ·  memoria 41%", 28, TESTO)


def eventi(cr, w, h, voci):
    linea(cr, h - 110, w)
    x = 60
    for colore, s in voci:
        x += testo(cr, x, h - 50, s, 26, colore) + 70
    testo(cr, w - 460, h - 50, "PROVA CARATTERI · Esc per chiudere", 20, TENUE)


def disegna(widget, cr):
    w = widget.get_allocated_width()
    h = widget.get_allocated_height()
    cr.set_source_rgb(*SFONDO)
    cr.paint()
    if MODO == "problema":
        intestazione(cr, w, ROSSO, "LE CASSE NON SONO COLLEGATE", 56)
        riquadro_problema(cr, w)
        linea(cr, 580, w)
        spettro(cr, True)
        colonna_destra(cr, True)
        eventi(cr, w, h, ((VERDE, "✓ 15:02 organo caricato"),
                          (ROSSO, "✗ 15:41 collegamento con l'impianto audio perso")))
    else:
        intestazione(cr, w, VERDE, "ORGANO PRONTO", 64)
        registri(cr, w)
        linea(cr, 580, w)
        spettro(cr, False)
        colonna_destra(cr, False)
        eventi(cr, w, h, ((VERDE, "✓ 15:02 impianto audio collegato"), (VERDE, "✓ 15:03 organo caricato"),
                          (GIALLO, "⚠ 15:40 piccoli scatti nel suono")))
    return False


def mostra(funzione, titolo="Prova console organista"):
    """Finestra a schermo intero che disegna con `funzione`; si chiude con Esc o dopo 5 minuti."""
    finestra = Gtk.Window(title=titolo)
    finestra.connect("destroy", Gtk.main_quit)
    finestra.connect("key-press-event", lambda w, e: e.keyval == 0xff1b and Gtk.main_quit())
    area = Gtk.DrawingArea()
    area.connect("draw", funzione)
    finestra.add(area)
    finestra.fullscreen()
    finestra.show_all()
    GLib.timeout_add_seconds(300, Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    mostra(disegna)
