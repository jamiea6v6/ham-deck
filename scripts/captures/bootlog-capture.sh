#!/bin/sh
sleep 15
{
  echo "=== bootlog capture $(date 2>/dev/null) uptime=$(cat /proc/uptime) ==="
  echo "=== systemctl ogage/es ==="
  systemctl status ogage.service emulationstation.service --no-pager 2>&1 | head -60
  echo "=== dri ==="; ls -la /dev/dri/ 2>&1; for f in /sys/class/drm/card*-*/status; do echo "$f=$(cat $f 2>/dev/null)"; done; ls /sys/class/drm/ 2>/dev/null
  echo "=== ps ==="; ps aux 2>/dev/null | head -40
  echo "=== sdio devices ==="; ls -la /sys/bus/sdio/devices/ 2>/dev/null; for d in /sys/bus/sdio/devices/*; do echo "--- $d"; cat $d/vendor $d/device $d/class 2>/dev/null; done
  echo "=== net ==="; ip -br addr 2>/dev/null; iw dev 2>/dev/null
  echo "=== bluetooth ==="; hciconfig -a 2>&1 | head -20; bluetoothctl show 2>&1 | head -10; ls /sys/class/bluetooth/ 2>/dev/null
  echo "=== journal ogage/es ==="
  journalctl -b --no-pager -u ogage.service -u emulationstation.service 2>&1 | tail -150
  echo "=== journal tail ==="
  journalctl -b --no-pager 2>&1 | tail -100
  echo "=== dmesg drm/panel/mali/bt ==="
  dmesg 2>/dev/null | grep -i -E "drm|panel|dsi|mali|vop|backlight|bluetooth|hci|error|fail|panic|oops" | tail -100
} > /boot/bootlog.txt 2>&1
sync
