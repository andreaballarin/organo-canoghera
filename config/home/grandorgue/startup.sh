#!/bin/sh

jackd -R -S -d netone 2>/dev/null >/dev/null &
#/usr/bin/jackd -ddummy -r48000 -p256 -C8 -P8 &

#Attendi l'avvio di Jack
while [ "`jack_wait -c 2>/dev/null`" != "running" ]
do
sleep 1
done

#Attendi la connessione effettiva col master
while [ `jack_lsp -L 2>/dev/null|wc -c` -eq 0 ]
do
sleep 1
done

GrandOrgue velesovo4.organ &
