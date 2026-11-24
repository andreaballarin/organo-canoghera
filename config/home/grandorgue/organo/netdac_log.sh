#!/bin/sh
# Copia sul PC organo i log di NetDaC, che tiene tutto in RAM e li perde a ogni riavvio.
# Una cartella per ogni avvio di NetDaC: ~/.log/organo/netdac/AAAA-MM-GG_HHMMSS/ (ora di NetDaC).
# Lanciato ogni minuto da cron (crontab -e di grandorgue):
#   * * * * * /home/grandorgue/organo/netdac_log.sh
# Autore: Andrea Ballarin

URL=http://10.0.0.100
DIR=/home/grandorgue/.log/organo/netdac
mkdir -p "$DIR"
T=$(mktemp); trap 'rm -f "$T"' EXIT

wget -q -T 5 -t 1 -O "$T" "$URL/stato.txt" || exit 0     # NetDaC spento o irraggiungibile
ora=$(sed -n 's/^ora=//p' "$T"); up=$(sed -n 's/^uptime_s=//p' "$T")
[ -n "$ora" ] && [ -n "$up" ] || exit 0

# ora di avvio di NetDaC: varia di un secondo tra una lettura e l'altra, quindi si confronta con l'ultima
b=$(( $(date -d "$ora" +%s) - up ))
pb=; [ -f "$DIR/.ultimo_avvio" ] && read pb pd < "$DIR/.ultimo_avvio"
if [ -n "$pb" ] && [ $((b - pb)) -lt 60 ] && [ $((pb - b)) -lt 60 ]; then
    d=$pd
else
    d=$(date -d "@$b" +%F_%H%M%S); echo "$b $d" > "$DIR/.ultimo_avvio"
fi
mkdir -p "$DIR/$d"
cp "$T" "$DIR/$d/stato.txt"
for f in avvio.txt jackd.txt net.txt; do
    wget -q -T 5 -t 1 -O "$DIR/$d/$f.tmp" "$URL/$f" && mv "$DIR/$d/$f.tmp" "$DIR/$d/$f"
done
rm -f "$DIR/$d"/*.tmp

find "$DIR" -mindepth 1 -maxdepth 1 -type d -mtime +180 -exec rm -rf {} +
