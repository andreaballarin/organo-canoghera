#!/bin/sh
# Avvio dell'organo: JACK (driver netone, slave del PC master) e GrandOrgue.
# Lanciato all'accesso da ~/.config/autostart/organo.desktop
# e a mano dall'icona "Avvia organo" sul desktop.

ORGANO=/home/grandorgue/velesovo4.organ
LOGDIR=/home/grandorgue/.log/organo
ATTESA_AVVISO=120     # secondi di attesa del master prima di mostrare i suggerimenti
MAX_RIAVVII=5         # riavvii automatici di GrandOrgue dopo un crash

mkdir -p "$LOGDIR"

# Su stderr: lo stdout di attendi_master va a zenity, che leggerebbe la data come percentuale
log() { echo "$(date '+%F %T') $*" >&2; }

# Una sola istanza alla volta (il lock resta attivo finché GrandOrgue è aperto)
exec 9>/tmp/organo-startup.lock
if ! flock -n 9; then
    log "già in esecuzione, esco" 2>>"$LOGDIR/startup.log"
    zenity --info --no-wrap --timeout=10 --title="Organo" \
        --text="L'organo si sta già avviando oppure è già acceso." &
    exit 0
fi

# Rotazione dei log solo dopo aver preso il lock, per non toccare quelli dell'istanza in corso
for f in startup jackd; do
    [ -f "$LOGDIR/$f.log" ] && mv -f "$LOGDIR/$f.log" "$LOGDIR/$f.log.1"
done
exec >>"$LOGDIR/startup.log" 2>&1

# Nessun client deve avviare da solo un altro server JACK
export JACK_NO_START_SERVER=1

# Schermo sempre acceso
xset s off -dpms

avvia_jackd() {
    log "avvio jackd netone"
    # 9>&- : jackd non deve ereditare il lock, altrimenti resta preso per sempre
    jackd -R -S -d netone >>"$LOGDIR/jackd.log" 2>&1 9>&- &
    # jackd impiega qualche secondo a rispondere
    i=0
    while [ "$(jack_wait -c 2>/dev/null)" != "running" ] && [ $i -lt 15 ]; do
        sleep 1
        i=$((i + 1))
    done
}

[ "$(jack_wait -c 2>/dev/null)" = "running" ] || avvia_jackd

# Attende le porte del master. Le porte di altri client locali (es. jack_mixer)
# non contano: servono quelle "system:playback", create dal master via netone.
attendi_master() {
    # Se la finestra di zenity viene chiusa, l'attesa deve continuare comunque
    trap '' PIPE
    n=0
    echo "# In attesa del collegamento con il PC master…"
    while ! jack_lsp 2>/dev/null | grep -q '^system:playback'; do
        if ! pgrep -u "$(id -u)" -x jackd >/dev/null; then
            log "jackd non è più in esecuzione"
            avvia_jackd
        fi
        if [ $n -eq $ATTESA_AVVISO ]; then
            log "master non collegato dopo ${ATTESA_AVVISO}s"
            echo "# Il PC master non risponde.\n\nControllare che sia acceso e collegato alla rete.\nL'organo partirà da solo appena il master si collega."
        fi
        sleep 1
        n=$((n + 1))
    done
    log "master collegato dopo ${n}s"
    echo "100"
}
attendi_master | zenity --progress --pulsate --auto-close --no-cancel --width=420 \
    --title="Organo" --text="Avvio dell'organo…"

# Chiusura normale (codice 0) = l'organista ha chiuso GrandOrgue: non lo riapre.
# Crash = lo riavvia, al massimo MAX_RIAVVII volte.
riavvii=0
while :; do
    log "avvio GrandOrgue $ORGANO"
    GrandOrgue "$ORGANO"
    rc=$?
    log "GrandOrgue terminato con codice $rc"
    [ $rc -eq 0 ] && break
    riavvii=$((riavvii + 1))
    if [ $riavvii -gt $MAX_RIAVVII ]; then
        zenity --error --no-wrap --title="Organo" \
            --text="GrandOrgue si è chiuso più volte per un errore.\nSpegnere e riaccendere il PC dell'organo."
        break
    fi
    sleep 3
done
