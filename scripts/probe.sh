#!/bin/sh
# firstboot-time probe (probe v1, run by the firstboot.sh wrapper on BOOT):
# logs state, tries to mount mmcblk1 (the then-assumed eMMC slot — wrong on
# this unit, eMMC is mmcblk2 once the overlay is applied) and copies any
# DTBs to BOOT/emmc-dtbs/. Kept for history; probe-init.sh supersedes it.
LOG=/boot/probe.txt
mount -o remount,rw /boot 2>/dev/null || true
{
  echo "=== probe $(date 2>/dev/null || echo no-date) ==="
  echo "=== compatible ==="; cat /proc/device-tree/compatible 2>/dev/null; echo
  echo "=== model ==="; cat /proc/device-tree/model 2>/dev/null; echo
  echo "=== cmdline ==="; cat /proc/cmdline 2>/dev/null; echo
  echo "=== lsblk ==="; lsblk -o NAME,SIZE,FSTYPE,LABEL 2>/dev/null
  echo "=== mounts ==="; mount 2>/dev/null | head -40
  echo "=== mmcblk1p1 ==="
  mkdir -p /mnt/emmc1 2>/dev/null
  mount -o ro /dev/mmcblk1p1 /mnt/emmc1 2>/dev/null && echo MOUNTED1
  ls -la /mnt/emmc1 2>/dev/null | head -120
  echo "=== dtb/ini ==="
  find /mnt/emmc1 -maxdepth 4 -type f \( -name "*.dtb" -o -name "*.ini" -o -name "*boot*" \) 2>/dev/null | head -120
  mkdir -p /boot/emmc-dtbs 2>/dev/null
  cp -a /mnt/emmc1/*.dtb /mnt/emmc1/*.ini /boot/emmc-dtbs/ 2>/dev/null
  find /mnt/emmc1 -maxdepth 4 -name "*.dtb" -exec cp -a {} /boot/emmc-dtbs/ \; 2>/dev/null
  echo "=== boot.ini ==="; sed -n "1,200p" /mnt/emmc1/boot.ini 2>/dev/null
  echo "=== dmesg tail ==="; dmesg 2>/dev/null | tail -160
  echo "=== done ==="
} > "$LOG" 2>&1
sync
