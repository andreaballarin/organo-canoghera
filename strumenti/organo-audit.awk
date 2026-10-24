# Uso: gawk -f organo-audit.awk ORGANO.organ IMPOSTAZIONI.cmb
# Stampa in Markdown la disposizione dell'organo incrociando ODF e impostazioni GrandOrgue.

FNR == 1 { file++; sub(/^\xEF\xBB\xBF/, "") }
{ sub(/\r$/, "") }
/^\[.*\]$/ { sec = substr($0, 2, length($0) - 2); next }
/=/ {
    k = substr($0, 1, index($0, "=") - 1); v = substr($0, index($0, "=") + 1)
    if (file == 1) O[sec, k] = v; else C[sec, k] = v
}

function n3(i) { return sprintf("%03d", i) }
function midi(s,    t, d) {
    if (C[s, "NumberOfMIDIEvents"] + 0 == 0) return "—"
    t = C[s, "MIDIEventType001"]; d = C[s, "MIDIDevice001"]
    d = (d == "") ? "" : " [" d "]"
    if (t == "Note" && (s ~ /^Manual/)) return "ch " C[s, "MIDIChannel001"] " (tasti)" d
    if (t == "Note") return "ch " C[s, "MIDIChannel001"] " nota " C[s, "MIDIKey001"] d
    if (t == "ControlChange") return "ch " C[s, "MIDIChannel001"] " CC" C[s, "MIDIKey001"] d
    return "ch " C[s, "MIDIChannel001"] " " t " " C[s, "MIDIKey001"] d
}
function notename(n,    nn) { split("C C# D D# E F F# G G# A A# B", nn, " "); return nn[n % 12 + 1] int(n / 12 - 1) }
function fonte(st,    p, i, n, parts, pk, rk, seen, out, k) {
    n = O[st, "NumberOfLogicalPipes"] + 0
    delete seen
    for (i = 1; i <= n; i++) {
        p = O[st, "Pipe" n3(i)]
        if (p ~ /^REF:/) { seen["(rif. ad altra canna)"]++; continue }
        gsub(/\\/, "/", p); split(p, parts, "/")
        pk = parts[1]; rk = p; sub(/^[^\/]+\/(pipe\/)?(pipes\/)?/, "", rk); sub(/\/[^\/]+$/, "", rk); sub(/\/NRM\/M/, "", rk)
        seen[pk " " rk]++
    }
    out = ""; for (k in seen) out = out (out == "" ? "" : "; ") k (length(seen) > 1 ? " (" seen[k] ")" : "")
    return out
}
function gruppi(cs, n,    i, g, cnt, out, k) {
    delete cnt
    for (i = 1; i <= n; i++) { g = C[cs, "Pipe" n3(i) "AudioGroup"]; if (g == "") g = "predef."; cnt[g]++ }
    out = ""; for (k in cnt) out = out (out == "" ? "" : ", ") k ":" cnt[k]
    return out
}
function modifiche(cs, n,    i, out, a, g, t, na, ng, nt) {
    out = ""
    if (C[cs, "Amplitude"] != "" && C[cs, "Amplitude"] + 0 != 100) out = out "ampiezza " C[cs, "Amplitude"] + 0 "% "
    if (C[cs, "UserGain"] != "" && C[cs, "UserGain"] + 0 != 0) out = out "gain " C[cs, "UserGain"] + 0 "dB "
    if (C[cs, "Tuning"] != "" && C[cs, "Tuning"] + 0 != 0) out = out "accord. " C[cs, "Tuning"] + 0 "c "
    na = ng = nt = 0
    for (i = 1; i <= n; i++) {
        if (C[cs, "Pipe" n3(i) "Amplitude"] != "" && C[cs, "Pipe" n3(i) "Amplitude"] + 0 != 100) na++
        if (C[cs, "Pipe" n3(i) "UserGain"] != "" && C[cs, "Pipe" n3(i) "UserGain"] + 0 != 0) ng++
        if (C[cs, "Pipe" n3(i) "Tuning"] != "" && C[cs, "Pipe" n3(i) "Tuning"] + 0 != 0) nt++
    }
    if (na) out = out na " canne con ampiezza propria "
    if (ng) out = out ng " canne con gain proprio "
    if (nt) out = out nt " canne riaccordate "
    return out == "" ? "—" : out
}
function wcinfo(w,    s, i, out) {
    s = "WindchestGroup" n3(w); out = O[s, "Name"]
    for (i = 1; i <= O[s, "NumberOfEnclosures"] + 0; i++) out = out ", espr. " O["Enclosure" n3(O[s, "Enclosure" n3(i)]), "Name"]
    for (i = 1; i <= O[s, "NumberOfTremulants"] + 0; i++) out = out ", " O["Tremulant" n3(O[s, "Tremulant" n3(i)]), "Name"]
    return out
}

