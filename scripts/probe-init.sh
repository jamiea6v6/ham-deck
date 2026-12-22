#!/bin/sh
# PID1 probe v2 — runs as init=/sbin/probe-init.sh, dumps MMC/eMMC state to
# BOOT/probe2.txt, copies any DTBs found on mounted partitions to
# BOOT/emmc-dtbs/, then execs real init. This is the script whose probe3
# run captured the factory DTB off the internal eMMC.
mount -t proc proc /proc 2>/dev/null
mount -t sysfs sysfs /sys 2>/dev/null
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
mkdir -p /run /mnt/emmc /tmp 2>/dev/null
sleep 3
mount -o remount,rw /boot 2>/dev/null || mount -o rw /dev/mmcblk0p1 /boot 2>/dev/null || true
LOG=/boot/probe2.txt
{
  echo "=== probe2 $(date 2>/dev/null || echo no-date) ==="
  echo "=== cmdline ==="; cat /proc/cmdline 2>/dev/null; echo
  echo "=== compatible ==="; cat /proc/device-tree/compatible 2>/dev/null | tr "\0" " "; echo
  echo "=== model ==="; cat /proc/device-tree/model 2>/dev/null | tr "\0" " "; echo
  echo "=== mmc devices ==="; ls -l /sys/bus/mmc/devices/ 2>/dev/null
  for d in /sys/bus/mmc/devices/*; do echo "--- $d ---"; echo type=$(cat $d/type 2>/dev/null); echo name=$(cat $d/name 2>/dev/null); echo uevent:; cat $d/uevent 2>/dev/null; done
  echo "=== block devs ==="; ls -l /dev/mmcblk* /dev/sd* 2>/dev/null
  echo "=== lsblk ==="; lsblk -o NAME,SIZE,FSTYPE,LABEL 2>/dev/null
  echo "=== /proc/partitions ==="; cat /proc/partitions 2>/dev/null
  echo "=== try mount all partitions ==="
  for p in /dev/mmcblk*p* /dev/mmcblk1* /dev/mmcblk2*; do
    [ -b "$p" ] || continue
    echo "### $p ###"
    mkdir -p /mnt/emmc 2>/dev/null
    mount -o ro "$p" /mnt/emmc 2>/dev/null && { echo MOUNTED $p; ls -la /mnt/emmc 2>/dev/null | head -60; find /mnt/emmc -maxdepth 3 -type f \( -name "*.dtb" -o -name "*.ini" -o -name "*boot*" -o -name "emuelec*" \) 2>/dev/null | head -60; mkdir -p /boot/emmc-dtbs 2>/dev/null; cp -a /mnt/emmc/*.dtb /mnt/emmc/*.ini /mnt/emmc/boot.ini /boot/emmc-dtbs/ 2>/dev/null; find /mnt/emmc -maxdepth 3 -name "*.dtb" -exec cp -a {} /boot/emmc-dtbs/ \; 2>/dev/null; sed -n "1,120p" /mnt/emmc/boot.ini 2>/dev/null; umount /mnt/emmc 2>/dev/null; }
  done
  echo "=== copy running dt ==="
  mkdir -p /boot/running-dt 2>/dev/null
  cp -a /proc/device-tree /boot/running-dt/device-tree 2>/dev/null
  echo "=== dmesg mmc/emmc/sdio ==="
  dmesg 2>/dev/null | grep -i "mmc\|emmc\|dwmmc\|sdio\|sdhci" | tail -120
  echo "=== dmesg tail ==="; dmesg 2>/dev/null | tail -80
  echo "=== done ==="
} > "$LOG" 2>&1
cp -a "$LOG" /boot/probe2-copy.txt 2>/dev/null
sync
exec /sbin/init "$@"
