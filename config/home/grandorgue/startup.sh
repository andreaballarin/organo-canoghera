#!/bin/sh
# Avvio dell'organo: JACK (driver netone, slave del PC master) e GrandOrgue.
# Lanciato all'accesso da ~/.config/autostart/organo.desktop
# e a mano dall'icona "Avvia organo" sul desktop.

ORGANO=/home/grandorgue/velesovo4.organ
LOGDIR=/home/grandorgue/.log/organo
SPLASH=/home/grandorgue/organo/splash.py
INTRO=/home/grandorgue/organo/intro.py
REGISTRI=/home/grandorgue/organo/registri.py   # ascolta lo stato dei registri per la schermata
METER=/home/grandorgue/organo/organo-meter     # livelli e spettro (compilato da organo-meter.c)
SUONA_INTRO=1         # 1 = mini intro appena l'organo è pronto (solo al primo avvio), 0 = no
ATTESA_AVVISO=120     # secondi di attesa del master prima di mostrare i suggerimenti
MAX_RIAVVII=5         # riavvii automatici di GrandOrgue dopo un crash
# Solo per le prove: ORGANO_JACKD="jackd -R -d dummy -r 48000 -p 256 -C 0 -P 4" startup.sh
JACKD_CMD=${ORGANO_JACKD:-jackd -R -S -d netone}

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
# jackd.log solo se jackd non è già acceso: un jackd riusato continuerebbe a scrivere nel file
# rinominato e la schermata non vedrebbe più gli scatti (visto il 24/11)
for f in startup jackd; do
    [ $f = jackd ] && pgrep -u "$(id -u)" -x jackd >/dev/null && continue
    [ -f "$LOGDIR/$f.log" ] && mv -f "$LOGDIR/$f.log" "$LOGDIR/$f.log.1"
done
exec >>"$LOGDIR/startup.log" 2>&1

# Stato dell'avvio letto dallo splash: in RAM, non sulla chiavetta
STATODIR=${XDG_RUNTIME_DIR:-/tmp}/organo
STATO=$STATODIR/stato
mkdir -p "$STATODIR"

# Scrive lo stato in modo atomico. "da" e "inizio" sono secondi dall'accensione
# (/proc/uptime), che non saltano quando l'orologio di sistema si corregge.
stato() {
    {
        for kv in "$@"; do echo "$kv"; done
        echo "organo=$ORGANO"
        echo "startup=$$"
        echo "da=$(cut -d' ' -f1 /proc/uptime)"
    } > "$STATO.tmp" && mv -f "$STATO.tmp" "$STATO"
}

# Splash a schermo intero; fallisce se non riesce a partire (allora si usa zenity)
avvia_splash() {
    # ^ : solo processi che SONO lo splash, non comandi che ne contengono il nome
    pgrep -u "$(id -u)" -f "^python3 $SPLASH" >/dev/null && return 0
    nice -n 15 python3 "$SPLASH" >>"$LOGDIR/splash.log" 2>&1 9>&- &
    sleep 2
    kill -0 $! 2>/dev/null
}

# Ascoltatore dei registri: deve girare prima che GrandOrgue mandi lo stato iniziale
avvia_registri() {
    pgrep -u "$(id -u)" -f "^python3 $REGISTRI" >/dev/null && return 0
    nice -n 15 python3 "$REGISTRI" >>"$LOGDIR/registri.log" 2>&1 9>&- &
}

# Misuratore audio: client JACK di solo ascolto; se manca il programma compilato si fa senza
avvia_meter() {
    [ -x "$METER" ] || return 0
    pgrep -u "$(id -u)" -x organo-meter >/dev/null && return 0
    nice -n 15 "$METER" >>"$LOGDIR/meter.log" 2>&1 9>&- &
}

stato fase=avvio
if avvia_splash; then SPLASH_OK=1; else SPLASH_OK=0; log "splash non disponibile, uso zenity"; fi

# Nessun client deve avviare da solo un altro server JACK
export JACK_NO_START_SERVER=1

# Schermo sempre acceso
xset s off -dpms

avvia_jackd() {
    log "avvio $JACKD_CMD"
    # 9>&- : jackd non deve ereditare il lock, altrimenti resta preso per sempre
    $JACKD_CMD >>"$LOGDIR/jackd.log" 2>&1 9>&- &
    # jackd impiega qualche secondo a rispondere
    i=0
    while [ "$(jack_wait -c 2>/dev/null)" != "running" ] && [ $i -lt 15 ]; do
        sleep 1
        i=$((i + 1))
    done
    # Un jack_netsource rimasto acceso su NetDaC segue ancora il jackd precedente: scatti continui
    # (netxruns, circa 6 al secondo, visto il 24/11) finché non riparte. NetDaC lo rilancia da solo
    # entro 5 s. Con la vecchia chiavetta di NetDaC (senza chiavi SSH) il comando non entra: nessun effetto.
    log "chiedo a NetDaC di far ripartire jack_netsource"
    ssh -o BatchMode=yes -o ConnectTimeout=3 netdac 'killall jack_netsource' >/dev/null 2>&1 9>&- &
}

[ "$(jack_wait -c 2>/dev/null)" = "running" ] || avvia_jackd

