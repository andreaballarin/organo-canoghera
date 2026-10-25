# Aggiunge a un .cmb di GrandOrgue un comando MIDI di ricezione per ogni registro, unione,
# tremolo e cassa espressiva: serve a "Registra e ascolta" per rimettere lo stato esatto
# dell'organo, anche degli elementi che non hanno una placchetta sulla console.
# Uso: gawk -v porta="Midi Through 14:0" -v canale=15 -f aggiungi-comandi-servizio.awk ORIGINALE.cmb > NUOVO.cmb
# Stessa numerazione degli invii (aggiungi-invio-midi.awk): registri = nota N° registro (1-58),
# unioni = 60+N, tremoli = 70+N, casse = CC N. Nota con velocity > 0 = acceso, 0 = spento.
# Non tocca i comandi esistenti della console; non aggiunge due volte lo stesso comando.
BEGIN {
    if (porta == "") porta = "Midi Through 14:0"
    if (canale == "") canale = 15
    # Prima lettura: sezioni che hanno già un comando dalla porta di servizio
    while ((getline r < ARGV[1]) > 0) {
        if (r ~ /^\[/) s = r
        else if (r ~ /^MIDIDevice[0-9]+=/ && substr(r, index(r, "=") + 1) == porta) fatto[s] = 1
    }
    close(ARGV[1])
}
function comando(n, tipo, key, alto,    i) {
    i = sprintf("%03d", n)
    print "NumberOfMIDIEvents=" n
    print "MIDIChannel" i "=" canale
    print "MIDIDevice" i "=" porta
    print "MIDIEventType" i "=" tipo
    print "MIDIKey" i "=" key
    print "MIDILowerLimit" i "=0"
    print "MIDIUpperLimit" i "=" alto
}
/^\[/ { sec = $0 }
/^NumberOfMIDIEvents=[0-9]+$/ && !(sec in fatto) {
    split($0, kv, "=")
    n = kv[2] + 1
    if (match(sec, /^\[Stop([0-9]+)\]$/, m))      { comando(n, "Note", m[1] + 0, 1); next }
    if (match(sec, /^\[Coupler([0-9]+)\]$/, m))   { comando(n, "Note", 60 + m[1], 1); next }
    if (match(sec, /^\[Tremulant([0-9]+)\]$/, m)) { comando(n, "Note", 70 + m[1], 1); next }
    if (match(sec, /^\[Enclosure([0-9]+)\]$/, m)) { comando(n, "ControlChange", m[1] + 0, 127); next }
}
{ print }
