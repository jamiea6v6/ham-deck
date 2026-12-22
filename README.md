# Ultraball XF40H (RK3326) → dArkOS4Clone

Everything needed to boot dArkOS (Debian-based ArkOS clone) from microSD on
the Ultraball/XiFan XF40H handheld (RK3326, 1GB RAM, 720×720 4" MIPI-DSI
panel, internal ~8GB eMMC with stock EmuELEC, RK915 SDIO WiFi).

**Status (2026-12-18): CYBERDECK BOOTING.** Primary card (64G Onn,
rootfs expanded to 58G) boots an IceWM desktop (tty1 autologin) with
ham apps (fldigi/flrig/wsjtx/gqrx), Firefox, SSH + WiFi working, and
joypad-as-mouse active. The 32G card remains the ES fallback; stock
eMMC is fully backed up to SkyNet `/bulk`. Open: Bluetooth blocked by
kernel (no `CONFIG_BT_MGMT` — rebuild TODO), audio-dongle radio tests
(see `docs/TESTING.md`).

## ⚠️ Shutdown hygiene — read first

The rootfs is btrfs on SD. **Repeated hard power-offs corrupted it**
(free-space-cache csum mismatches → I/O errors → systemd wedge; this cost
half a day). Always shut down via the ES power menu or hold-power flow.
If boots start hanging at a cursor again, suspect fs corruption first:
`btrfs check --readonly` the card from the host.

## Quick rebuild (from a fresh dArkOS4Clone image)

1. Write `dArkOS4Clone-20261126.img.xz` (lcdyk0517/arkos4clone release) to
   the 29.1G SD: `xzcat dArkOS4Clone-20261126.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync`
2. `sudo ./scripts/apply-xf40h-boot.sh /dev/sdX` — copies the 5.10 kernel,
   working DTB, 720p logo, and boot.ini (with eMMC overlay) to BOOT;
   disables `firstboot.service`; preseeds WiFi + SSH.
3. Boot the handheld from SD. Shut down cleanly (see above).

Kernels are *not* in this repo (they ship inside the image under
`consoles/kernel/`). Reference md5s:
`5.10/Image` `3d11a816fe1f5f763db0cd9f9b4dca95`,
`arkos4clone_fix/Image` `42e45dc98ad071bb9ff054fe6cb07d62`,
`original/Image` `72fa165577436977fc104e2178560cbf`.

## Which DTB is "the working one"?

| File | What | Verdict |
|---|---|---|
| `device-trees/clone-5.10-rk3326-xf40h-linux.dtb` | arkos4clone xf40h 5.10 DTB | ✅ **Working** with 5.10.252 kernel + dArkOS rootfs (splash, fbcon, ES all verified) |
| `device-trees/rk3326-emmc.dtbo` | overlay enabling `dwmmc@ff390000` | ✅ Required for internal eMMC visibility (`mmcblk2`) |
| `device-trees/factory-rf3640g4ka.dtb` | extracted from eMMC EmuELEC partition p3 | ⚠️ Reference only — kills U-Boot splash and hangs with clone kernels (see HOW doc) |
| `device-trees/clone-4.4-rk3326-xf40h-linux.dtb` | arkos4clone xf40h 4.4 DTB | ❌ Dark screen in early 4.4 tests (pre-corruption diagnosis inconclusive) |

All 186 clone DTBs in arkos4clone disable the eMMC host
(`dwmmc@ff390000 status="disabled"`); the `.dtbo` overlay flips it on.

## Repo map

- `device-trees/` — DTBs above + `decompiled/*.dts` for diffing
  (`dtc -I dtb -O dts`). `rf40h-user.dts` is a rename-only XF40H→RF40H
  experiment (compatible/model strings; inert, boot.ini never loaded it).
- `boot/` — `boot.ini` (working: dtbo overlay, no probe init),
  `boot.ini.probe-init` (headless-probe variant, `init=/sbin/probe-init.sh`),
  `boot.ini.orig-pre-dtbo`, `boot.ini.factory-emuelec` (stock, from eMMC).
- `scripts/` — probes that captured the factory DTB and diagnosed the
  filesystem corruption; `inject-emmc-overlay.py` (the boot.ini edit);
  `apply-xf40h-boot.sh` (rebuild recipe); `captures/` (bootlog-capture
  iterations that never fired — see HOW doc for why).
- `logs/` — `probe2.txt` (pre-overlay: no eMMC), `probe3.txt` (overlay
  works, factory DTB captured), `probe4.txt` (rk915 SIGBUS + SDIO fn :1/:2).
- `wifi/example-WiFi.nmconnection` — preseeded home WiFi (local repo only;
  contains the WPA PSK — do not push this repo to a public remote as-is).
- `docs/HOW-WE-GOT-THE-DTB.md` — full narrative incl. dead ends.
- `docs/TESTING.md` — open test checklist (wizard, sticks, SSH, BT fn2…).

## Hardware facts established

- SoC RK3326; `compatible=rockchip,rk3326-xf40h-linux`, model `XiFan XF40H`
- eMMC: host `ff390000.dwmmc` → `mmcblk2`, name `EH8EE8`, 7.1G
  (p1/p2 4M stubs, p3 2G vfat `EMUELEC`, p4 swap, p5 4.6G ext4 `STORAGE`)
- SD: `ff370000` → `mmcblk0`; SDIO WiFi: `ff380000` → `mmc1`, RK915
  (SDIO 0296:5348, firmware `rk915_fw.bin`/`rk915_patch.bin`)
- Panel: MIPI-DSI 4-lane, 720×720, 50MHz pixel clock, `simple-panel-dsi`
  + DT init sequence (factory panel is Sitronix ST7703 silicon, but no
  clone kernel ships an st7703 driver — the sequence does the work)
- USB-C: `dr_mode="otg"`; keyboard works via a *seated* USB-C→A adapter +
  passive USB2 hub (charge-only adapters and unseated plugs don't enumerate)