# Attende le porte del master. Le porte di altri client locali (es. jack_mixer)
# non contano: servono quelle "system:playback", create dal master via netone.
attendi_master() {
    # Se la finestra di zenity viene chiusa, l'attesa deve continuare comunque
    trap '' PIPE
    n=0
    stato fase=attesa_master "inizio=$(cut -d' ' -f1 /proc/uptime)"
    echo "# In attesa del collegamento con il PC master…"
    while ! timeout 5 jack_lsp 2>/dev/null | grep -q '^system:playback'; do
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
    stato fase=master_collegato
    echo "100"
}
if [ $SPLASH_OK = 1 ]; then
    attendi_master >/dev/null
else
    attendi_master | zenity --progress --pulsate --auto-close --no-cancel --width=420 \
        --title="Organo" --text="Avvio dell'organo…"
fi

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
    senza_porte=0
    trap '[ -n "$avviso" ] && kill $avviso; exit 0' TERM
    while :; do
        pgrep -u "$(id -u)" -x alsa_out >/dev/null || avvia_alsa_out
        avvia_registri
        avvia_meter
        if cuffie_inserite; then nuovo=inserite; else nuovo=staccate; fi
        if [ "$nuovo" != "$stato" ]; then
            precedente=$stato
            stato=$nuovo
            log "cuffie $stato"
            echo $stato > "$STATODIR/cuffie"     # letto dalla schermata dell'organo
            [ -n "$avviso" ] && kill $avviso 2>/dev/null
            avviso=""
            # Con la schermata aperta l'avviso lo dà lei (zenity finirebbe dietro, nascosto)
            if pgrep -u "$(id -u)" -f "^python3 $SPLASH" >/dev/null; then
                :
            elif [ $stato = inserite ]; then
                zenity --warning --no-wrap --title="Organo" \
                    --text="CUFFIE INSERITE\n\nL'impianto della chiesa è in muto.\nStaccare le cuffie per riattivarlo." 9>&- &
                avviso=$!
            elif [ -n "$precedente" ]; then      # all'avvio, senza cuffie, niente avviso
                notify-send "Organo" "Cuffie staccate: impianto della chiesa attivo" 9>&-
            fi
        fi
        # Quando il master si riavvia, JACK può escludere GrandOrgue ("ProcessWriteSlaves error",
        # visto il 24/11): il processo resta vivo ma muto. Dopo 10 s senza porte, con il master
        # presente, lo si chiude con un errore: il ciclo in fondo lo riavvia come dopo un crash.
        porte=$(timeout 5 jack_lsp 2>/dev/null)
        pid_go=$(pgrep -u "$(id -u)" -x GrandOrgue | head -1)
        if [ -n "$pid_go" ] && [ "$(ps -o etimes= -p "$pid_go" | tr -d ' ')" -gt 120 ] &&
           echo "$porte" | grep -q '^system:playback' && ! echo "$porte" | grep -q '^GrandOrgue:'; then
            senza_porte=$((senza_porte + 1))
            if [ $senza_porte -ge 5 ]; then
                log "GrandOrgue senza porte JACK da 10 s: lo chiudo per farlo ripartire"
                kill -9 "$pid_go"
                senza_porte=0
            fi
        else
            senza_porte=0
        fi
        coppie=$(timeout 5 jack_lsp -c 2>/dev/null | awk '/^[^ ]/ { p = $0; next } { sub(/^ +/, ""); print p "|" $0 }')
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
avvia_registri
# 9>&- : un comando appeso della sorveglianza non deve tenere il lock (visto il 24/11: jack_lsp bloccato)
sorveglianza 9>&- &
SORVEGLIANZA=$!

# Chiusura normale (codice 0) = l'organista ha chiuso GrandOrgue: non lo riapre.
# Crash = lo riavvia, al massimo MAX_RIAVVII volte.
riavvii=0
while :; do
    log "avvio GrandOrgue $ORGANO"
    stato fase=organo "riavvii=$riavvii"
    [ $riavvii -gt 0 ] && avvia_splash
    # L'intro aspetta da sola che GrandOrgue abbia finito di caricare
    [ $riavvii -eq 0 ] && [ "$SUONA_INTRO" = 1 ] && \
        nice -n 15 python3 "$INTRO" >>"$LOGDIR/splash.log" 2>&1 9>&- &
    GrandOrgue "$ORGANO"
    rc=$?
    log "GrandOrgue terminato con codice $rc"
    if [ $rc -eq 0 ]; then
        stato fase=chiuso
        break
    fi
    riavvii=$((riavvii + 1))
    if [ $riavvii -gt $MAX_RIAVVII ]; then
        stato fase=errore_organo
        avvia_splash || zenity --error --no-wrap --title="Organo" \
            --text="GrandOrgue si è chiuso più volte per un errore.\nSpegnere e riaccendere il PC dell'organo."
        break
    fi
    sleep 3
done

kill $SORVEGLIANZA 2>/dev/null
pkill -u "$(id -u)" -x alsa_out
# Registra e ascolta: una riproduzione o registrazione in corso si chiude con la procedura di arresto
python3 /home/grandorgue/organo/brani.py ferma >>"$LOGDIR/brani.log" 2>&1 9>&-
