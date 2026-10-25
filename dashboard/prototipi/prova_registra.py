#!/usr/bin/env python3
# Prototipo delle schermate di "Registra e ascolta" (piano_registra_ascolta.md) sopra la
# dashboard approvata (prova_caratteri.py): schermate statiche, dati finti.
# Uso: prova_registra.py dashboard | pannello | categoria | registrazione | registra_dashboard |
#                        riproduzione | semplice        (Esc per chiudere)
# Python 3.5 + GTK 3.18 (niente f-string).
# Autore: Andrea Ballarin
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prova_caratteri import (ACCESO, LINEA, ROSSO, SFONDO, TENUE, TESTO, VERDE,   # noqa: E402
                             colonna_destra, eventi, intestazione, linea, mostra, registri, spettro, testo)

MODO = sys.argv[1] if len(sys.argv) > 1 else "dashboard"
BLU = (0.35, 0.65, 0.95)
BIANCO = (1.0, 1.0, 1.0)
GRIGIO_PULSANTE = (0.18, 0.20, 0.22)

# Categorie = momenti della celebrazione; "Da ordinare" = registrazioni nuove, non viste dal prete
CATEGORIE = [
    ("Ingresso", (0.30, 0.75, 0.65)),
    ("Offertorio", (0.95, 0.75, 0.25)),
    ("Comunione", (0.70, 0.55, 0.95)),
    ("Meditazione", (0.40, 0.65, 0.95)),
    ("Uscita", (0.95, 0.55, 0.25)),
    ("Esequie", (0.70, 0.70, 0.75)),
]
COLORE = dict(CATEGORIE)

BRANI = [  # nome, categoria (None = da ordinare), data, durata
    ("Preludio in Fa", "Ingresso", "25/10", "3:40"),
    ("Registrazione 12", None, "24/10", "1:12"),
    ("Registrazione 11", None, "24/10", "0:48"),
    ("Salmo responsoriale", "Meditazione", "20/10", "2:05"),
    ("Uscita – Toccata", "Uscita", "19/10", "4:22"),
    ("Ave verum", "Comunione", "18/10", "2:40"),
]
COMUNIONE = [("Ave verum", "2:40", "18/10"), ("Panis angelicus", "3:10", "12/10"), ("Adoro te devote", "2:05", "5/10")]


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


def etichetta(cr, x, y, categoria):
    """Etichetta colorata della categoria (o "da ordinare")."""
    colore = COLORE.get(categoria, TENUE)
    scritta = categoria or "da ordinare"
    cr.select_font_face("DejaVu Sans", 0, 0)
    cr.set_font_size(24)
    largo = cr.text_extents(scritta)[4]
    cr.set_source_rgb(*colore)
    cr.set_line_width(2)
    cr.rectangle(x, y - 28, largo + 28, 38)
    cr.stroke()
    testo(cr, x + 14, y, scritta, 24, colore)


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
        barra(cr, w, BLU, (0.08, 0.14, 0.22), "▶  Ave verum", "1:23 / 2:40", 83 / 160.0)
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
    cr.rectangle(w - 1020, h - 108, 1020, 108)
    cr.fill()
    if stato == "riproduzione":
        testo(cr, w - 900, h - 50, "Se suoni la console, il brano si ferma da solo.", 24, TENUE)
    elif stato == "registra_dashboard":
        testo(cr, w - 900, h - 50, "Registra note, registri, combinazioni e casse.", 24, TENUE)
    else:
        pulsante(cr, w - 1000, h - 100, 400, 84, "▶  Suona un brano", GRIGIO_PULSANTE, TESTO, BLU, 34)
        pulsante(cr, w - 570, h - 100, 520, 84, "●  Registra e ascolta", GRIGIO_PULSANTE, TESTO, TENUE, 34)


