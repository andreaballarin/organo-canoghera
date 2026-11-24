#!/usr/bin/env python3
# Ascoltatore dello stato dei registri (piano_dashboard.md §4-5, fase 2).
# GrandOrgue manda su "Midi Through" (canale 16) un evento a ogni cambio: nota N = registro N,
# 60+N = unione N, 70+N = tremolo N (velocity > 0 acceso, 0 spento), CC N = cassa espressiva N.
# Al caricamento di un organo manda lo stato completo: solo dopo averlo ricevuto tutto lo stato è
# "noto". Fino ad allora, e dopo ogni riavvio di GrandOrgue o di questo processo, è "non noto".
# Scrive lo stato in RAM ($XDG_RUNTIME_DIR/organo/registri), letto dalla schermata dell'organo.
# Ascolta anche i dispositivi MIDI della console (fase 4, test passivo): l'ora della prima nota di
# ogni tastiera, il primo movimento di ogni cassa espressiva e le note tenute troppo a lungo.
# Le note che passano da Midi Through (l'intro) non contano: non vengono dalla console.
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
# Canali MIDI dei tasti di ogni divisione (.cmb di velesovo4; audit_registri, allegato A)
TASTIERE = {5: "PEDALE", 7: "I", 2: "II", 1: "III"}
BLOCCATA = 90   # secondi di nota tenuta oltre i quali la si segnala (un pedale lungo dura meno)


def porte_console():
    """(client, porta) leggibili dei dispositivi MIDI del kernel, esclusi System e Midi Through."""
    out, client = set(), None
    try:
        with open("/proc/asound/seq/clients") as f:
            for r in f:
                if r.startswith("Client"):
                    n = int(r.split()[1])
                    client = n if "[Kernel]" in r and n not in (0, MIDI_THROUGH[0]) else None
                elif client is not None and r.strip().startswith("Port") and "(R" in r:
                    out.add((client, int(r.split()[1])))
    except (OSError, ValueError, IndexError):
        pass
    return out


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


def scrivi(valori, attese, pid, uso, premute):
    noto = attese <= set(valori)
    t = adesso()
    righe = ["noto=%d" % noto, "ricevuti=%d" % len(valori), "attesi=%d" % len(attese),
             "grandorgue=%s" % (pid or ""), "battito=%.1f" % t]
    righe += ["%s=%d" % kv for kv in sorted(valori.items())]
    righe += ["uso_%s=%.1f" % kv for kv in sorted(uso.items())]
    bloccate = ["%s:%d" % (TASTIERE.get(c, "ch%d" % c), n) for (c, n), t0 in sorted(premute.items())
                if t - t0 > BLOCCATA]
    righe.append("bloccate=" + " ".join(bloccate))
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
    uso = {}            # "PEDALE"/"I"/... → ora della prima nota; "E1"/"E2" → primo movimento
    premute = {}        # (canale, nota) → ora della pressione, per le note bloccate
    console, ultimo_giro, ultimo_pid = set(), -10, -10
    through = "%d:%d" % MIDI_THROUGH
    while True:
        cambiato = False
        if adesso() - ultimo_giro >= 5:         # dispositivi della console collegati o ricollegati
            ultimo_giro = adesso()
            presenti = porte_console()
            console &= presenti
            for cp in sorted(presenti - console):
                try:
                    porta.collega_da(*cp)
                    console.add(cp)
                    log("ascolto la console da %d:%d" % cp)
                except OSError as e:
                    log("non riesco ad ascoltare %d:%d: %s" % (cp + (e,)))
        for _t, tipo, canale, numero, valore, src in porta.ricevi(1.0):
            if src == through:
                if canale == CANALE:
                    k = chiave(tipo, numero)
                    if k[0] == "E" and noto and k in valori and valori[k] != valore:
                        uso.setdefault(k, adesso())         # la cassa si è mossa dopo il caricamento
                    valori[k] = valore if tipo == "cc" else int(valore > 0)
                    cambiato = True
            elif tipo == "nota":
                if valore > 0:
                    premute[(canale, numero)] = adesso()     # stesso orologio di scrivi()
                    if canale in TASTIERE and TASTIERE[canale] not in uso:
                        uso[TASTIERE[canale]] = adesso()
                        cambiato = True
                else:
                    premute.pop((canale, numero), None)
        if porta.persi:     # coda traboccata: qualche evento è perso, lo stato non è più affidabile
            log("eventi persi: stato non noto fino al prossimo caricamento")
            porta.persi = 0
            valori.clear()
            cambiato = True
        # ogni 2 s basta: tra l'avvio di GrandOrgue e la sua raffica passano almeno 5 s
        if adesso() - ultimo_pid >= 2:
            ultimo_pid = adesso()
            p = pid_grandorgue()
            if p != pid:    # GrandOrgue riavviato o chiuso: si aspetta la nuova raffica
                log("GrandOrgue %s: stato azzerato" % (p or "chiuso"))
                pid, valori = p, {}
                cambiato = True
        t = adesso()
        if cambiato or t - ultimo >= BATTITO:
            n = scrivi(valori, attese, pid, uso, premute)
            if n != noto:
                log("stato %s (%d/%d)" % ("noto" if n else "non noto", len(valori), len(attese)))
                noto = n
            ultimo = t


if __name__ == "__main__":
    main()