END {
    nm = O["Organ", "NumberOfManuals"] + 0
    first = (O["Organ", "HasPedals"] == "Y") ? 0 : 1
    print "## Tastiere\n"
    print "| Manuale | Nome | Estensione | Registri | Unioni | Comando MIDI |"
    print "|---|---|---|---|---|---|"
    for (m = first; m <= nm; m++) {
        s = "Manual" n3(m); lo = O[s, "FirstAccessibleKeyMIDINoteNumber"] + 0; nk = O[s, "NumberOfAccessibleKeys"] + 0
        printf "| %d | %s | %d tasti, %s–%s | %d | %d | %s |\n", m, O[s, "Name"], nk, notename(lo), notename(lo + nk - 1), O[s, "NumberOfStops"], O[s, "NumberOfCouplers"], midi(s)
    }
    for (m = first; m <= nm; m++) {
        s = "Manual" n3(m)
        printf "\n## %s (manuale %d)\n\n", O[s, "Name"], m
        print "| N. | Registro | Canne | Campioni (raccolta, fila) | Somiere / espressione / tremolo | MIDI | Uscite audio (canne) | Modifiche |"
        print "|---|---|---|---|---|---|---|---|"
        for (i = 1; i <= O[s, "NumberOfStops"] + 0; i++) {
            g = O[s, "Stop" n3(i)] + 0; st = "Stop" n3(g); np = O[st, "NumberOfLogicalPipes"] + 0
            printf "| %d | %s%s | %d | %s | %s | %s | %s | %s |\n", g, O[st, "Name"], (C[st, "DefaultToEngaged"] == "Y" ? " (inserito all'avvio)" : ""), np, fonte(st), wcinfo(O[st, "WindchestGroup"] + 0), midi(st), gruppi(st, np), modifiche(st, np)
        }
        for (i = 1; i <= O[s, "NumberOfCouplers"] + 0; i++) {
            g = O[s, "Coupler" n3(i)] + 0; cs = "Coupler" n3(g)
            un[++nun] = sprintf("| %s | %s → %s | %s | %s |", O[cs, "Name"], O[s, "Name"], O["Manual" n3(O[cs, "DestinationManual"]), "Name"], O[cs, "DestinationKeyshift"] + 0 ? O[cs, "DestinationKeyshift"] " semitoni" : "—", midi(cs))
        }
    }
    print "\n## Unioni\n\n| Unione | Da → a | Trasposizione | MIDI |\n|---|---|---|---|"
    for (i = 1; i <= nun; i++) print un[i]
    print "\n## Tremoli\n\n| Tremolo | Periodo (ms) | Profondità | MIDI |\n|---|---|---|---|"
    for (i = 1; i <= O["Organ", "NumberOfTremulants"] + 0; i++) { s = "Tremulant" n3(i); printf "| %s | %s | %s | %s |\n", O[s, "Name"], O[s, "Period"], O[s, "AmpModDepth"], midi(s) }
    print "\n## Casse espressive\n\n| Cassa | Livello minimo | Posizione salvata (0–127) | MIDI |\n|---|---|---|---|"
    for (i = 1; i <= O["Organ", "NumberOfEnclosures"] + 0; i++) { s = "Enclosure" n3(i); printf "| %s | %s%% | %s | %s |\n", O[s, "Name"], O[s, "AmpMinimumLevel"], C[s, "Value"], midi(s) }
    print "\n## Somieri\n\n| Gruppo | Espressione / tremolo | Uscita audio impostata |\n|---|---|---|"
    for (i = 1; i <= O["Organ", "NumberOfWindchestGroups"] + 0; i++) printf "| %s | %s | %s |\n", O["WindchestGroup" n3(i), "Name"], wcinfo(i), C["WindchestGroup" n3(i), "AudioGroup"] == "" ? "predefinita" : C["WindchestGroup" n3(i), "AudioGroup"]

    # Combinazioni del sequencer (FrameGeneral): StopManual = manuale, StopNumber = indice locale, segno = tirato/spento
    print "\n## Combinazioni memorizzate (sequencer)\n"
    for (f = 1; f <= 1000; f++) {
        s = "FrameGeneral" n3(f); if (!((s, "NumberOfStops") in C)) continue
        out = ""; cnt = 0
        for (i = 1; i <= C[s, "NumberOfStops"] + 0; i++) {
            v = C[s, "StopNumber" n3(i)] + 0; if (v <= 0) continue
            mm = C[s, "StopManual" n3(i)] + 0; g = O["Manual" n3(mm), "Stop" n3(v)] + 0
            out = out (out == "" ? "" : ", ") O["Stop" n3(g), "Name"] " (" O["Manual" n3(mm), "Name"] ")"; cnt++
        }
        for (i = 1; i <= C[s, "NumberOfCouplers"] + 0; i++) {
            v = C[s, "CouplerNumber" n3(i)] + 0; if (v <= 0) continue
            mm = C[s, "CouplerManual" n3(i)] + 0
            if (v <= O["Manual" n3(mm), "NumberOfCouplers"] + 0) out = out ", unione " O["Coupler" n3(O["Manual" n3(mm), "Coupler" n3(v)]), "Name"]
            else out = out ", unione interna GO " mm "/" v
        }
        for (i = 1; i <= C[s, "NumberOfTremulants"] + 0; i++) { v = C[s, "TremulantNumber" n3(i)] + 0; if (v > 0) out = out ", " O["Tremulant" n3(v), "Name"] }
        if (cnt > 0 || out != "") printf "- **Memoria %d** (%d registri): %s\n", f, cnt, out
    }

    # Tutti i comandi MIDI dei pulsanti/pistoni del setter
    print "\n## Pulsanti del setter con comando MIDI\n"
    for (key in C) {
        split(key, kk, SUBSEP)
        if (kk[2] == "NumberOfMIDIEvents" && C[key] + 0 > 0 && kk[1] ~ /^(Setter|General|Divisional|Metronom|Recorder|AudioRecorder|MidiRecorder)/) sl[kk[1]] = midi(kk[1])
    }
    ns = asorti(sl, sk); if (ns == 0) print "Nessuno."
    for (i = 1; i <= ns; i++) printf "- %s: %s\n", sk[i], sl[sk[i]]
}
