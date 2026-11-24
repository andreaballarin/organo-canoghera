# "Registra e ascolta" dentro la schermata dell'organo (piano_registra_ascolta.md, passo 4).
# Barra rossa/blu con "Ferma" durante registrazione e ascolto, pannello "Registra e ascolta"
# (registra, elenco dei brani, ascolta, nome, categoria, elimina) e vista "Suona un brano" per
# chi non è l'organista. I comandi partono come processi brani.py a sé: la schermata non si blocca
# mai e, se si chiude, registrazione e ascolto continuano.
# Usato da splash.py come classe base (testo, larghezza, area, win vengono da lì). Python 3.5.
# Autore: Andrea Ballarin
import os
import subprocess

from gi.repository import Gdk

import brani

BRANI_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brani.py")
LOG_BRANI = os.path.expanduser("~/.log/organo/brani.log")
# stessi colori di splash.py
TESTO, TENUE, LINEA = (0.92, 0.92, 0.88), (0.55, 0.57, 0.60), (0.25, 0.27, 0.30)
ROSSO, BLU, VERDE, GRIGIO = (0.92, 0.30, 0.25), (0.35, 0.65, 0.95), (0.20, 0.72, 0.35), (0.60, 0.62, 0.65)
FONDO_PULSANTE, FONDO_SCELTO = (0.18, 0.20, 0.22), (0.16, 0.20, 0.27)
COLORI = dict(brani.CATEGORIE)
RIGA = 72               # altezza di una riga dell'elenco


