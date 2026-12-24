#!/bin/bash
# Cyberdeck on-device probe — run in xterm:  sudo cyberdeck-probe
# Captures WiFi/RF state that the persistent journal doesn't show live.
# Output: ~/cyberdeck-probe.txt (ark's home when run via sudo, copy out).
OUT="$HOME/cyberdeck-probe.txt"
{
echo "=== cyberdeck-probe $(date) ==="
echo "--- ip/mounts ---"; ip -br addr; hostname -I 2>/dev/null
echo "--- rfkill ---"; rfkill list 2>/dev/null; nmcli radio all 2>/dev/null
echo "--- nm dev status ---"; nmcli dev status 2>/dev/null
echo "--- iw reg ---"; iw reg get 2>/dev/null
echo "--- iw info/scan ---"; iw dev wlan0 info 2>/dev/null
iw dev wlan0 scan 2>/dev/null | grep -E "frequ|SSID|signal" | head -60
echo "--- nmcli wifi list ---"; nmcli dev wifi list 2>/dev/null | head -30
echo "--- lsmod rk915 ---"; lsmod | grep -i rk915
echo "--- firmware files ---"; ls -lh /lib/firmware/rk915* /usr/lib/firmware/rk915* 2>/dev/null
echo "--- dmesg rk915 (tail) ---"; dmesg 2>/dev/null | grep -i -E "rk915|wlan|firmware" | tail -30
echo "--- journal wifi/nm (this boot) ---"
journalctl -b --no-pager 2>/dev/null | grep -i -E "NetworkManager|wpa_supplicant|wlan0" | tail -40
echo "--- ping gateway/dns ---"
ping -c1 -W2 192.168.1.XXX 2>&1 | tail -2
ping -c1 -W2 deb.debian.org 2>&1 | tail -2
echo "--- done ---"
} > "$OUT" 2>&1
echo "written: $OUT"
