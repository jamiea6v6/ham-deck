#!/bin/sh
i=0
while [ $i -lt 60 ]; do
  {
    echo "=== snapshot $i $(date 2>/dev/null) uptime=$(cut -d' ' -f1 /proc/uptime 2>/dev/null) ==="
    echo "active: firstboot=$(systemctl is-active firstboot.service 2>/dev/null) es=$(systemctl is-active emulationstation.service 2>/dev/null) ogage=$(systemctl is-active ogage.service 2>/dev/null)"
    echo "--- ps ---"; ps aux 2>/dev/null | grep -E "emulationstation|ogage|retroarch|firstboot|expandto|dialog" | grep -v grep
    echo "--- journal tail ---"; journalctl -b --no-pager -n 25 2>&1 | tail -25
    echo "--- dmesg tail ---"; dmesg 2>/dev/null | tail -15
    echo "--- panic check ---"; dmesg 2>/dev/null | grep -i -E "panic|oops|call trace|watchdog|BUG:" | tail -10
  } > /boot/bootlog.tmp 2>&1 && mv /boot/bootlog.tmp /boot/bootlog.txt 2>/dev/null
  sync
  i=$((i+1))
  sleep 3
done
