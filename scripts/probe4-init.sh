#!/bin/sh
mount -t proc proc /proc 2>/dev/null
mount -t sysfs sysfs /sys 2>/dev/null
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
mkdir -p /run 2>/dev/null
sleep 2
mount -o rw /dev/mmcblk0p1 /boot 2>/dev/null
LOG=/boot/probe4.txt
: > $LOG 2>/dev/null
log() { echo "[$1] $(cat /proc/uptime 2>/dev/null | cut -d' ' -f1)" >> $LOG; sync; }
log "probe4 start"
echo "cmdline: $(cat /proc/cmdline)" >> $LOG; sync
echo "compatible: $(tr '\0' ' ' < /proc/device-tree/compatible)" >> $LOG; sync
lsblk -o NAME,SIZE,FSTYPE,LABEL >> $LOG 2>&1; sync
echo "sdio: $(ls /sys/bus/sdio/devices/ 2>/dev/null)" >> $LOG; sync
ls -lh /lib/firmware/rk915*.bin >> $LOG 2>&1; sync
log "modprobe rk915 starting"
timeout 25 modprobe rk915 >> $LOG 2>&1
echo "modprobe rk915 rc=$?" >> $LOG; sync
log "after rk915"
lsmod >> $LOG 2>&1; sync
ip link >> $LOG 2>&1; sync
iw dev >> $LOG 2>&1; sync
echo "--- dmesg rk915/wifi ---" >> $LOG
dmesg 2>/dev/null | grep -i -E "rk915|wlan|wireless|firmware" | tail -40 >> $LOG; sync
log "done, exec init"
exec /sbin/init "$@"
