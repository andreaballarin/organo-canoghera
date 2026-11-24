#!/usr/bin/env python3
# Ascoltatore dello stato dei registri (piano_dashboard.md §4-5, fase 2).
# GrandOrgue manda su "Midi Through" (canale 16) un evento a ogni cambio: nota N = registro N,
# 60+N = unione N, 70+N = tremolo N (velocity > 0 acceso, 0 spento), CC N = cassa espressiva N.
# Al caricamento di un organo manda lo stato completo: solo dopo averlo ricevuto tutto lo stato è
# "noto". Fino ad allora, e dopo ogni riavvio di GrandOrgue o di questo processo, è "non noto".
# Scrive lo stato in RAM ($XDG_RUNTIME_DIR/organo/registri), letto dalla schermata dell'organo.
# Lanciato da startup.sh prima di GrandOrgue. Solo lettura: non manda niente a GrandOrgue.
# Python 3.5 (niente f-string).
# Autore: Andrea Ballarin
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seq      # noqa: E402

CANALE = 16
MIDI_THROUGH = (14, 0)
CARTELLA = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "organo")
STATO = os.path.join(CARTELLA, "registri")
NOMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nomi_registri.tsv")
BATTITO = 2     # secondi: anche senza cambi riscrive il file, così la schermata sa che è vivo


def adesso():
    with open("/proc/uptime") as f:
        return float(f.read().split()[0])


def log(msg):
    print(time.strftime("%F %T"), "registri:", msg, flush=True)


def chiavi_attese():
    with open(NOMI, encoding="utf-8") as f:
        return {r.split("\t")[0] for r in f if r.strip() and not r.startswith("#")}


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


def chiave(tipo, numero):
    if tipo == "cc":
        return "E%d" % numero
    if numero > 70:
        return "T%d" % (numero - 70)
    if numero > 60:
        return "U%d" % (numero - 60)
    return "S%d" % numero


def scrivi(valori, attese, pid):
    noto = attese <= set(valori)
    righe = ["noto=%d" % noto, "ricevuti=%d" % len(valori), "attesi=%d" % len(attese),
             "grandorgue=%s" % (pid or ""), "battito=%.1f" % adesso()]
    righe += ["%s=%d" % kv for kv in sorted(valori.items())]
    with open(STATO + ".tmp", "w") as f:
        f.write("\n".join(righe) + "\n")
    os.replace(STATO + ".tmp", STATO)
    return noto


def main():
    os.makedirs(CARTELLA, exist_ok=True)
    attese = chiavi_attese()
    porta = seq.Porta("organo-registri", solo_ricezione=True)
    porta.collega_da(*MIDI_THROUGH)
    log("in ascolto su Midi Through, %d elementi attesi" % len(attese))
    valori, pid, noto, ultimo = {}, None, False, 0
    while True:
        cambiato = False
        for _, tipo, canale, numero, valore, _src in porta.ricevi(1.0):
            if canale == CANALE:
                valori[chiave(tipo, numero)] = valore if tipo == "cc" else int(valore > 0)
                cambiato = True
        if porta.persi:     # coda traboccata: qualche evento è perso, lo stato non è più affidabile
            log("eventi persi: stato non noto fino al prossimo caricamento")
            porta.persi = 0
            valori.clear()
            cambiato = True
        p = pid_grandorgue()
        if p != pid:        # GrandOrgue riavviato o chiuso: si aspetta la nuova raffica
            log("GrandOrgue %s: stato azzerato" % (p or "chiuso"))
            pid, valori = p, {}
            cambiato = True
        t = adesso()
        if cambiato or t - ultimo >= BATTITO:
            n = scrivi(valori, attese, pid)
            if n != noto:
                log("stato %s (%d/%d)" % ("noto" if n else "non noto", len(valori), len(attese)))
                noto = n
            ultimo = t


if __name__ == "__main__":
    main()