def pannello(cr, w, h, stato):
    if stato == "registrazione":
        barra(cr, w, ROSSO, (0.24, 0.07, 0.06), "●  REGISTRAZIONE IN CORSO", "00:03")
    else:
        testo(cr, 60, 98, "REGISTRA E ASCOLTA", 60, TESTO, True)
        pulsante(cr, w - 320, 30, 270, 84, "Chiudi", GRIGIO_PULSANTE, TESTO, TENUE, 38)
    linea(cr, 140, w)

    # Colonna sinistra: registrazione
    if stato == "registrazione":
        testo(cr, 90, 300, "00:03", 120, ROSSO, True)
        pulsante(cr, 90, 360, 600, 200, "■  FERMA E SALVA", ROSSO, BIANCO, size=52)
        testo(cr, 90, 630, "Stai registrando: note, registri,", 30, TESTO)
        testo(cr, 90, 672, "combinazioni e casse espressive.", 30, TESTO)
        testo(cr, 90, 760, "Tra 2 secondi torni alla console:", 28, TENUE)
        testo(cr, 90, 798, "la barra rossa in alto resta visibile.", 28, TENUE)
    else:
        pulsante(cr, 90, 230, 600, 220, "●  REGISTRA", (0.45, 0.11, 0.09), BIANCO, ROSSO, 60)
        testo(cr, 90, 520, "Registra tutto: note, registri,", 30, TESTO)
        testo(cr, 90, 562, "combinazioni e casse espressive.", 30, TESTO)
        testo(cr, 90, 640, "✓ Registri pronti", 30, VERDE)
    cr.set_source_rgb(*LINEA)
    cr.rectangle(760, 180, 2, h - 330)
    cr.fill()

    # Colonna destra: elenco dei brani con la categoria
    x0, larg = 810, w - 870
    spento = stato == "registrazione"
    testo(cr, x0, 215, "BRANI", 30, TENUE, True)
    if not spento:
        pulsante(cr, x0 + larg - 330, 172, 330, 60, "Mostra: tutti  ▾", GRIGIO_PULSANTE, TESTO, TENUE, 26)
    y = 250
    for i, (nome, cat, data, durata) in enumerate(BRANI[:5]):
        scelto = i == 0 and not spento
        if scelto:
            cr.set_source_rgb(0.13, 0.20, 0.30)
            cr.rectangle(x0, y, larg, 92)
            cr.fill()
            cr.set_source_rgb(*BLU)
            cr.rectangle(x0, y, 8, 92)
            cr.fill()
        colore = TENUE if spento else (ACCESO if scelto else TESTO)
        testo(cr, x0 + 34, y + 60, nome, 38, colore, scelto)
        if not spento:
            etichetta(cr, x0 + larg - 560, y + 58, cat)
        testo(cr, x0 + larg - 280, y + 58, data, 30, TENUE)
        testo(cr, x0 + larg - 120, y + 60, durata, 36, TENUE if spento else TESTO)
        y += 100
    if spento:
        testo(cr, x0, y + 40, "Durante la registrazione l'elenco non si usa.", 28, TENUE)
    else:
        testo(cr, x0 + 34, y + 30, "▼  altri brani più sotto: scorri con la rotellina", 26, TENUE)
        yb = h - 240
        pulsante(cr, x0, yb, 340, 110, "▶  ASCOLTA", BLU, (0.05, 0.08, 0.12), size=40)
        pulsante(cr, x0 + 360, yb, 210, 110, "✎  Nome", GRIGIO_PULSANTE, TESTO, TENUE, 34)
        pulsante(cr, x0 + 590, yb, 280, 110, "Categoria", GRIGIO_PULSANTE, TESTO, TENUE, 34)
        pulsante(cr, x0 + 890, yb, 170, 110, "Elimina", SFONDO, ROSSO, ROSSO, 32)
        testo(cr, x0, h - 70, "Durante l'ascolto, se suoni la console il brano si ferma da solo.", 26, TENUE)