def mmss(s):
    s = max(0, int(s))
    return "%d:%02d" % (s // 60, s % 60)


class RegistraUI:
    def init_registra(self):
        self.vista = "principale"       # principale / pannello / categoria / nome / suona
        self.zone = []                  # (x, y, larghezza, altezza, azione) dei pulsanti disegnati
        self.reg = {"stato": "fermo"}
        self.elenco_brani, self.brani_t = [], -99
        self.scelto = None
        self.elimina_da = None          # secondo clic su Elimina entro 5 s = conferma
        self.filtro = None              # None = tutti, "" = da ordinare, oppure una categoria
        self.pagina = 0
        self.momento = None             # categoria scelta in "Suona un brano"
        self.nome = ""
        self.reg_da = None
        self.reg_noto = False
        self.area.set_can_focus(True)
        self.area.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.area.connect("key-press-event", self.tasto)
        self.comando("ripara")          # mai mostrare un'azione che non esiste più

    # --- Comandi ----------------------------------------------------------------
    def comando(self, *args):
        with open(LOG_BRANI, "a") as out:
            subprocess.Popen(["python3", BRANI_PY] + [str(a) for a in args], stdout=out, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True)
        self.brani_t = -99

    def vai(self, vista):
        if self.vista == "nome" and vista != "nome":
            self.win.set_accept_focus(False)      # la tastiera torna libera
        self.vista, self.pagina, self.elimina_da = vista, 0, None
        if vista == "nome":
            self.win.set_accept_focus(True)
            self.win.present()
            self.area.grab_focus()
        self.area.queue_draw()

    def elimina(self, t):
        if self.elimina_da is not None:
            brani.elimina(self.scelto)
            self.scelto, self.elimina_da, self.brani_t = None, None, -99
        else:
            self.elimina_da = t

    def salva_nome(self):
        if self.scelto and self.nome.strip():
            brani.rinomina(self.scelto, self.nome)
        self.brani_t = -99
        self.vai("pannello")

    def tasto(self, widget, ev):
        if self.vista != "nome":
            return False
        nome = Gdk.keyval_name(ev.keyval)
        if nome in ("Return", "KP_Enter"):
            self.salva_nome()
        elif nome == "Escape":
            self.vai("pannello")
        elif nome == "BackSpace":
            self.nome = self.nome[:-1]
        else:
            c = Gdk.keyval_to_unicode(ev.keyval)
            if c >= 32 and len(self.nome) < 50:
                self.nome += chr(c)
        self.area.queue_draw()
        return True

    # --- Modello ----------------------------------------------------------------
    def aggiorna_registra(self, t, m, noto, adesso):
        """Legge lo stato del registratore; durante registrazione e ascolto cambia la barra in alto."""
        self.reg = r = brani.leggi_stato()
        self.reg_noto = noto
        st = r.get("stato")
        if self.vista != "principale" and t - self.brani_t > 2:
            self.elenco_brani, self.brani_t = brani.elenco(), t
        if st == "registra":
            if self.reg_da is None:
                self.reg_da = t
            elif self.vista == "pannello" and t - self.reg_da > 5:
                self.vai("principale")    # dopo 5 s l'organista vede di nuovo i suoi registri
        else:
            self.reg_da = None
        if self.elimina_da is not None and t - self.elimina_da > 5:
            self.elimina_da = None
        trascorso = adesso - r.get("inizio", adesso)
        if st == "registra":
            m.update(titolo="REGISTRAZIONE IN CORSO " + mmss(trascorso), colore=ROSSO)   # il pallino è già a sinistra
        elif st == "finalizza":
            m.update(titolo="Salvataggio della registrazione…", colore=ROSSO)
        elif st == "ascolta":
            m.update(titolo="▶ %s · %s / %s" % (r.get("titolo", ""), mmss(trascorso), mmss(r.get("durata", 0))),
                     colore=BLU)
        elif st == "ripristino":
            m.update(titolo="Ripristino dei registri…", colore=BLU)
        elif st == "errore":
            m.update(titolo="I REGISTRI NON SONO TORNATI COME PRIMA", colore=ROSSO,
                     riquadro=(["Premi Annulla sulla console.",
                                "Poi richiama la combinazione che ti serve.",
                                "Quando hai finito, premi «Ho sistemato» in alto."],
                               "Elementi non confermati: %s" % r.get("non_confermati", "?")))
        firma_brani = tuple((d["numero"], d["titolo"], d.get("categoria")) for d in self.elenco_brani)
        m["registra"] = (self.vista, st, int(trascorso), r.get("messaggio"), firma_brani, self.scelto,
                         self.elimina_da is not None, self.filtro, self.pagina, self.momento, self.nome, noto)

    def occupato(self):
        """Motivo per cui non si può registrare né ascoltare, oppure None."""
        st = self.reg.get("stato")
        if st == "errore":
            return "prima sistema i registri"
        if st not in ("fermo", None):
            return "c'è già un'azione in corso"
        if not self.reg_noto:
            return "attendi il caricamento dell'organo"
        return None

    # --- Disegno ----------------------------------------------------------------
    def pulsante(self, cr, x, y, larg, alt, testo, colore, azione, size=36, pieno=False, attivo=True):
        cr.set_source_rgb(*(colore if pieno and attivo else FONDO_PULSANTE))
        cr.rectangle(x, y, larg, alt)
        cr.fill()
        cr.set_source_rgb(*(colore if attivo else LINEA))
        cr.set_line_width(3)
        cr.rectangle(x, y, larg, alt)
        cr.stroke()
        tl = self.larghezza(cr, testo, size, True)
        self.testo(cr, x + (larg - tl) / 2, y + alt / 2 + size * 0.36, testo, size,
                   (TESTO if pieno or colore == TENUE else colore) if attivo else LINEA, True)
        if attivo:
            self.zone.append((x, y, larg, alt, azione))

    def pulsanti_intestazione(self, cr, w):
        """"Ferma" (o "Ho sistemato") in alto a destra; True se c'è, così splash.py non scrive la chiesa."""
        st = self.reg.get("stato")
        if st in ("registra", "ascolta"):
            self.pulsante(cr, w - 340, 22, 290, 96, "■  Ferma", ROSSO if st == "registra" else BLU,
                          lambda: self.comando("ferma"), 40, pieno=True)
            return True
        if st == "errore":
            self.pulsante(cr, w - 380, 22, 330, 96, "Ho sistemato", VERDE, lambda: self.comando("azzera"), 36)
            return True
        return st in ("finalizza", "ripristino")

    def pulsanti_principale(self, cr, w, h):
        """In basso a destra, accanto a "Chiudi"."""
        y = h - 134
        self.pulsante(cr, w - 50 - 260 - 20 - 350, y, 350, 84, "Registra e ascolta", ROSSO,
                      lambda: self.vai("pannello"), 32)
        self.pulsante(cr, w - 50 - 260 - 20 - 350 - 20 - 320, y, 320, 84, "Suona un brano", BLU,
                      lambda: self.vai("suona"), 32)

    def disegna_registra(self, cr, w, h, t):
        """Pannello "Registra e ascolta" (con le sotto-viste categoria e nome)."""
        st, motivo = self.reg.get("stato"), self.occupato()
        self.testo(cr, 60, 215, "REGISTRA E ASCOLTA", 30, TENUE, True)
        if st == "registra":
            self.pulsante(cr, 60, 250, 480, 150, "■  FERMA E SALVA", ROSSO, lambda: self.comando("ferma"),
                          40, pieno=True)
        elif st == "finalizza":
            self.pulsante(cr, 60, 250, 480, 150, "Salvataggio…", ROSSO, None, 40, attivo=False)
        else:
            self.pulsante(cr, 60, 250, 480, 150, "●  REGISTRA", ROSSO, lambda: self.comando("registra"), 44,
                          attivo=motivo is None)
            if motivo:
                self.testo(cr, 60, 440, motivo, 26, GRIGIO)
        self.testo(cr, 60, 490, "Registra tutto: note, registri", 26, TENUE)
        self.testo(cr, 60, 526, "e combinazioni.", 26, TENUE)
        if self.reg.get("messaggio"):
            self.testo(cr, 60, 600, self.taglia(cr, self.reg["messaggio"], 22, 500), 22, TENUE)

        xr, lw = 620, w - 620 - 60
        if self.vista == "categoria":
            return self.disegna_categorie(cr, xr, lw)
        if self.vista == "nome":
            return self.disegna_nome(cr, xr, lw, h)

        # Elenco dei brani, filtrabile
        self.testo(cr, xr, 215, "BRANI", 30, TENUE, True)
        etichette = [None, ""] + [c for c, _ in brani.CATEGORIE]
        nome_filtro = {None: "tutti", "": "da ordinare"}.get(self.filtro, self.filtro)

        def prossimo_filtro():
            self.filtro = etichette[(etichette.index(self.filtro) + 1) % len(etichette)]
            self.pagina = 0
        self.pulsante(cr, xr + 160, 176, 380, 58, "Mostra: " + nome_filtro, TENUE, prossimo_filtro, 24)
        lista = [d for d in self.elenco_brani if self.filtro is None or (d.get("categoria") or "") == self.filtro]
        y0, y_fine = 260, h - 320
        per_pagina = max(1, (y_fine - y0) // RIGA)
        pagine = max(1, (len(lista) + per_pagina - 1) // per_pagina)
        self.pagina = min(self.pagina, pagine - 1)
        if pagine > 1:
            self.pulsante(cr, xr + lw - 190, 176, 85, 58, "▲", TENUE, lambda: setattr(self, "pagina", self.pagina - 1),
                          28, attivo=self.pagina > 0)
            self.pulsante(cr, xr + lw - 90, 176, 85, 58, "▼", TENUE, lambda: setattr(self, "pagina", self.pagina + 1),
                          28, attivo=self.pagina < pagine - 1)
        if not lista:
            self.testo(cr, xr, y0 + 50, "Nessun brano." if self.filtro is None else "Nessun brano qui.", 30, GRIGIO)
        for i, d in enumerate(lista[self.pagina * per_pagina:(self.pagina + 1) * per_pagina]):
            y = y0 + i * RIGA
            if d["numero"] == self.scelto:
                cr.set_source_rgb(*FONDO_SCELTO)
                cr.rectangle(xr - 10, y, lw + 10, RIGA - 6)
                cr.fill()
            self.testo(cr, xr + 10, y + 46, ("▸ " if d["numero"] == self.scelto else "  ") +
                       self.taglia(cr, d["titolo"], 30, lw - 640), 30, TESTO)
            cat = d.get("categoria")
            cr.set_source_rgb(*(COLORI.get(cat, LINEA)))
            cr.rectangle(xr + lw - 610, y + 18, 190, 36)
            cr.fill()
            self.testo(cr, xr + lw - 600, y + 45, cat or "da ordinare", 22, (0.07, 0.08, 0.10) if cat else TESTO, True)
            data = d.get("data", "")[8:10] + "/" + d.get("data", "")[5:7] + "  " + d.get("data", "")[11:16]
            self.testo(cr, xr + lw - 400, y + 45, data, 24, TENUE)
            self.testo(cr, xr + lw - 110, y + 45, mmss(d.get("durata", 0)), 24, TENUE)
            self.zone.append((xr - 10, y, lw + 10, RIGA - 6, lambda n=d["numero"]: setattr(self, "scelto", n)))

        # Pulsanti sotto l'elenco
        y, alt = h - 290, 110
        c = self.scelto is not None and any(d["numero"] == self.scelto for d in self.elenco_brani)
        if st == "ascolta":
            self.pulsante(cr, xr, y, 330, alt, "■  FERMA", BLU, lambda: self.comando("ferma"), 38, pieno=True)
        else:
            self.pulsante(cr, xr, y, 330, alt, "▶  ASCOLTA", BLU, lambda: self.comando("ascolta", self.scelto), 38,
                          attivo=c and motivo is None)
        self.pulsante(cr, xr + 350, y, 220, alt, "Nome", TENUE, self.inizia_nome, 34, attivo=c and st != "ascolta")
        self.pulsante(cr, xr + 590, y, 280, alt, "Categoria", TENUE, lambda: self.vai("categoria"), 34,
                      attivo=c and st != "ascolta")
        conferma = self.elimina_da is not None
        self.pulsante(cr, xr + lw - 300, y + 20, 300, alt - 40, "Conferma: elimina" if conferma else "Elimina",
                      ROSSO, lambda: self.elimina(t), 26, pieno=conferma, attivo=c and st != "ascolta")

    def inizia_nome(self):
        self.nome = brani.info(self.scelto)["titolo"]
        self.vai("nome")

    def disegna_categorie(self, cr, xr, lw):
        self.testo(cr, xr, 215, "MOMENTO DELLA CELEBRAZIONE", 30, TENUE, True)
        scelte = [(c, col) for c, col in brani.CATEGORIE] + [(None, LINEA)]
        larg = (lw - 40) // 3

        def scegli(cat):
            brani.cambia_categoria(self.scelto, cat)
            self.brani_t = -99
            self.vai("pannello")
        for i, (cat, col) in enumerate(scelte):
            x, y = xr + (i % 3) * (larg + 20), 260 + (i // 3) * 140
            self.pulsante(cr, x, y, larg, 120, cat or "Da ordinare", col if cat else TENUE,
                          lambda c=cat: scegli(c), 34)
        self.pulsante(cr, xr, 260 + 3 * 140 + 20, 300, 100, "Annulla", TENUE, lambda: self.vai("pannello"), 32)

    def disegna_nome(self, cr, xr, lw, h):
        self.testo(cr, xr, 215, "NOME DEL BRANO", 30, TENUE, True)
        cr.set_source_rgb(*FONDO_PULSANTE)
        cr.rectangle(xr, 270, lw, 110)
        cr.fill()
        cr.set_source_rgb(*BLU)
        cr.set_line_width(3)
        cr.rectangle(xr, 270, lw, 110)
        cr.stroke()
        self.testo(cr, xr + 30, 342, self.nome + "▏", 44, TESTO)
        self.testo(cr, xr, 430, "Scrivi il nome con la tastiera, poi premi Invio oppure «Salva».", 26, TENUE)
        self.pulsante(cr, xr, 480, 300, 110, "Salva", VERDE, self.salva_nome, 36, pieno=True)
        self.pulsante(cr, xr + 320, 480, 300, 110, "Annulla", TENUE, lambda: self.vai("pannello"), 34)

    def disegna_suona(self, cr, w, h):
        """Vista per chi non è l'organista: momenti a sinistra, brani come riquadri a destra."""
        motivo = self.occupato()
        con_cat = [d for d in self.elenco_brani if d.get("categoria")]
        conti = {}
        for d in con_cat:
            conti[d["categoria"]] = conti.get(d["categoria"], 0) + 1
        momenti = [(c, col) for c, col in brani.CATEGORIE if c in conti]
        self.testo(cr, 60, 215, "SUONA UN BRANO", 30, TENUE, True)
        if not momenti:
            self.testo(cr, 60, 300, "Nessun brano pronto.", 36, GRIGIO)
            self.testo(cr, 60, 350, "L'organista deve registrarlo e dargli un momento della celebrazione.", 26, TENUE)
            return
        if self.momento not in conti:
            self.momento = momenti[0][0]
        for i, (c, col) in enumerate(momenti):
            y = 250 + i * 115
            self.pulsante(cr, 60, y, 440, 100, "%s  (%d)" % (c, conti[c]), col, lambda c=c: setattr(self, "momento", c),
                          32, pieno=c == self.momento)
        xr, lw = 560, w - 560 - 60
        lista = [d for d in con_cat if d["categoria"] == self.momento]
        larg, alt = (lw - 30) // 2, 150
        for i, d in enumerate(lista[:6]):
            x, y = xr + (i % 2) * (larg + 30), 250 + (i // 2) * (alt + 25)
            attivo = motivo is None
            cr.set_source_rgb(*FONDO_PULSANTE)
            cr.rectangle(x, y, larg, alt)
            cr.fill()
            cr.set_source_rgb(*(BLU if attivo else LINEA))
            cr.new_path()
            cr.arc(x + 75, y + alt / 2, 45, 0, 6.2832)
            cr.fill()
            self.testo(cr, x + 58, y + alt / 2 + 16, "▶", 44, (0.07, 0.08, 0.10), True)
            self.testo(cr, x + 145, y + 68, self.taglia(cr, d["titolo"], 34, larg - 165), 34, TESTO if attivo else LINEA,
                       True)
            self.testo(cr, x + 145, y + 112, mmss(d.get("durata", 0)), 26, TENUE)
            if attivo:
                def suona(n=d["numero"]):
                    self.comando("ascolta", n)
                    self.vai("principale")
                self.zone.append((x, y, larg, alt, suona))
        if len(lista) > 6:
            self.testo(cr, xr, 250 + 3 * (alt + 25) + 10, "e altri %d brani: chiedi all'organista." % (len(lista) - 6),
                       24, TENUE)
        if motivo:
            self.testo(cr, xr, h - 200, "Non si può suonare adesso: " + motivo + ".", 28, GRIGIO)
