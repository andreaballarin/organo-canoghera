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

# --- Cuffie e collegamenti ---------------------------------------------------
# Le cuffie vanno nella presa verde sul retro: la scheda ne rileva l'inserimento
# (la presa frontale no). Con le cuffie inserite l'impianto della chiesa va in muto.
SCHEDA=Generic
PRESA_CUFFIE="Line Out Front Jack"

cuffie_inserite() {
    amixer -c $SCHEDA cget "iface=CARD,name=$PRESA_CUFFIE" 2>/dev/null | grep -q ': values=on'
}

# Uscita cuffie: alsa_out compensa la differenza fra l'orologio del master e quello della scheda
avvia_alsa_out() {
    b=$(jack_bufsize 2>/dev/null | sed -n 's/^buffer size = \([0-9]*\).*/\1/p')
    [ -n "$b" ] || return
    log "avvio uscita cuffie (alsa_out, periodo $b)"
    alsa_out -j cuffie -d hw:$SCHEDA -c 2 -r 48000 -p $b -n 6 -t $((b * 3)) -m $((b * 2)) \
        >>"$LOGDIR/cuffie.log" 2>&1 9>&- &
}

# Ogni 2 secondi: uscita cuffie attiva, GrandOrgue collegato a cuffie e master,
# master in muto finché le cuffie sono inserite. Ricollega anche dopo un riavvio del master.
sorveglianza() {
    stato=""
    avviso=""
    trap '[ -n "$avviso" ] && kill $avviso; exit 0' TERM
    while :; do
        pgrep -u "$(id -u)" -x alsa_out >/dev/null || avvia_alsa_out
        if cuffie_inserite; then nuovo=inserite; else nuovo=staccate; fi
        if [ "$nuovo" != "$stato" ]; then
            stato=$nuovo
            log "cuffie $stato"
            [ -n "$avviso" ] && kill $avviso 2>/dev/null
            avviso=""
            if [ $stato = inserite ]; then
                zenity --warning --no-wrap --title="Organo" \
                    --text="CUFFIE INSERITE\n\nL'impianto della chiesa è in muto.\nStaccare le cuffie per riattivarlo." 9>&- &
                avviso=$!
            else
                notify-send "Organo" "Cuffie staccate: impianto della chiesa attivo" 9>&-
            fi
        fi
        coppie=$(jack_lsp -c 2>/dev/null | awk '/^[^ ]/ { p = $0; next } { sub(/^ +/, ""); print p "|" $0 }')
        for i in 0 1 2 3; do
            go="GrandOrgue:outport $i"
            rete="system:playback_$((i + 1))"
            cuffia="cuffie:playback_$((i % 2 + 1))"   # 4 canali mixati in stereo
            echo "$coppie" | grep -qxF "$go|$cuffia" || jack_connect "$go" "$cuffia" 2>/dev/null
            if [ $stato = inserite ]; then
                echo "$coppie" | grep -qxF "$go|$rete" && jack_disconnect "$go" "$rete"
            else
                echo "$coppie" | grep -qxF "$go|$rete" || jack_connect "$go" "$rete" 2>/dev/null
            fi
        done
        sleep 2
    done
}
sorveglianza &
SORVEGLIANZA=$!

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

kill $SORVEGLIANZA 2>/dev/null
pkill -u "$(id -u)" -x alsa_out