def scegli_categoria(cr, w, h):
    """Dopo "Categoria": scelta del momento con pulsanti grandi, al posto dell'elenco."""
    testo(cr, 60, 98, "CATEGORIA DEL BRANO", 60, TESTO, True)
    pulsante(cr, w - 320, 30, 270, 84, "Annulla", GRIGIO_PULSANTE, TESTO, TENUE, 38)
    linea(cr, 140, w)
    testo(cr, 90, 250, "In che momento si suona «Registrazione 12»?", 44, TESTO)
    testo(cr, 90, 305, "Solo i brani con un momento compaiono in «Suona un brano».", 28, TENUE)
    larg, alt = 540, 160
    for i, (nome, colore) in enumerate(CATEGORIE):
        x = 90 + (i % 3) * (larg + 40)
        y = 370 + (i // 3) * (alt + 40)
        pulsante(cr, x, y, larg, alt, nome, (colore[0] * 0.3, colore[1] * 0.3, colore[2] * 0.3), colore, colore, 48)
    pulsante(cr, 90, 370 + 2 * (alt + 40), larg, 110, "Da ordinare", SFONDO, TENUE, TENUE, 36)
    testo(cr, 90 + larg + 40, 370 + 2 * (alt + 40) + 68, "(non compare al prete)", 28, TENUE)


def semplice(cr, w, h):
    """"Suona un brano": vista per chi non è l'organista. Momento → brano → suona."""
    testo(cr, 60, 98, "SUONA UN BRANO", 60, TESTO, True)
    pulsante(cr, w - 320, 30, 270, 84, "Chiudi", GRIGIO_PULSANTE, TESTO, TENUE, 38)
    linea(cr, 140, w)
    conteggi = {"Ingresso": 3, "Offertorio": 2, "Comunione": 3, "Meditazione": 1, "Uscita": 2, "Esequie": 2}
    for i, (nome, colore) in enumerate(CATEGORIE):
        y = 180 + i * 125
        scelto = nome == "Comunione"
        sfondo = (colore[0] * 0.35, colore[1] * 0.35, colore[2] * 0.35) if scelto else GRIGIO_PULSANTE
        cr.set_source_rgb(*sfondo)
        cr.rectangle(60, y, 470, 105)
        cr.fill()
        cr.set_source_rgb(*colore)
        cr.rectangle(60, y, 12, 105)
        cr.fill()
        testo(cr, 100, y + 66, nome, 42, colore if scelto else TESTO, True)
        testo(cr, 450, y + 66, str(conteggi[nome]), 34, TENUE)
    x0 = 590
    colore = COLORE["Comunione"]
    testo(cr, x0, 225, "COMUNIONE", 44, colore, True)
    testo(cr, x0, 275, "Clicca un brano: parte subito. Per fermarlo, FERMA in alto.", 28, TENUE)
    larg, alt = 610, 230
    for i, (nome, durata, data) in enumerate(COMUNIONE):
        x = x0 + (i % 2) * (larg + 40)
        y = 320 + (i // 2) * (alt + 40)
        cr.set_source_rgb(*GRIGIO_PULSANTE)
        cr.rectangle(x, y, larg, alt)
        cr.fill()
        cr.set_source_rgb(*colore)
        cr.arc(x + 110, y + alt / 2, 70, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(*SFONDO)                # triangolo "play"
        cr.move_to(x + 88, y + alt / 2 - 38)
        cr.line_to(x + 88, y + alt / 2 + 38)
        cr.line_to(x + 148, y + alt / 2)
        cr.close_path()
        cr.fill()
        testo(cr, x + 210, y + 105, nome, 44, TESTO, True)
        testo(cr, x + 210, y + 160, durata + "   ·   registrato il " + data, 28, TENUE)
    testo(cr, 60, h - 50, "Il brano suona con l'organo vero, con i suoi registri. Se qualcuno suona la console, si ferma.",
          24, TENUE)


def disegna(widget, cr):
    w = widget.get_allocated_width()
    h = widget.get_allocated_height()
    cr.set_source_rgb(*SFONDO)
    cr.paint()
    if MODO in ("dashboard", "riproduzione", "registra_dashboard"):
        dashboard(cr, w, h, MODO)
    elif MODO == "categoria":
        scegli_categoria(cr, w, h)
    elif MODO == "semplice":
        semplice(cr, w, h)
    else:
        pannello(cr, w, h, MODO)
    return False


if __name__ == "__main__":
    mostra(disegna, "Prova Registra e ascolta")
