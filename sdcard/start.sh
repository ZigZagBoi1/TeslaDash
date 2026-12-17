#!/bin/sh
# Runs at every start of the Pi, so editing a file on the card is all an update takes.
#   start.sh screen   load the driver for the screen named in settings.conf
#   start.sh files    copy the app off the card and set up the CAN adapter
B=/boot/firmware/dash

setting() { sed -n "s/^$2=//p" "$B/$1" 2>/dev/null | tr -d '\r' | tail -1; }

case "$1" in
screen)
  case "$(setting settings.conf screen)" in
    pitft28r) set -- pitft28-resistive rotate=90 speed=16000000 fps=20 ;;
    pitft28c) set -- pitft28-capacitive rotate=90 speed=16000000 fps=20 ;;
    pitft35r) set -- pitft35-resistive rotate=90 speed=16000000 fps=20 ;;
    overlay:*) set -- $(setting settings.conf screen | sed 's/^overlay://; s/,/ /g') ;;
    *) exit 0 ;;                       # hdmi or an official display: nothing to load
  esac
  # Loaded here and not from config.txt, because that crashed a Pi 2 at boot
  before=$(ls /dev/fb* 2>/dev/null | wc -l)
  dtoverlay "$@" || exit 0
  for i in 1 2 3 4 5 6 7 8 9 10; do
    [ "$(ls /dev/fb* 2>/dev/null | wc -l)" -gt "$before" ] && break; sleep 0.5
  done
  ;;
files)
  cp "$B"/*.py "$B/page.html" /opt/dash/
  # 500 kbit/s. Listen-only in the adapter itself unless controls.conf says tx=on.
  LO=yes; [ "$(setting controls.conf tx)" = on ] && LO=no
  N=/etc/systemd/network/80-can.network
  W=$(printf '[Match]\nName=can0\n[CAN]\nBitRate=500000\nListenOnly=%s' $LO)
  if [ "$(cat $N 2>/dev/null)" != "$W" ]; then
    mkdir -p /etc/systemd/network; echo "$W" > $N
    networkctl reload 2>/dev/null && networkctl reconfigure can0 2>/dev/null
  fi
  exit 0
  ;;
esac
