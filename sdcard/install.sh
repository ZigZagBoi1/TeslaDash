#!/bin/sh
# Sets TeslaDash up on Raspberry Pi OS Lite (Trixie or newer). Needs no internet.
# Runs by itself on a fresh card. By hand:  sudo sh /boot/firmware/dash/install.sh
set -e
B=/boot/firmware/dash
[ "$(id -u)" = 0 ] || { echo "run this with sudo"; exit 1; }
echo "TeslaDash setup, $(date)"

setting() { sed -n "s/^$1=//p" "$B/settings.conf" 2>/dev/null | tr -d '\r' | tail -1; }

mkdir -p /opt/dash
cp "$B"/*.py "$B/page.html" /opt/dash/

# Loads the driver for small SPI screens. Reads settings.conf at every start, so changing the
# screen later only takes an edit on the card.
cat > /etc/systemd/system/tesladash-screen.service <<'U'
[Unit]
Description=TeslaDash screen driver
DefaultDependencies=no
After=local-fs.target systemd-modules-load.service
Before=dash.service
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/sh /boot/firmware/dash/start.sh screen
[Install]
WantedBy=sysinit.target
U

# The dashboard itself: starts early, with priority over everything else.
# New files in the card's dash folder are picked up at every start.
cat > /etc/systemd/system/dash.service <<'U'
[Unit]
Description=TeslaDash
After=local-fs.target tesladash-screen.service
DefaultDependencies=no
[Service]
ExecStartPre=-/bin/sh /boot/firmware/dash/start.sh files
ExecStart=/usr/bin/python3 /opt/dash/server.py
Restart=always
RestartSec=1
StartLimitIntervalSec=0
Nice=-15
CPUSchedulingPolicy=rr
CPUSchedulingPriority=50
IOSchedulingClass=realtime
OOMScoreAdjust=-1000
[Install]
WantedBy=sysinit.target
U

# Optional hotspot for the phone view. A saved home Wi-Fi is tried first.
SSID=$(setting hotspot_name); KEY=$(setting hotspot_password)
if [ -n "$SSID" ] && [ "${#KEY}" -ge 8 ]; then
  nmcli con delete TeslaDash 2>/dev/null || true
  nmcli con add type wifi ifname "*" con-name TeslaDash ssid "$SSID" autoconnect yes \
    802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$KEY" connection.autoconnect-priority -10 ||
    echo "hotspot could not be created, the rest still works"
fi

# Nothing else may draw on the screen or slow down the start
for u in getty@tty1.service plymouth-start.service NetworkManager-wait-online.service \
  systemd-networkd-wait-online.service apt-daily.timer apt-daily-upgrade.timer man-db.timer \
  bluetooth.service hciuart.service ModemManager.service; do
  systemctl mask "$u" 2>/dev/null || true
done

# A watchdog restarts a frozen Pi
mkdir -p /etc/systemd/system.conf.d
printf '[Manager]\nRuntimeWatchdogSec=15\nRebootWatchdogSec=30\n' > /etc/systemd/system.conf.d/tesladash.conf
grep -q '^dtparam=watchdog=on' /boot/firmware/config.txt || printf '\ndtparam=watchdog=on\n' >> /boot/firmware/config.txt

systemctl daemon-reload
systemctl enable systemd-networkd tesladash-screen.service dash.service
sh "$B/start.sh" files
systemctl start systemd-networkd tesladash-screen.service || true
systemctl restart dash.service || true
echo "TeslaDash setup finished"
