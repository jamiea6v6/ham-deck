#!/bin/bash
# Apply the known-good XF40H boot config to a freshly imaged dArkOS4Clone SD.
# Usage: sudo ./apply-xf40h-boot.sh /dev/sdX    (the 29.1G USB card!)
# Review before running: it writes Image/DTB/logo/boot.ini to the BOOT
# partition, disables firstboot.service, and preseeds WiFi (wifi/ dir).
set -euo pipefail
DEV=${1:?usage: apply-xf40h-boot.sh /dev/sdX}
SIZE=$(lsblk -ndso SIZE "$DEV")
echo "Target $DEV ($SIZE) — must be the 29.1G USB SD. Ctrl-C now if wrong."
sleep 3
case "$SIZE" in *29.1G*) ;; *) echo "Refusing: unexpected size $SIZE"; exit 1;; esac
REPO=$(cd "$(dirname "$0")/.." && pwd)
MNT=$(mktemp -d)
ROOT=$(mktemp -d)
cleanup() { sudo umount "$MNT" 2>/dev/null; sudo umount "$ROOT" 2>/dev/null; rmdir "$MNT" "$ROOT" 2>/dev/null; }
trap cleanup EXIT
sudo mount -o rw "${DEV}p1" "$MNT"
sudo mount -o rw "${DEV}p2" "$ROOT"
# Kernel + DTB + logo: from the image's own consoles/ tree (5.10 pair).
sudo cp "$MNT/consoles/kernel/5.10/Image" "$MNT/Image"
sudo cp "$REPO/device-trees/clone-5.10-rk3326-xf40h-linux.dtb" "$MNT/rk3326-xf40h-linux.dtb"
sudo cp "$MNT/consoles/logo/720P/logo.bmp" "$MNT/logo.bmp"
# boot.ini: known-good (eMMC overlay, no probe init). boot.ini.probe-init
# is the headless-probe variant.
sudo cp "$REPO/boot/boot.ini" "$MNT/boot.ini"
# Rootfs: skip firstboot's expandtoexfat/clone dialog flow for the smoke
# test (EASYROMS expansion is cosmetic; can be done later from ES/tools).
sudo systemctl --root="$ROOT" disable firstboot.service || true
# WiFi preseed + SSH enable (manual symlink: systemctl --root chroot
# update-rc.d fails with Exec format error on the x86 host).
sudo cp "$REPO/wifi/example-WiFi.nmconnection" \
  "$ROOT/etc/NetworkManager/system-connections/example-WiFi.nmconnection"
sudo chmod 600 "$ROOT/etc/NetworkManager/system-connections/example-WiFi.nmconnection"
sudo ln -sfn /lib/systemd/system/ssh.service \
  "$ROOT/etc/systemd/system/multi-user.target.wants/ssh.service"
sudo sync
echo "Done. Unmounted cleanly by trap. Boot the handheld from this card."
echo "Shutdown hygiene: ES power-off menu or hold-power — never hard-cut"
echo "(btrfs on this rootfs corrupts under unclean power-offs)."
