#!/bin/sh

echo "CPU performance governor "
echo performance >/sys/devices/system/cpu/cpufreq/policy0/scaling_governor
echo performance >/sys/devices/system/cpu/cpufreq/policy1/scaling_governor
echo performance >/sys/devices/system/cpu/cpufreq/policy2/scaling_governor
echo performance >/sys/devices/system/cpu/cpufreq/policy3/scaling_governor


echo "eth0 IP=10.0.0.100"
/sbin/ifconfig eth0 10.0.0.100 netmask 255.255.255.0 up
sleep 5

echo "Starting Jack Audio"
/usr/bin/jackd -R -d alsa -r 48000 -p 256 >/var/www/data/jackd.txt 2>&1 &
sleep 3

echo "Starting netone client n.1, 8ch"
/usr/bin/jack_netsource -H 10.0.0.101 -i 8 -o 0 -I 0 -O 0 -n 2 -N net >/var/www/data/net.txt 2>&1 &
sleep 2

echo "Connect netone client n.1 to system playback, 8ch"
/usr/bin/jack_connect net:capture_1 system:playback_3
/usr/bin/jack_connect net:capture_2 system:playback_4
/usr/bin/jack_connect net:capture_3 system:playback_3
/usr/bin/jack_connect net:capture_4 system:playback_4
/usr/bin/jack_connect net:capture_5 system:playback_3
/usr/bin/jack_connect net:capture_6 system:playback_4
/usr/bin/jack_connect net:capture_7 system:playback_1
/usr/bin/jack_connect net:capture_8 system:playback_2
#/usr/bin/jack_connect net:capture_1 system:playback_1
#/usr/bin/jack_connect net:capture_2 system:playback_2
#/usr/bin/jack_connect net:capture_3 system:playback_3
#/usr/bin/jack_connect net:capture_4 system:playback_4
#/usr/bin/jack_connect net:capture_5 system:playback_5
#/usr/bin/jack_connect net:capture_6 system:playback_6
#/usr/bin/jack_connect net:capture_7 system:playback_7
#/usr/bin/jack_connect net:capture_8 system:playback_8

#echo "Input L/R to net:playback 1/2"
#/usr/bin/jack_connect system:capture_1 net:playback_1
#/usr/bin/jack_connect system:capture_2 net:playback_2

#echo "Input L/R to system:playback ALL"
#/usr/bin/jack_connect system:capture_1 system:playback_1
#/usr/bin/jack_connect system:capture_1 system:playback_2
#/usr/bin/jack_connect system:capture_1 system:playback_3
#/usr/bin/jack_connect system:capture_1 system:playback_4
#/usr/bin/jack_connect system:capture_1 system:playback_5
#/usr/bin/jack_connect system:capture_1 system:playback_6

#/usr/bin/jack_connect system:capture_2 system:playback_1
#/usr/bin/jack_connect system:capture_2 system:playback_2
#/usr/bin/jack_connect system:capture_2 system:playback_3
#/usr/bin/jack_connect system:capture_2 system:playback_4


#echo "Starting netone client n.2, 8ch"
#/usr/bin/jack_netsource -H 10.0.0.102 -i 8 -o 0 -I 0 -O 0 -n 2 -N net2 >/var/www/data/net2.txt 2>&1 &
#sleep 1
#echo "Connect netone client n.2 to system playback, 8ch"
#/usr/bin/jack_connect net2:capture_1 system:playback_1
#/usr/bin/jack_connect net2:capture_2 system:playback_2
#/usr/bin/jack_connect net2:capture_3 system:playback_3
#/usr/bin/jack_connect net2:capture_4 system:playback_4
#/usr/bin/jack_connect net2:capture_5 system:playback_5
#/usr/bin/jack_connect net2:capture_6 system:playback_6
#/usr/bin/jack_connect net2:capture_7 system:playback_7
#/usr/bin/jack_connect net2:capture_8 system:playback_8

#echo "Starting netone client n.3, 8ch"
#/usr/bin/jack_netsource -H 10.0.0.103 -i 8 -o 0 -I 0 -O 0 -n 2 -N net3 >/var/www/data/net3.txt 2>&1 &
#sleep 1
#echo "Connect netone client n.2 to system playback, 8ch"
#/usr/bin/jack_connect net3:capture_1 system:playback_1
#/usr/bin/jack_connect net3:capture_2 system:playback_2
#/usr/bin/jack_connect net3:capture_3 system:playback_3
#/usr/bin/jack_connect net3:capture_4 system:playback_4
#/usr/bin/jack_connect net3:capture_5 system:playback_5
#/usr/bin/jack_connect net3:capture_6 system:playback_6
#/usr/bin/jack_connect net3:capture_7 system:playback_7
#/usr/bin/jack_connect net3:capture_8 system:playback_8


amixer sset Master 240 on
#amixer sset Master 255 on 

