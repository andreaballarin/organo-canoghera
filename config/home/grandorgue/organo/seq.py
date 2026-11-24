# Accesso minimo al sequencer MIDI di ALSA (libasound via ctypes, niente da installare):
# una porta propria per mandare note e controller e per ricevere eventi con l'ora di arrivo
# e la porta di provenienza. Usato da "Registra e ascolta" e dalle sue prove.
# Python 3.5 (niente f-string).
# Autore: Andrea Ballarin
import ctypes
import ctypes.util
import errno
import os
import select
import time

_lib = ctypes.CDLL(ctypes.util.find_library("asound") or "libasound.so.2")

NOTEON, NOTEOFF, CONTROLLER = 6, 7, 10
_DIRETTO = 253                       # SND_SEQ_QUEUE_DIRECT
_ABBONATI, _SCONOSCIUTO = 254, 253   # SND_SEQ_ADDRESS_SUBSCRIBERS / _UNKNOWN
_CAPACITA = 1 | 2 | 32 | 64          # lettura, scrittura e relativi abbonamenti
_TIPO = (1 << 1) | (1 << 20)         # MIDI_GENERIC | APPLICATION


class _Indirizzo(ctypes.Structure):
    _fields_ = [("client", ctypes.c_ubyte), ("port", ctypes.c_ubyte)]


class _Nota(ctypes.Structure):
    _fields_ = [("channel", ctypes.c_ubyte), ("note", ctypes.c_ubyte), ("velocity", ctypes.c_ubyte),
                ("off_velocity", ctypes.c_ubyte), ("duration", ctypes.c_uint)]


class _Controller(ctypes.Structure):
    _fields_ = [("channel", ctypes.c_ubyte), ("unused", ctypes.c_ubyte * 3),
                ("param", ctypes.c_uint), ("value", ctypes.c_int)]


class _Dati(ctypes.Union):
    _fields_ = [("note", _Nota), ("control", _Controller), ("raw8", ctypes.c_ubyte * 12)]


class _Evento(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("tag", ctypes.c_ubyte),
                ("queue", ctypes.c_ubyte), ("time", ctypes.c_ubyte * 8),
                ("source", _Indirizzo), ("dest", _Indirizzo), ("data", _Dati)]


assert ctypes.sizeof(_Evento) == 28, "struttura snd_seq_event_t inattesa"


class _Pollfd(ctypes.Structure):
    _fields_ = [("fd", ctypes.c_int), ("events", ctypes.c_short), ("revents", ctypes.c_short)]


def _ok(rc, cosa):
    if rc < 0:
        raise OSError(-rc, "%s: %s" % (cosa, os.strerror(-rc)))
    return rc


class Porta:
    """Un client ALSA con una porta. Gli eventi ricevuti sono tuple
    (secondi_monotoni, tipo, canale 1-16, nota o controller, velocity o valore, "client:porta")."""

    def __init__(self, nome, solo_ricezione=False):
        # solo_ricezione: porta non leggibile da altri, così GrandOrgue non la prende come ingresso
        self.persi = 0                  # volte in cui la coda in ingresso è traboccata
        self._da_parte = []             # eventi letti mentre si aspettava di poter inviare
        self._h = ctypes.c_void_p()
        _ok(_lib.snd_seq_open(ctypes.byref(self._h), b"default", 3, 1), "snd_seq_open")   # duplex, non bloccante
        _lib.snd_seq_set_client_name(self._h, nome.encode())
        _lib.snd_seq_set_client_pool_output(self._h, ctypes.c_size_t(2000))   # spazio per le raffiche
        _lib.snd_seq_set_client_pool_input(self._h, ctypes.c_size_t(2000))
        capacita = (2 | 64) if solo_ricezione else _CAPACITA      # scrittura e relativo abbonamento
        self.porta = _ok(_lib.snd_seq_create_simple_port(self._h, nome.encode(), capacita, _TIPO), "porta")
        self.client = _ok(_lib.snd_seq_client_id(self._h), "client")
        n = _lib.snd_seq_poll_descriptors_count(self._h, select.POLLIN)
        fds = (_Pollfd * n)()
        _lib.snd_seq_poll_descriptors(self._h, fds, n, select.POLLIN)
        self._poll = select.poll()
        for p in fds:
            self._poll.register(p.fd, select.POLLIN)

    @property
    def indirizzo(self):
        return "%d:%d" % (self.client, self.porta)

    def collega_verso(self, client, porta):
        _ok(_lib.snd_seq_connect_to(self._h, self.porta, client, porta), "collegamento verso %d:%d" % (client, porta))

    def collega_da(self, client, porta):
        _ok(_lib.snd_seq_connect_from(self._h, self.porta, client, porta), "collegamento da %d:%d" % (client, porta))

    def _manda(self, ev):
        ev.queue = _DIRETTO
        ev.source.port = self.porta
        ev.dest.client, ev.dest.port = _ABBONATI, _SCONOSCIUTO
        # Una raffica (es. i rilasci di tutte le note) può esaurire la memoria del client: gli
        # eventi restano a carico di chi li manda finché il destinatario non li legge, e se la
        # porta ascolta anche Midi Through le copie di ritorno restano nella nostra coda in
        # ingresso. Mentre si aspetta, quindi, si legge l'ingresso e lo si tiene da parte.
        fine = time.monotonic() + 2.0
        while True:
            rc = _lib.snd_seq_event_output_direct(self._h, ctypes.byref(ev))
            if rc != -errno.EAGAIN or time.monotonic() > fine:
                break
            self._da_parte.extend(self._leggi_coda())
            time.sleep(0.001)
        _ok(rc, "invio")

    def nota(self, canale, nota, velocity):
        ev = _Evento(type=NOTEON)
        ev.data.note.channel, ev.data.note.note, ev.data.note.velocity = canale - 1, nota, velocity
        self._manda(ev)

    def controller(self, canale, numero, valore):
        ev = _Evento(type=CONTROLLER)
        ev.data.control.channel, ev.data.control.param, ev.data.control.value = canale - 1, numero, valore
        self._manda(ev)

    def ricevi(self, attesa=0.0):
        """Tutti gli eventi di nota e controller arrivati, aspettando al massimo `attesa` secondi il primo."""
        if attesa > 0 and not self._da_parte:
            self._poll.poll(int(attesa * 1000))
        out, self._da_parte = self._da_parte, []
        return out + self._leggi_coda()

    def _leggi_coda(self):
        out = []
        p = ctypes.POINTER(_Evento)()
        while True:
            rc = _lib.snd_seq_event_input(self._h, ctypes.byref(p))
            if rc == -errno.ENOSPC:          # coda piena: eventi persi, chi chiama deve saperlo
                self.persi += 1
                continue
            if rc < 0 or not p:
                break
            ev = p.contents
            t = time.monotonic()
            src = "%d:%d" % (ev.source.client, ev.source.port)
            if ev.type in (NOTEON, NOTEOFF):
                vel = ev.data.note.velocity if ev.type == NOTEON else 0
                out.append((t, "nota", ev.data.note.channel + 1, ev.data.note.note, vel, src))
            elif ev.type == CONTROLLER:
                out.append((t, "cc", ev.data.control.channel + 1, ev.data.control.param, ev.data.control.value, src))
        return out

    def chiudi(self):
        if self._h:
            _lib.snd_seq_close(self._h)
            self._h = ctypes.c_void_p()
