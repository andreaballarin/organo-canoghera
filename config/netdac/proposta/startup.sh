#!/bin/sh
# NetDaC - avvio dell'impianto audio dell'organo.
# Lo esegue rcS come root (BusyBox ash), dopo aver copiato questo file in RAM e smontato la chiavetta.
# Riceve 8 canali dal PC organo (jack_netsource -> netone) e li manda alle uscite della scheda audio.
# Autore: Andrea Ballarin

# --- Impostazioni ------------------------------------------------------------
IP=10.0.0.100
RATE=48000
PERIODO=256
VOLUME=240
# canale dal PC organo : uscita della scheda (come lo startup.sh del 18/01/2018)
MAPPA="1:3 2:4 3:3 4:4 5:3 6:4 7:1 8:2"
# Solo per le prove fuori da NetDaC; all'avvio normale valgono i valori dopo ":-"
PC_ORGANO=${PC_ORGANO:-10.0.0.101}
DRIVER=${DRIVER:-alsa}
SCHERMO=${SCHERMO:-/dev/tty1}

D=/var/www/data                       # pubblicata dal server web: http://10.0.0.100/
LOG=$D/avvio.txt
export JACK_NO_START_SERVER=1         # jack_lsp & co. non devono avviare un jackd da soli
mkdir -p $D

log() { echo "$(date +%T) $*" | tee -a $LOG; }

# --- Preparazione ------------------------------------------------------------
log "NetDaC: avvio"
for g in /sys/devices/system/cpu/cpufreq/policy*/scaling_governor; do
    echo performance > "$g"
done 2>/dev/null

# Chiavi SSH dalla chiavetta (il root filesystem è in RAM e le perde a ogni avvio)
CHIAVI=0
if mount -o ro /dev/disk/by-uuid/1010-1010 /mnt 2>/dev/null; then
    if [ -r /mnt/ssh/authorized_keys ]; then
        mkdir -p /root/.ssh
        cp /mnt/ssh/authorized_keys /root/.ssh/authorized_keys
        chmod 700 /root /root/.ssh
        chmod 600 /root/.ssh/authorized_keys
        CHIAVI=$(grep -cE '^(ecdsa-|ssh-)' /root/.ssh/authorized_keys)
    fi
    if [ -r /mnt/ssh/dropbear_ecdsa_host_key ]; then
        # chiave dell'host fissa: senza, dropbear ne crea una nuova a ogni avvio e ssh rifiuta il collegamento
        mkdir -p /etc/dropbear
        cp /mnt/ssh/dropbear_ecdsa_host_key /etc/dropbear/
        chmod 600 /etc/dropbear/dropbear_ecdsa_host_key
        /etc/init.d/S50dropbear restart >/dev/null 2>&1
    fi
    umount /mnt
fi
log "SSH: $CHIAVI chiavi autorizzate"
# dropbear cerca il nome di chi si collega; senza un DNS che risponda aspetta 20 s. Con /etc/hosts è immediato.
i=1; while [ $i -lt 255 ]; do echo "10.0.0.$i lan-$i"; i=$((i+1)); done >> /etc/hosts

# Rete: aspetta la scheda di rete e il cavo, ma non all'infinito
n=0; while [ ! -e /sys/class/net/eth0 ] && [ $n -lt 30 ]; do sleep 1; n=$((n+1)); done
ifconfig eth0 $IP netmask 255.255.255.0 up || log "ERRORE: eth0 non trovata"
n=0; while [ "$(cat /sys/class/net/eth0/carrier 2>/dev/null)" != 1 ] && [ $n -lt 10 ]; do sleep 1; n=$((n+1)); done
log "Rete: eth0 $IP, cavo $(cat /sys/class/net/eth0/carrier 2>/dev/null)"

# Scheda audio: aspetta che il driver l'abbia registrata
if [ "$DRIVER" = alsa ]; then
    n=0; while ! grep -q '^ *0 \[' /proc/asound/cards 2>/dev/null && [ $n -lt 20 ]; do sleep 1; n=$((n+1)); done
    amixer -q sset Master $VOLUME on 2>/dev/null || log "Volume: controllo Master non trovato"
fi

# --- JACK e ricezione dal PC organo -------------------------------------------
jack_pronto() {   # aspetta fino a $1 secondi che risponda il server JACK
    n=0; while ! jack_lsp >/dev/null 2>&1; do
        [ $n -ge $1 ] && return 1; sleep 1; n=$((n+1))
    done
}

avvia_jack() {
    killall jack_netsource jackd 2>/dev/null; sleep 1
    log "JACK: avvio ($DRIVER, $RATE Hz, $PERIODO campioni)"
    jackd -R -d $DRIVER -r $RATE -p $PERIODO >>$D/jackd.txt 2>&1 &
    jack_pronto 10 || { log "ERRORE: JACK non risponde"; return 1; }
}

