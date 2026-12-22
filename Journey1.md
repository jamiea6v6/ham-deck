# Journey 1 — XF40H "HamDeck": from stock EmuELEC to working cyberdeck

> Written 2026-12-22. This is the complete chain from first dArkOS attempts
> to the present HamDeck state, so the *why* behind every config choice in
> this repo can be re-derived without re-living the debugging.
> Companion: `docs/TESTING.md` (living checklist/results),
> `docs/HOW-WE-GOT-THE-DTB.md` (DTB capture detail),
> `docs/KERNEL-REBUILD-PLAN.md` (kernel work).

## 0. Starting point (2026-12-17)

Ultraball/XiFan XF40H (RK3326, 1GB, 720×720) running stock EmuELEC from
internal eMMC (~8GB, EH8EE8). On LAN at 192.168.1.x but every port
closed — no shell. Goal: boot a general-purpose Debian-class OS from
microSD (dArkOS) instead of the emulator appliance. First build attempt
used wrong guidance from a prior session (real `build_image.sh` needs a
base .img arg; it injects boot/rootfs — no from-scratch u-boot build).

## 1. Headless probing (PID1 shell as init)

Write a shell probe as `init=/sbin/probe-init.sh` (scripts/probe-init.sh):
boot from SD with the clone 5.10 kernel+DTB, dump /sys, dmesg, mounts to
the FAT boot partition, copy any DTBs it finds, then exec real init.
Results: SD + SDIO WiFi enumerated; **no eMMC** (no mmcblk1/2 at all).
Decompiling all 186 clone DTBs (`dtc -I dtb -O dts`) showed every one has
`dwmmc@ff390000 { status = "disabled"; }` — the eMMC host exists but is
switched off in every clone DTB. Its pins conflict only with disabled
SPI-flash groups.

## 2. The overlay trick — capturing the factory DTB

arkos4clone issue #519 documented the unlock: inject
`consoles/dtbo/rk3326-emmc.dtbo` via boot.ini (the repo's own
`Install to eMMC.sh:37-38` gives the exact `fdt apply` lines). The
overlay flips ff390000 to okay (bus-width 8, non-removable, dissable-wp,
pinctrl clk/cmd/bus8). Reboot probe: eMMC appears as **mmcblk2**
(EMUELEC p3 + STORAGE p5), and the probe copies the **factory
`rf3640g4ka.dtb`** + EmuELEC boot.ini off p3 to the SD.
Lesson: *data lives in one indexed archive; images are disposable* —
the same doctrine now applies to config files: the probe scripts and
configs in this repo ARE the archive; SD images are re-creatable.

## 3. Factory DTB analysis — and a dead end

Decompiled factory vs clone xf40h DTB: panel init sequence and 720×720
timings are byte-identical. Factory adds `sitronix,st7703` compatible
(no clone kernel ships that driver — irrelevant) and powers the panel
via a `vcc18-lcd-n` regulator on gpio0_13; the clone toggles the same
pin via panel `enable-gpios`. Booting factory DTB + 4.4 kernel: **no
splash at all**, never reaches userspace (U-Boot's display init is
clone-DTB-shaped; factory lacks the `uboot-*` panel props). Factory DTB
kept as reference in `device-trees/`; the clone 5.10 DTB + eMMC overlay
is the working combination.

## 4. The long wedge — it was the filesystem, not drivers

5.10 + clone DTB gave splash → flashing cursor → solid cursor → hang.
Three generations of bootlog capture produced zero writes anywhere.
Forensic markers cracked it:
- `modprobe rk915` → **SIGBUS** (I/O error reading the module file)
- `libMali.so` symlink unchanged since image build → the sysinit
  oneshot `mali-select` had **never run** in any boot
- `btrfs check`: free-space-cache csum mismatches — corruption from
  repeated hard power-offs. systemd/udev were wedging in their first
  seconds reading corrupt files; PID1-shell probes never showed it
  because they bypass systemd entirely.

Fix: fresh image + known-good boot files. First boot: mali-select ran,
ES launched. **Shutdown hygiene rule (permanent): ES menu poweroff or
hold-power; never hard-cut this btrfs.**

