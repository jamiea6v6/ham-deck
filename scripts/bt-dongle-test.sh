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
echo "=== verdict ==="
if btmgmt info 2>/dev/null | grep -q "hci0"; then
  echo "PASS: mgmt sees hci0 — this dongle works. Next: bluetoothctl scan on"
else
  echo "FAIL: no controller in mgmt (clone-init timeout like the 6655:8771) — leave it"
fi
