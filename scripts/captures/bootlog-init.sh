#!/bin/sh
mount -t proc proc /proc 2>/dev/null
mount -t sysfs sysfs /sys 2>/dev/null
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
mkdir -p /run 2>/dev/null
mount -o remount,rw /boot 2>/dev/null || mount -o rw /dev/mmcblk0p1 /boot 2>/dev/null || true
(
  sleep 40
  {
    echo "=== bootlog capture $(date 2>/dev/null) ==="
    echo "=== systemctl ogage/es ==="
    systemctl status ogage.service emulationstation.service --no-pager 2>&1 | head -60
    echo "=== dri ==="; ls -la /dev/dri/ 2>&1; cat /sys/class/drm/card*/status 2>/dev/null; ls /sys/class/drm/ 2>/dev/null
    echo "=== ps ==="; ps aux 2>/dev/null | head -40
    echo "=== journal ogage/es ==="
    journalctl -b --no-pager -u ogage.service -u emulationstation.service 2>&1 | tail -120
    echo "=== journal tail ==="
    journalctl -b --no-pager 2>&1 | tail -80
    echo "=== dmesg drm/panel/mali ==="
    dmesg 2>/dev/null | grep -i -E "drm|panel|dsi|mali|vop|backlight|error|fail" | tail -80
  } > /boot/bootlog.txt 2>&1
  sync
) &
exec /sbin/init "$@"