## 5. Pivot: Plan A cyberdeck (strip the Debian rootfs)

dArkOS's rootfs is Debian arm64 with all hardware already working —
faster to de-emulate it than to port a new distro. On a fresh 32G card:
disable ES/firstboot, install IceWM/X11 (modesetting+llvmpipe) and the
ham stack from apt (fldigi, flrig, wsjtx, gqrx, rtl-sdr, firefox-esr),
tty1 autologin → startx → IceWM. Three firstboot-shaped traps found and
fixed on the way:
- `getty@tty1` is **disabled** in the image (ES owns tty1) → enabled +
  autologin override (with literal `linux`, not `$TERM`)
- `/etc/shadow` had **no ark/root entries** (firstboot normally creates
  them) → added, password `ark`
- `systemd-journal` **user missing** → persistent journal never wrote;
  added user, journal now captures every boot

The 64G primary card is a bit-clone of the 32G cyberdeck card with the
rootfs expanded 11G→58G (p3 placeholder deleted). Stock eMMC is fully
backed up to SkyNet `/bulk/xf40h-emmc-backup-device/` (hash-verified).

## 6. Input stack (joypad → mouse/keys/volume)

Buttons/sticks are the kernel `odroidgo3-joypad` DTB driver — ES-free.
Userspace layers built this session:
- `joypad-mouse` service: left stick → pointer, silk Y/X → clicks,
  volume rocker (rg351-keys) → PulseAudio via cookie-auth pactl.
  ogage disabled (exclusive grab + broken amixer path).
- RG35xxSDR launcher stops/restarts it around app sessions, and warps
  the pointer on exit (SDL leaves the X cursor hidden).
- Quirk: one post-app instance had live clicks but a dead mover
  thread; restart fixes it.

## 7. Kernel rebuild (CH341 — and the Bluetooth correction)

Forensics on the running kernel: banner `lcdyk@LAPTOP-VOJF2PPR`,
Linaro GCC 6.3.1 (2017.05), BSP-only config symbols ⇒ source is
**lcdyk0517/arkos.bsp.5.10** (verified: HEAD Makefile = 5.10.252).
Baseline config extracted from `/proc/config.gz` (saved in
`kernel/`), delta = `CONFIG_USB_SERIAL_CH341=m` only, built on SkyNet
with the exact Linaro toolchain (Rockchip GitHub mirror; Linaro's own
URLs are dead), `CC=` override bypassing the tree's python2
gcc-wrapper. Vermagic identical to the prebuilt `rk915.ko`, so WiFi
survived untouched. First boot: CH340 cable → ttyUSB0 ✓, no regressions.
Rollback artifacts kept on-device (`~/kernel-backup/`).
Bluetooth correction: this BSP builds `mgmt.o` unconditionally (no
`BT_MGMT` symbol exists) — the blocker is this clone dongle's `btrtl`
chip-init timeout, not kernel config. A genuine dongle may just work.

## 8. Peripheral audit (the junkbox sweep)

Method: `hamdeck-probe` snapshot per device (lsusb -t, descriptors,
tty nodes, drivers). **Works today:** NanoVNA + TinySA (CDC-ACM,
Saver ✓), Cardputer + ADV (ESP32-S3 CDC/HID ✓, ADV even runs a ham
command shell; user also fielded it as USB keyboard/mouse incl.
accelerometer pointing), Pi Debug Probe (CDC + CMSIS-DAP ✓), Pico
(BOOTSEL drive ✓), Teensy LC (RawHID ✓ udev rule), Saleae Logic clone
(sigrok/PulseView ✓), Trinket ATtiny85 (USBtiny/avrdude ✓), CP210x +
PL2303 adapters (ttyUSB ✓), CM108 audio ✓, FT-817 DIY interface
(CP2104 CAT + CM108 audio — full radio control today ✓), trifold
keyboard ✓, Casio ×2 (MSC ✓), TI-84 Plus C + Silver (tilp2 ✓),
joypad/volume/panning ✓, RG35xxSDR (native build ✓).
**Blocked only by drivers:** every CH340 device (pre-rebuild; now fixed
for CH340/341 — CH343/348 would need the backport in the plan doc).
**Alive (misdiagnosed then corrected):** generic R820T SDR sticks ×2
(FM scan proof — see end-of-file correction). **Proprietary-only:** TI-Nspire
family. **Charge-only:** FNIRSI 2C53P USB-C.
Audio: PA 335% + ALSA 37% mismatch caused distortion/low audio →
reset to PA 100% + ALSA 80%, state stored. Headset mic works via
direct ALSA (`hw:0,0`, Hands-Free path); PA source records silence;
no internal mic fitted.

