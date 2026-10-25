#!/usr/bin/env python3
# Prototipo delle schermate di "Registra e ascolta" (piano_registra_ascolta.md) sopra la
# dashboard approvata (prova_caratteri.py): schermate statiche, dati finti.
# Uso: prova_registra.py dashboard | pannello | registrazione | registra_dashboard | riproduzione
# (Esc per chiudere).
# Python 3.5 + GTK 3.18 (niente f-string).
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prova_caratteri import (ACCESO, LINEA, ROSSO, SFONDO, TENUE, TESTO, VERDE,   # noqa: E402
                             colonna_destra, eventi, intestazione, linea, mostra, registri, spettro, testo)

MODO = sys.argv[1] if len(sys.argv) > 1 else "dashboard"
BLU = (0.35, 0.65, 0.95)
BIANCO = (1.0, 1.0, 1.0)
GRIGIO_PULSANTE = (0.18, 0.20, 0.22)

BRANI = [  # nome, data, ora, durata
    ("Preludio in Fa", "25/10", "10:30", "3:40"),
    ("Registrazione 12", "24/10", "18:02", "1:12"),
    ("Registrazione 11", "24/10", "17:55", "0:48"),
    ("Salmo responsoriale", "20/10", "09:15", "2:05"),
    ("Uscita – Toccata", "19/10", "11:48", "4:22"),
    ("Registrazione 8", "18/10", "18:30", "6:03"),
]


def pulsante(cr, x, y, larg, alt, scritta, sfondo, colore_testo=TESTO, bordo=None, size=40):
    cr.set_source_rgb(*sfondo)
    cr.rectangle(x, y, larg, alt)
    cr.fill()
    if bordo:
        cr.set_source_rgb(*bordo)
        cr.set_line_width(3)
        cr.rectangle(x, y, larg, alt)
        cr.stroke()
    cr.select_font_face("DejaVu Sans", 0, 1)
    cr.set_font_size(size)
    largo = cr.text_extents(scritta)[4]
    testo(cr, x + (larg - largo) / 2, y + alt / 2 + size * 0.36, scritta, size, colore_testo, True)


def barra(cr, w, colore, sfondo, titolo, dettaglio, avanzamento=None):
    """Barra in alto durante registrazione o riproduzione, con "Ferma" sempre visibile."""
    cr.set_source_rgb(*sfondo)
    cr.rectangle(0, 0, w, 140)
    cr.fill()
    x = 60 + testo(cr, 60, 92, titolo, 56, colore, True)
    testo(cr, x + 40, 92, dettaglio, 48, TESTO)
    if avanzamento is not None:
        cr.set_source_rgb(*GRIGIO_PULSANTE)
        cr.rectangle(60, 116, w - 580, 8)
        cr.fill()
        cr.set_source_rgb(*colore)
        cr.rectangle(60, 116, (w - 580) * avanzamento, 8)
        cr.fill()
    pulsante(cr, w - 420, 26, 360, 88, "■  FERMA", colore, BIANCO, size=44)


def dashboard(cr, w, h, stato):
    if stato == "riproduzione":
        barra(cr, w, BLU, (0.08, 0.14, 0.22), "▶  Preludio in Fa", "1:23 / 3:40", 83 / 220.0)
    elif stato == "registra_dashboard":
        barra(cr, w, ROSSO, (0.24, 0.07, 0.06), "●  REGISTRAZIONE IN CORSO", "02:15")
    else:
        intestazione(cr, w, VERDE, "ORGANO PRONTO", 64)
    registri(cr, w)
    linea(cr, 580, w)
    spettro(cr, False)
    colonna_destra(cr, False)
    eventi(cr, w, h, ((VERDE, "✓ 15:02 impianto audio collegato"), (VERDE, "✓ 15:03 organo caricato")))
    cr.set_source_rgb(*SFONDO)                    # al posto della scritta di prova
    cr.rectangle(w - 600, h - 108, 600, 108)
    cr.fill()
    if stato == "riproduzione":
        testo(cr, w - 900, h - 50, "Se suoni la console, il brano si ferma da solo.", 24, TENUE)
    elif stato == "registra_dashboard":
        testo(cr, w - 900, h - 50, "Registra note, registri, combinazioni e casse.", 24, TENUE)
    else:
        pulsante(cr, w - 560, h - 100, 510, 84, "●  Registra e ascolta", GRIGIO_PULSANTE, TESTO, TENUE, 36)


