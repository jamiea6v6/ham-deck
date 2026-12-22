#!/bin/sh
mkdir -p /mnt/bootcap
mount -t vfat /dev/mmcblk0p1 /mnt/bootcap 2>/dev/null
D=/mnt/bootcap
touch $D/.wtest 2>/dev/null || D=/boot
rm -f $D/.wtest 2>/dev/null
echo "capture3 start $(cat /proc/uptime)" > $D/bootlog.txt
sync
i=0
while [ $i -lt 90 ]; do
  {
    echo "=== snap $i uptime=$(cut -d' ' -f1 /proc/uptime) D=$D ==="
    echo "--- procs ---"
    for p in /proc/[0-9]*/comm; do echo "$p $(cat $p 2>/dev/null)"; done | head -60
    echo "--- mounts boot/root ---"; grep -E " / | /boot " /proc/mounts
    echo "--- journal run log tail ---"; tail -c 3000 /run/log/journal/*/*.journal 2>/dev/null | strings | tail -25
    echo "--- dmesg tail ---"; dmesg 2>/dev/null | tail -12
    echo "--- panic ---"; dmesg 2>/dev/null | grep -i -E "panic|oops|call trace|watchdog|BUG:" | tail -8
  } > $D/bootlog.tmp 2>&1 && mv $D/bootlog.tmp $D/bootlog.txt 2>/dev/null
  sync
  i=$((i+1))
  sleep 2
done