avvia_ricezione() {
    killall jack_netsource 2>/dev/null
    log "Ricezione: jack_netsource verso $PC_ORGANO, 8 canali"
    jack_netsource -H $PC_ORGANO -i 8 -o 0 -I 0 -O 0 -n 2 -N net >>$D/net.txt 2>&1 &
    n=0; while ! jack_lsp 2>/dev/null | grep -q '^net:capture_8$'; do
        [ $n -ge 10 ] && { log "ERRORE: porte net:capture non create"; return 1; }
        sleep 1; n=$((n+1))
    done
    ERR_COLL=0
    for m in $MAPPA; do
        jack_connect net:capture_${m%:*} system:playback_${m#*:} 2>/dev/null ||
            { log "ERRORE: collegamento $m (uscita inesistente?)"; ERR_COLL=$((ERR_COLL+1)); }
    done
    log "Collegamenti: $MAPPA"
}

# --- Riquadro di stato (schermo HDMI) e file per la dashboard -----------------
# stato.txt (chiave=valore) è letto dalla dashboard via http://10.0.0.100/stato.txt o via SSH.
VERDE=$(printf '\033[1;32m'); ROSSO=$(printf '\033[1;31m'); NORMALE=$(printf '\033[0m')
esito() { [ "$1" = OK ] && echo "${VERDE}OK    ${NORMALE}" || echo "${ROSSO}ERRORE${NORMALE}"; }

misura() {
    s_cavo=ERRORE; [ "$(cat /sys/class/net/eth0/carrier 2>/dev/null)" = 1 ] && s_cavo=OK
    v_vel=$(cat /sys/class/net/eth0/speed 2>/dev/null)
    s_organo=ERRORE; ping -c 1 -W 1 $PC_ORGANO >/dev/null 2>&1 && s_organo=OK
    v_scheda=$(sed -n 's/^ *0 \[[^]]*\]: *//p' /proc/asound/cards 2>/dev/null)
    s_scheda=ERRORE; [ -n "$v_scheda" ] && s_scheda=OK; [ "$DRIVER" != alsa ] && { s_scheda=OK; v_scheda="driver $DRIVER"; }
    s_jack=ERRORE; pidof jackd >/dev/null && s_jack=OK
    s_net=ERRORE; pidof jack_netsource >/dev/null && s_net=OK
    v_xrun=$(grep -ci xrun $D/jackd.txt 2>/dev/null)
    s_ssh=ERRORE; pidof dropbear >/dev/null && [ "$CHIAVI" -gt 0 ] && s_ssh=OK
    s_uscite=ERRORE; [ "$ERR_COLL" = 0 ] && s_uscite=OK
}

scrivi_stato() {
    cat > $D/stato.tmp <<EOF
ora=$(date '+%F %T')
uptime_s=$(cut -d. -f1 /proc/uptime)
ip=$IP
cavo=$s_cavo
velocita_mbs=$v_vel
pc_organo=$PC_ORGANO
pc_organo_ping=$s_organo
scheda=$v_scheda
scheda_stato=$s_scheda
jack=$s_jack
rate=$RATE
periodo=$PERIODO
xrun=$v_xrun
ricezione=$s_net
mappa=$MAPPA
uscite=$s_uscite
collegamenti_falliti=$ERR_COLL
volume=$VOLUME
ssh=$s_ssh
riavvii=$RIAVVII
EOF
    mv $D/stato.tmp $D/stato.txt
}

riquadro() {
    {
        printf '\033[H\033[J'
        echo "================================================================"
        echo "  NetDaC - impianto audio dell'organo            $(date '+%d/%m %H:%M')"
        echo "================================================================"
        echo "  Rete       $(esito $s_cavo) eth0 $IP  ${v_vel:-?} Mb/s"
        echo "  PC organo  $(esito $s_organo) $PC_ORGANO risponde al ping"
        echo "  Scheda     $(esito $s_scheda) $v_scheda"
        echo "  JACK       $(esito $s_jack) $RATE Hz, $PERIODO campioni, xrun $v_xrun"
        echo "  Ricezione  $(esito $s_net) 8 canali dal PC organo"
        echo "  Uscite     $(esito $s_uscite) canale:uscita $MAPPA"
        echo "  SSH        $(esito $s_ssh) $CHIAVI chiavi autorizzate"
        echo "----------------------------------------------------------------"
        echo "  Volume $VOLUME   collegamenti falliti: $ERR_COLL"
        echo "  Riavvii automatici: $RIAVVII"
        echo "  Log e stato: http://$IP/avvio.txt  jackd.txt  net.txt  stato.txt"
        echo "================================================================"
        [ "$1" ] && echo "  $1"
    } > $SCHERMO 2>/dev/null
}

# --- Sorveglianza: rilancia JACK o la ricezione se si fermano -------------------
sorveglia() {
    prima=""
    while true; do
        if ! pidof jackd >/dev/null; then
            log "JACK fermo: riavvio"; RIAVVII=$((RIAVVII+1))
            avvia_jack && avvia_ricezione
        elif ! pidof jack_netsource >/dev/null; then
            log "Ricezione ferma: riavvio"; RIAVVII=$((RIAVVII+1))
            avvia_ricezione
        fi
        misura; scrivi_stato
        ora="$s_cavo$s_organo$s_scheda$s_jack$s_net$s_uscite$s_ssh$RIAVVII"
        if [ "$ora" != "$prima" ]; then
            [ -n "$prima" ] && log "Stato cambiato: rete $s_cavo, PC organo $s_organo, JACK $s_jack, ricezione $s_net"
            riquadro "Premere Invio per il login"
            prima=$ora
        fi
        sleep 5
    done
}

RIAVVII=0; ERR_COLL=0
avvia_jack && avvia_ricezione
log "Avvio completato"
sorveglia </dev/null >/dev/null 2>&1 &
