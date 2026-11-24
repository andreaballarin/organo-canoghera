#!/usr/bin/env python3
# Genera la tabella dei nomi leggibili (registri, unioni, tremoli, casse) per la schermata dell'organo
# a partire dal file .organ di GrandOrgue. La colonna "nome mostrato" è una proposta automatica:
# va fatta confermare all'organista e poi corretta a mano nel .tsv (piano_dashboard.md, decisione 5).
# Uso: python3 nomi_registri.py velesovo4.organ > nomi_registri.tsv
# Chiavi: S<n> registro, U<n> unione, T<n> tremolo, E<n> cassa espressiva (numeri del .organ).
# Autore: Andrea Ballarin
import re
import sys

DIVISIONI = {"Pedal": "PEDALE", "Great": "I", "Swell": "II", "Choir": "III"}
PAROLE = [("violadigamba", "Viola da gamba"), ("kleingedackt", "Klein Gedackt"), ("voxhumana", "Vox humana"),
          ("voixceleste", "Voix céleste"), ("konzertflete", "Konzertflöte"), ("traversflete", "Traversflöte"),
          ("engetrompete", "Enge Trompete"), ("holzkrummhorn", "Holzkrummhorn"), ("trompetareal", "Trompeta real"),
          ("waldfloete", "Waldflöte"), ("floet", "flöte"), ("gedacktbas", "Gedacktbass"), ("octavbas", "Octavbass"),
          ("subbas", "Subbass")]
PIEDI = {"223": "2 2/3", "135": "1 3/5", "112": "1 1/3"}
FILE = {"2x": "II", "3x": "III", "4x": "IV"}


def leggibile(nome):
    if "suchy" in nome:         # file di prova "suchy_simple_36-96": il numero non è un piede
        return "Suchy"
    n = re.sub(r"^(i|ii|iii|iv)_|^1303", "", nome)
    m = re.match(r"^(.*?)([0-9]x|[0-9]+)?$", n)
    base, coda = m.group(1), m.group(2) or ""
    for da, a in PAROLE:
        base = re.sub(da, a, base, flags=re.I)
    base = base[:1].upper() + base[1:]
    if coda in FILE:
        return "%s %s" % (base, FILE[coda])
    if coda:
        return "%s %s'" % (base, PIEDI.get(coda, coda))
    return base


def main(percorso):
    sezioni, s = {}, None
    with open(percorso, encoding="utf-8", errors="replace") as f:
        for r in f:
            r = r.strip()
            if r.startswith("["):
                s = r.strip("[]")
                sezioni[s] = {}
            elif s and "=" in r:
                k, v = r.split("=", 1)
                sezioni[s][k] = v
    righe = []
    for sez, d in sorted(sezioni.items()):
        m = re.match(r"^Manual([0-9]{3})$", sez)
        if not m:
            continue
        div = DIVISIONI.get(d.get("Name"), d.get("Name"))
        for k, v in sorted(d.items()):
            if re.match(r"^Stop[0-9]{3}$", k):
                n = int(v)
                righe.append(("S%d" % n, div, sezioni["Stop%03d" % n]["Name"]))
    for tipo, chiave in (("Coupler", "U"), ("Tremulant", "T"), ("Enclosure", "E")):
        for sez in sorted(x for x in sezioni if re.match(r"^%s[0-9]{3}$" % tipo, x)):
            nome = sezioni[sez]["Name"]
            div = "" if tipo == "Coupler" else DIVISIONI.get(nome.split()[-1], nome)
            righe.append(("%s%d" % (chiave, int(sez[-3:])), div, nome))
    print("# Nomi per la schermata dell'organo. Colonne: chiave, divisione, nome in GrandOrgue, nome mostrato.")
    print("# Il nome mostrato è una proposta automatica: da far confermare all'organista e correggere qui.")
    visti = {}
    for chiave, div, nome in righe:
        mostrato = nome if chiave[0] == "U" else ("Tremolo" if chiave[0] == "T" else
                                                   ("espr." if chiave[0] == "E" else leggibile(nome)))
        visti[(div, mostrato)] = visti.get((div, mostrato), 0) + 1
        if chiave[0] == "S" and visti[(div, mostrato)] > 1:      # stesso nome nella stessa divisione
            mostrato += " (%d)" % visti[(div, mostrato)]
        print("\t".join((chiave, div, nome, mostrato)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    main(sys.argv[1])
