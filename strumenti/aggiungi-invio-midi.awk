# Aggiunge a un .cmb di GrandOrgue un evento MIDI di invio per ogni registro, unione,
# tremolo e cassa espressiva, verso una porta che la dashboard ascolta.
# Uso: gawk -v porta="Midi Through 14:0" -v canale=16 -f aggiungi-invio-midi.awk ORIGINALE.cmb > NUOVO.cmb
# Note: registri = nota N° registro (1-58), unioni = 60+N, tremoli = 70+N, casse = CC N.
# Agisce solo sugli elementi senza invii (NumberOfMIDISendEvents=0).
BEGIN {
    if (porta == "") porta = "Midi Through 14:0"
    if (canale == "") canale = 16
}
function invio(tipo, key) {
    print "NumberOfMIDISendEvents=1"
    print "MIDISendDevice001=" porta
    print "MIDISendEventType001=" tipo
    print "MIDISendChannel001=" canale
    print "MIDISendKey001=" key
    print "MIDISendLowValue001=0"
    print "MIDISendHighValue001=127"
}
/^\[/ { sec = $0 }
/^NumberOfMIDISendEvents=0$/ {
    if (match(sec, /^\[Stop([0-9]+)\]$/, m))      { invio("Note", m[1] + 0); next }
    if (match(sec, /^\[Coupler([0-9]+)\]$/, m))   { invio("Note", 60 + m[1]); next }
    if (match(sec, /^\[Tremulant([0-9]+)\]$/, m)) { invio("Note", 70 + m[1]); next }
    if (match(sec, /^\[Enclosure([0-9]+)\]$/, m)) { invio("ControlChange", m[1] + 0); next }
}
{ print }
