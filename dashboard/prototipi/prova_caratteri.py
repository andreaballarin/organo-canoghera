#!/usr/bin/env python3
# Prova di caratteri e colori della console organista: schermata statica, dati finti.
# Si chiude con Esc o dopo 5 minuti. Python 3.5 + GTK 3.18 (niente f-string).
import math
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

FONT = "DejaVu Sans"
SFONDO = (0.07, 0.08, 0.10)
TESTO = (0.92, 0.92, 0.88)
TENUE = (0.55, 0.57, 0.60)
VERDE = (0.20, 0.72, 0.35)
GIALLO = (0.95, 0.75, 0.15)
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


def disegna(widget, cr):
    w = widget.get_allocated_width()
    h = widget.get_allocated_height()
    cr.set_source_rgb(*SFONDO)
    cr.paint()

    # Stato generale (64 px)
    cr.set_source_rgb(*VERDE)
    cr.arc(70, 75, 24, 0, 2 * math.pi)
    cr.fill()
    testo(cr, 120, 98, "ORGANO PRONTO", 64, VERDE, True)
    testo(cr, w - 620, 92, "velesovo4 · rete · 15:47", 34, TENUE)
    cr.set_source_rgb(0.25, 0.27, 0.30)
    cr.rectangle(40, 140, w - 80, 2)
    cr.fill()

    # Registri accesi (34 px)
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

    # Spettro (30 bande a 1/3 d'ottava, valori finti)
    top, base = 620, 900
    cr.set_source_rgb(0.25, 0.27, 0.30)
    cr.rectangle(40, top - 40, w - 80, 2)
    cr.fill()
    testo(cr, 60, top - 4, "SPETTRO", 26, TENUE, True)
    larghezza = (1000 - 60) / 30.0
    for i in range(30):
        v = 0.25 + 0.6 * math.exp(-((i - 9) / 7.0) ** 2) + 0.1 * math.sin(i * 1.7)
        hb = max(6, v * (base - top - 30))
        cr.set_source_rgb(0.30, 0.55 + 0.3 * v, 0.85)
        cr.rectangle(60 + i * larghezza, base - hb, larghezza - 6, hb)
        cr.fill()
    for i, etichetta in ((0, "20 Hz"), (10, "200 Hz"), (20, "2 kHz"), (29, "20 kHz")):
        testo(cr, 60 + i * larghezza - 10, base + 32, etichetta, 22, TENUE)

    # Livelli e stato periferiche
    x0 = 1100
    testo(cr, x0, top - 4, "LIVELLI", 26, TENUE, True)
    for j, (canale, val, db) in enumerate((("L", 0.78, "−6 dB"), ("R", 0.70, "−8 dB"))):
        yy = top + 40 + j * 70
        testo(cr, x0, yy + 30, canale, 30, TESTO, True)
        for k in range(20):
            acceso = k < val * 20
            colore = (GIALLO if k >= 16 else VERDE) if acceso else (0.18, 0.20, 0.22)
            cr.set_source_rgb(*colore)
            cr.rectangle(x0 + 50 + k * 26, yy, 22, 36)
            cr.fill()
        testo(cr, x0 + 590, yy + 30, db, 28, TESTO)
    testo(cr, x0, top + 230, "CLIP 0", 28, TESTO)
    testo(cr, x0 + 180, top + 230, "CUFFIE —", 28, TESTO)
    testo(cr, x0, top + 290, "MIDI", 28, TENUE, True)
    for k, (nome, ok) in enumerate((("III", True), ("II", True), ("I", True), ("P", False))):
        xx = x0 + 120 + k * 110
        cr.set_source_rgb(*(VERDE if ok else TENUE))
        cr.arc(xx, top + 280, 12, 0, 2 * math.pi)
        cr.fill()
        testo(cr, xx + 20, top + 290, nome, 28, TESTO)

    # Eventi (24 px)
    cr.set_source_rgb(0.25, 0.27, 0.30)
    cr.rectangle(40, h - 110, w - 80, 2)
    cr.fill()
    x = 60
    for colore, s in ((VERDE, "✓ 15:02 master collegato"), (VERDE, "✓ 15:03 organo caricato"),
                      (GIALLO, "⚠ 15:40 3 xrun in 1 minuto")):
        x += testo(cr, x, h - 50, s, 26, colore) + 70
    testo(cr, w - 460, h - 50, "PROVA CARATTERI · Esc per chiudere", 20, TENUE)
    return False


finestra = Gtk.Window(title="Prova console organista")
finestra.connect("destroy", Gtk.main_quit)
finestra.connect("key-press-event", lambda w, e: e.keyval == 0xff1b and Gtk.main_quit())
area = Gtk.DrawingArea()
area.connect("draw", disegna)
finestra.add(area)
finestra.fullscreen()
finestra.show_all()
GLib.timeout_add_seconds(300, Gtk.main_quit)
Gtk.main()
