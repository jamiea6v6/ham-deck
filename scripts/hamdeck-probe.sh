#!/bin/bash
# HamDeck peripheral enumeration probe — snapshot USB/serial/audio state.
# Usage: sudo hamdeck-probe [label]   (label shown in header, e.g. nanovna)
OUT="$HOME/hamdeck-probe-$(date +%H%M%S)${1:+-$1}.txt"
{
echo "=== HamDeck probe ${1:-baseline} $(date) ==="
echo "--- lsusb ---"; lsusb
echo "--- lsusb -t ---"; lsusb -t 2>/dev/null
echo "--- ttyUSB/ACM ---"; ls -l /dev/ttyUSB* /dev/ttyACM* 2>&1
echo "--- aplay ---"; aplay -l 2>&1 | grep -E "card|USB"
echo "--- pactl cards/sinks/sources ---"
pactl list short cards 2>/dev/null; pactl list short sinks 2>/dev/null; pactl list short sources 2>/dev/null
echo "--- lsmod serial/bt/acm ---"; lsmod | grep -E "ch341|cp210|ftdi|pl2303|cdc_acm|usb_serial|btusb" || true
echo "--- kernel usb (last 3 min) ---"
journalctl -k -b --no-pager --since "-3 min" 2>/dev/null | grep -iE "usb|tty|cdc|ch34|ftdi|cp210|pl2303|audio" | tail -30
echo "--- per-device descriptors (non-hub/root) ---"
for d in /sys/bus/usb/devices/[0-9]-[0-9]*; do
  [ -f "$d/idVendor" ] || continue
  v=$(cat "$d/idVendor"); p=$(cat "$d/idProduct")
  case "$v:$p" in 1d6b:*|2109:2817) continue;; esac
  drv=$(readlink "$d/driver" 2>/dev/null | xargs -r basename)
  echo "DEV $d VID=$v PID=$p driver=$drv product=$(cat $d/product 2>/dev/null) manufacturer=$(cat $d/manufacturer 2>/dev/null)"
  for i in $d:*; do
    [ -d "$i" ] || continue
    idrv=$(readlink "$i/driver" 2>/dev/null | xargs -r basename)
    echo "  IFACE $(basename $i) class=$(cat $i/bInterfaceClass 2>/dev/null) driver=${idrv:-none}"
  done
done
echo "=== end probe ==="
} > "$OUT" 2>&1
echo "written: $OUT"
