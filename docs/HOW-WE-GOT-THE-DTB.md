# How we got the (factory) DTB and why the card boots now

Narrative of the 2026-12-17 debugging session. Dates/times CST.

## Starting point

XF40H boots stock EmuELEC from internal eMMC. It appears on the LAN
(`192.168.1.XXX`) but SSH/23/80/445/8080 are all closed — no remote shell,
so the EmuELEC DTB on eMMC couldn't be copied off directly. The clone
DTB-screen problem: several (d)ArkOS4Clone builds went dark after splash.

## Dead ends (all with clone DTBs, various kernels)

| Attempt | Result |
|---|---|
| 4.4 `arkos4clone_fix` Image + 4.4 xf40h DTB | splash, then dark |
| 5.10.252 Image + xf40h/5.10 DTB | splash, flashing cursor, froze |
| 4.4 `original` Image + 4.4 xf40h DTB (verbose) | dark |

Buzz motor fired on boots (kernel reached panel/motor init).

## Probe 1+2: headless PID1 probe (no eMMC visible)

`scripts/probe.sh` (firstboot) never produced output — firstboot never
actually ran (no `boot.log`/`probe-firstboot.log` ever appeared; cause
unproven, possibly `/boot` mount race at unit start).

`scripts/probe-init.sh` (PID1, replaces init) worked reliably:
- confirmed `compatible=rockchip,rk3326-xf40h-linux`, model `XiFan XF40H`
- only `mmcblk0` (SD) + `mmc1` SDIO WiFi (`0296:5348`) — **no eMMC**
- dmesg: only `ff370000` (SD) + `ff380000` (SDIO) dwmmc probed
- So the xf40h clone DTBs simply never enable the eMMC host.

Decompiling all 186 DTBs on the card (`dtc -I dtb -O dts`) showed every
one has `dwmmc@ff390000 { status = "disabled"; }` with bus-width 8 and the
emmc pinctrl groups present. The node exists; it's just off. Its pins
(bank1 pins 0–11) conflict only with disabled SPI-flash groups.

## The key external clue: arkos4clone issue #519

Search surfaced issue #519 (R36MAX): the reporter unlocked internal eMMC
by *"utilizing the info inside the Install to eMMC.sh script, and
injecting the rk3326-emmc.dtbo overlay via boot.ini"*, then extracted the
factory DTB (`rf3536k4ka.dtb`) the same way we needed to.

The card image already contained everything:
- `consoles/dtbo/rk3326-emmc.dtbo` — overlay fragment: status=okay,
  bus-width 8, cap-mmc-highspeed, supports-emmc, non-removable,
  disable-wp, pinctrl clk/cmd/bus8 via `__fixups__` symbols.
- Rootfs `Install to eMMC.sh:37-38` gives the exact boot.ini injection:
  add `dtbo_loadaddr 0x01f30000` + `load …dtbo` / `fdt addr` /
  `fdt resize 8192` / `fdt apply …` after the DTB load. (It also confirms
  "the kernel always names the eMMC mmcblk2".)

`scripts/inject-emmc-overlay.py` applies exactly that edit to boot.ini.
Probe3 boot (5.10 pair + overlay + probe-init) then showed:
`mmc2:0001 type=MMC name=EH8EE8` → `mmcblk2` 7.1G with `EMUELEC` (p3) and
`STORAGE` (p5); the probe copied `rf3640g4ka.dtb` + EmuELEC `boot.ini`
from p3 to `BOOT/emmc-dtbs/`. **Factory DTB captured.** See `logs/probe3.txt`.

## Factory DTB vs clone xf40h DTB (decompiled diff)

- Factory: `compatible="rockchip,rk3326-evb-lp3-v12-linux"`, model
  `Rockchip rk3326 evb lpddr3 v12 board for linux` (generic EVB base,
  board-customized). eMMC node already `status="okay"` with the same
  property set as the overlay.
- Panel: factory `compatible="sitronix,st7703","simple-panel-dsi"`;
  clone only `"simple-panel-dsi"`. **Panel init sequence and 720×720
  timings are byte-identical** between factory and clone.
- Power: factory panel has `power-supply` → `vcc18-lcd-n`
  (regulator-fixed on gpio0_13, boot-on). Clone instead uses panel
  `enable-gpios` on gpio0_13 — same pin, different mechanism.
- No clone kernel (5.10 / 4.4fix / original) contains an st7703 driver
  (checked `strings` on all three Images) — panel runs via
  simple-panel-dsi + the DT init sequence everywhere.

## Factory DTB test — failed (do not use as-is)

Booting factory DTB + 4.4 `arkos4clone_fix` Image (`stage-factory44.py`):
**no splash at all, dark screen, probe never ran.** U-Boot's display
init is clone-DTB-shaped (the clone DTBs carry `uboot-*-delay-ms` panel
props; factory carries none and uses a different `ports/port@0` graph).
The pulsing RGB LEDs during that test were the RK817 PMIC charge
indicator, not software. Factory DTB is reference for a future merged
DTB, not a bootable drop-in with clone U-Boot/kernels.

## The long wedge: btrfs corruption, not drivers

Restored 5.10 config + ES re-enabled (`ogage`/`emulationstation` had been
disabled for headless probes) booted to: splash → buzz → flashing cursor
→ solid cursor → hang. Three generations of bootlog capture services
(PID1 background loop, multi-user service, sysinit service writing every
2s) produced **zero writes anywhere** — not even first-line markers.

Forensics that cracked it:
1. `probe4-init.sh` (PID1 shell, incremental logging): `modprobe rk915`
   died with **Bus error (SIGBUS)**, module never loaded, but the system
   survived. SDIO exposes **two functions** (`mmc1:0001:1` and `:2`).
2. Host-side: reading `rk915.ko` back off the card gave **I/O errors**.
3. `btrfs check --readonly`: **free-space-cache csum mismatches** on
   several block groups — classic unclean-shutdown corruption.
4. `libMali.so` symlink still pointed at the base-image rxp0 blob and the
   rxp0 file was unmoved: **`mali-select` (a sysinit oneshot) had never
   run in any boot** — systemd was wedging in its first seconds trying to
   read/execute from the corrupt btrfs (journald/udev oneshots, module
   loads), which is why PID1-shell probes (no udev/systemd I/O) always
   "worked" and every ES/systemd boot hung at the cursor.

## Fix: fresh re-image

Rebuilt the card from `dArkOS4Clone-20261126.img.xz` + xf40h 5.10 boot
files + `boot/boot.ini` (dtbo overlay, no probe init) +
`firstboot.service` disabled. First boot: `mali-select` ran at 21:25
(symlink → `mali/libmali-bifrost-g31-g29p1.so`), ES launched, created
`~/.emulationstation`, and reached its first-run gamepad wizard
("Super Gamepad detected, press F4"). `btrfs check` after a
reset-button + hold-shutdown cycle: **no errors**.

## Lessons

- Hard power cuts on this btrfs rootfs corrupt the free-space cache;
  symptom is a pre-systemd wedge indistinguishable from driver hangs.
  Shut down via ES menu / hold-power. Check fs before theorizing drivers.
- A missing-marker forensic (`mali-select` symlink) can date how far
  systemd actually got better than any log that never got written.
- PID1-shell probes bypass udev/systemd entirely — great for hardware
  facts (MMC/SDIO enumeration happened at kernel init), blind to
  userspace-phase wedges.
