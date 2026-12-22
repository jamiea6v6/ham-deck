#!/bin/bash
# bt-test — 30-second Bluetooth dongle verdict for the HamDeck (run in store).
# Plug dongle into hub, run: sudo bt-test
echo "=== USB Bluetooth candidates ==="
lsusb | grep -iE "bluetooth|0a12:|0bda:|0a5c:|8087:|6655:"
echo "=== bring-up ==="
hciconfig hci0 up 2>/dev/null; sleep 2
hciconfig hci0 2>/dev/null | grep -E "hci0|UP|RUNNING|Address" | head -3
echo "=== mgmt view (the money line) ==="
btmgmt info 2>&1 | head -6
echo "=== bluetoothd view ==="
timeout 10 bluetoothctl show 2>&1 | grep -E "Controller|Powered|Discovering|Address" | head -5
echo "=== scan demo (8s, nearby devices prove RX) ==="
timeout 10 bluetoothctl scan on 2>&1 | grep -E "NEW|Device" | head -8
bluetoothctl scan off >/dev/null 2>&1
echo "=== verdict ==="
N=$(btmgmt info 2>/dev/null | sed -n 's/.*Index list with \([0-9]*\) item.*/\1/p')
P=$(bluetoothctl show 2>/dev/null | grep -c "Powered: yes")
if [ "${N:-0}" -ge 1 ] && [ "$P" -ge 1 ]; then
  echo "PASS: mgmt index=$N, adapter powered — this dongle works"
else
  echo "FAIL (index=${N:-?} powered=$P): clone-init timeout class — leave it / replug+retry"
fi