## 9. Tools written along the way (all in `scripts/`)

`probe-init.sh`, `probe4-init.sh`, `inject-emmc-overlay.py`,
`apply-xf40h-boot.sh`, `hamdeck-probe.sh`, `cyberdeck-probe.sh`,
`nanovna-dumb.py` (SWR/colors), `tinysa-dumb.py` (band presets +
live scope), `joypad-mouse.py`, `ham-audio`, `hamdeck-tools.py` (GUI),
`run-rg35xxsdr.sh`, `panning-toggle`, `cheese-llvmpipe` /
`pavucontrol-llvmpipe` wrappers (Mali-G31 GL workaround).

## 10. Use-case list (what the HamDeck is *for*)

1. **Field antenna tuning** — NanoVNA + dumb-ham SWR (color-coded)
2. **HF digital modes** — WSJT-X/FLDigi via FT-817 interface (CAT+audio ✓),
   (tr)uSDX via analog audio + VOX, G106 via DE-19 (audio ✓, CAT now ✓)
3. **Band scope before transmitting** — TinySA live band presets,
   check activity/harmonics (attenuated!) before hooking the radio
4. **Online SDR listening** — RG35xxSDR (joypad-native) + Firefox WebSDR
5. **Bench instruments** — logic analyzer (PulseView/sigrok), analyzers,
   calculator file transfer (Casio MSC, TI tilp)
6. **MCU hacking** — serial consoles (ESP32-S3 ×2, RP2040 ×2, SAMD21 ×2,
   AVR via avrdude/USBtiny), flashing via BOOTSEL/UF2 drag-drop
7. **Packet radio (planned)** — USB-audio TNC: Dire Wolf + CM108 dongle
   cabled Kenwood-style to handhelds, or FT-817 DIY interface as-is;
   KISS software TNC, no hardware TNC needed
8. **Field astro** — KStars skychart + user-added satellite tracker,
   camera (Cheese) for visual logs; SSTV RX/TX via soundcard apps
9. **Remote admin from the couch** — SSH from SkyNet, Proxmox/Pi Connect
   via Firefox (blank-start, DDG default, tracking-strict, uBlock)

## 11. Open threads

- Panfrost GL rebuild (A/B vs kbase) — plan in KERNEL-REBUILD-PLAN.md
- Genuine BT dongle test (store run) → breaks the BT question open
- FTDI physical device test (module present, none plugged yet)
- CH343/CH348 backport only if such a board surfaces
- Radio live tests: FT-817 CAT via flrig, (tr)uSDX/G106 CAT post-rebuild
- Packet (Dire Wolf) bench test; Cardputer ADV mic-over-USB would need
  custom UAC firmware (not present in its keyboard firmware)

## Safety rules distilled

- Never hard-cut power (btrfs corruption) — menu/hold-power shutdown
- Backup before partition/kernel surgery; rollback artifacts on-device
- RF input caution: tinySA/SDR inputs vs transmitters (attenuate!)
- Provenance before wiping any media (household vs acquired)

> **Correction (2026-12-22 evening):** the R820T sticks pronounced dead
> in §8 are alive — `rtl_power` FM scan on SkyNet shows broadcast
> carriers ~14 dB above floor with no antenna attached, and RTL-SDR
> Blog confirms a single "PLL not locked" warning is normal. Verdict
> recorded in TESTING.md; the sticks never needed replacing for basic
> FM-band reception (antenna still required for serious weak-signal work).
