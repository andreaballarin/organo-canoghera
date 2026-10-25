# Lettura e scrittura di file MIDI standard, quanto basta per l'intro e per "Registra e ascolta".
# Gli eventi sono coppie (secondi, byte MIDI); i meta-eventi (tranne il tempo) e i sysex si ignorano.
# Python 3.5 (niente f-string).
# Autore: Andrea Ballarin
import struct

TICK = 480              # tick per semiminima nei file scritti; a 120 bpm sono 960 tick al secondo


def _vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.insert(0, (n & 0x7F) | 0x80)
        n >>= 7
    return bytes(out)


def scrivi(eventi):
    """File MIDI formato 0 a 120 bpm dagli eventi (secondi, byte), già in ordine di tempo."""
    traccia, prima = b"", 0
    for t, dati in eventi:
        tick = int(round(t * TICK * 2))
        traccia += _vlq(tick - prima) + dati
        prima = tick
    traccia += b"\x00\xff\x2f\x00"
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, TICK) +
            b"MTrk" + struct.pack(">I", len(traccia)) + traccia)


def _leggi_vlq(b, i):
    n = 0
    while True:
        c = b[i]
        i += 1
        n = (n << 7) | (c & 0x7F)
        if not c & 0x80:
            return n, i


def _tracce_grezze(b):
    if b[:4] != b"MThd":
        raise ValueError("non è un file MIDI")
    lung, formato, n, divisione = struct.unpack(">IHHH", b[4:14])
    if divisione & 0x8000:
        raise ValueError("divisione SMPTE non gestita")
    i, tracce = 8 + lung, []
    while len(tracce) < n and i < len(b):
        tipo, lung = b[i:i + 4], struct.unpack(">I", b[i + 4:i + 8])[0]
        if tipo == b"MTrk":
            tracce.append(b[i + 8:i + 8 + lung])
        i += 8 + lung
    return divisione, tracce


def _eventi_tick(dati):
    """(tick assoluto, byte) degli eventi di canale; ('tempo', µs) per i cambi di tempo."""
    i, tick, stato, out = 0, 0, None, []
    while i < len(dati):
        delta, i = _leggi_vlq(dati, i)
        tick += delta
        c = dati[i]
        if c == 0xFF:                                   # meta-evento
            tipo = dati[i + 1]
            lung, j = _leggi_vlq(dati, i + 2)
            if tipo == 0x51:
                out.append((tick, ("tempo", int.from_bytes(dati[j:j + 3], "big"))))
            i = j + lung
            if tipo == 0x2F:
                break
            continue
        if c in (0xF0, 0xF7):                           # sysex
            lung, j = _leggi_vlq(dati, i + 1)
            i = j + lung
            continue
        if c & 0x80:
            stato, i = c, i + 1
        elif stato is None:
            raise ValueError("dati senza status")
        n = 1 if stato & 0xF0 in (0xC0, 0xD0) else 2
        out.append((tick, bytes([stato]) + dati[i:i + n]))
        i += n
    return out


def leggi(contenuto):
    """Per ogni traccia, la lista di (secondi, byte) con la mappa dei tempi applicata."""
    divisione, grezze = _tracce_grezze(contenuto)
    tracce = [_eventi_tick(t) for t in grezze]
    tempi = sorted((t, e[1]) for tr in tracce for t, e in tr if isinstance(e, tuple))
    out = []
    for tr in tracce:
        eventi = []
        for tick, e in tr:
            if isinstance(e, tuple):
                continue
            # secondi = somma dei tratti a tempo costante fino a questo tick
            sec, ultimo, us = 0.0, 0, 500000
            for t_cambio, nuovo in tempi:
                if t_cambio > tick:
                    break
                sec += (t_cambio - ultimo) * us / 1e6 / divisione
                ultimo, us = t_cambio, nuovo
            sec += (tick - ultimo) * us / 1e6 / divisione
            eventi.append((sec, e))
        out.append(eventi)
    return out