def pannello(cr, w, h, stato):
    if stato == "registrazione":
        barra(cr, w, ROSSO, (0.24, 0.07, 0.06), "●  REGISTRAZIONE IN CORSO", "02:15")
    else:
        testo(cr, 60, 98, "REGISTRA E ASCOLTA", 60, TESTO, True)
        pulsante(cr, w - 320, 30, 270, 84, "Chiudi", GRIGIO_PULSANTE, TESTO, TENUE, 38)
    linea(cr, 140, w)

    # Colonna sinistra: registrazione
    if stato == "registrazione":
        testo(cr, 90, 300, "02:15", 120, ROSSO, True)
        pulsante(cr, 90, 360, 600, 200, "■  FERMA E SALVA", ROSSO, BIANCO, size=52)
        testo(cr, 90, 630, "Stai registrando: note, registri,", 30, TESTO)
        testo(cr, 90, 672, "combinazioni e casse espressive.", 30, TESTO)
        testo(cr, 90, 740, "Il brano si salva quando premi", 28, TENUE)
        testo(cr, 90, 778, "\"Ferma e salva\".", 28, TENUE)
    else:
        pulsante(cr, 90, 230, 600, 220, "●  REGISTRA", (0.45, 0.11, 0.09), BIANCO, ROSSO, 60)
        testo(cr, 90, 520, "Registra tutto: note, registri,", 30, TESTO)
        testo(cr, 90, 562, "combinazioni e casse espressive.", 30, TESTO)
        testo(cr, 90, 640, "✓ Registri pronti", 30, VERDE)
    cr.set_source_rgb(*LINEA)
    cr.rectangle(760, 180, 2, h - 330)
    cr.fill()

    # Colonna destra: elenco dei brani
    x0, larg = 810, w - 870
    spento = stato == "registrazione"
    testo(cr, x0, 215, "BRANI", 30, TENUE, True)
    y = 245
    for i, (nome, data, ora, durata) in enumerate(BRANI[:5]):
        scelto = i == 0 and not spento
        if scelto:
            cr.set_source_rgb(0.13, 0.20, 0.30)
            cr.rectangle(x0, y, larg, 92)
            cr.fill()
            cr.set_source_rgb(*BLU)
            cr.rectangle(x0, y, 8, 92)
            cr.fill()
        colore = TENUE if spento else (ACCESO if scelto else TESTO)
        testo(cr, x0 + 34, y + 60, nome, 40, colore, scelto)
        testo(cr, x0 + larg - 400, y + 58, data + "  " + ora, 30, TENUE)
        testo(cr, x0 + larg - 120, y + 60, durata, 36, TENUE if spento else TESTO)
        y += 100
    altri = len(BRANI) - 5
    if spento:
        testo(cr, x0, y + 40, "Durante la registrazione l'elenco non si usa.", 28, TENUE)
    else:
        if altri > 0:
            testo(cr, x0 + 34, y + 30, "▼  altri brani più sotto: scorri con la rotellina", 26, TENUE)
        yb = h - 240
        pulsante(cr, x0, yb, 420, 110, "▶  ASCOLTA", BLU, (0.05, 0.08, 0.12), size=44)
        pulsante(cr, x0 + 445, yb, 360, 110, "✎  RINOMINA", GRIGIO_PULSANTE, TESTO, TENUE, 38)
        pulsante(cr, x0 + 830, yb, 230, 110, "Elimina", SFONDO, ROSSO, ROSSO, 36)
        testo(cr, x0, h - 70, "Durante l'ascolto, se suoni la console il brano si ferma da solo.", 26, TENUE)


def disegna(widget, cr):
    w = widget.get_allocated_width()
    h = widget.get_allocated_height()
    cr.set_source_rgb(*SFONDO)
    cr.paint()
    if MODO in ("dashboard", "riproduzione", "registra_dashboard"):
        dashboard(cr, w, h, MODO)
    else:
        pannello(cr, w, h, MODO)
    return False


if __name__ == "__main__":
    mostra(disegna, "Prova Registra e ascolta")
