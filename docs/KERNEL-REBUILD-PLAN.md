# Kernel rebuild plan — add CH341 (2026-12-19, updated 2026-12-21)

Goal: one new 5.10 kernel for the cyberdeck (64G) card that adds
`CONFIG_USB_SERIAL_CH341` (Bluetooth mgmt is unconditional in this BSP
tree — the BT blocker is a clone dongle's btrtl init timeout, retest
with different hardware on the current kernel first)
(all the blocked CH340 devices) **without breaking** the proven boot
(panel, RK915 WiFi, audio, joypad). ES 32G card keeps the old kernel
binary as an untouched fallback regardless of outcome.

**RESULT (2026-12-21): DONE.** Built on SkyNet with Linaro GCC 6.3.1
(CC override bypassing the tree's python2 gcc-wrapper), installed
over SSH with on-device backups (`~/kernel-backup/Image.orig510` +
modules tarball). First boot: WiFi/rk915 ✓, CH340 cable → ttyUSB0 ✓,
audio/joypad/X11 ✓ — no regressions. BT remains clone-dongle-gated
(btrtl init timeout; try a genuine dongle on this kernel).
Update 2026-12-22: dongle proven good on modern kernel (RTL8761B,
rtl8761bu_fw loads instantly on SkyNet) — BSP 5.10 btrtl predates
8761BU support. Backport newer `btrtl.c` at next rebuild (firmware
already in /lib/firmware/rtl_bt/ on device). Same session also
backport `btusb.c` CSR-clone handling (force-suspend workaround —
store CSR clone verified working on modern kernel 2026-12-22).

## Follow-up: Panfrost GL for the Mali-G31 (diagnosed 2026-12-22)

Symptom: GTK/GL apps (Cheese, pavucontrol) fail GL init
(`failed to load driver: rockchip`, DRI3 screen fail, Zink swapchain
OOM) and need llvmpipe wrappers. Cause: kernel config has
`# CONFIG_DRM_PANFROST is not set` + `CONFIG_MALI_BIFROST=y` (kbase).
Mesa ships `panfrost_dri.so` but there is no kernel gallium driver to
bind; kbase serves only the libMali EGL/GLES blob (ES works, GLX
doesn't); Zink has no usable Vulkan driver for G31 (panvk is
newer-Bifrost only). Panfrost source IS in the BSP tree
(`drivers/gpu/drm/panfrost/`).

Next rebuild A/B plan (config deltas on top of the proven baseline):
- `CONFIG_DRM_PANFROST=m`
- `CONFIG_MALI_BIFROST=m` (was =y; module-izing enables choice)
Default boot: blacklist panfrost via `/etc/modprobe.d` on device →
kbase autoloads (current proven behavior incl. ES/libMali).
Panfrost test: blacklist kbase instead + reboot → panfrost binds
the GPU (DTB mali node compatible `arm,mali-g31` matches both;
panfrost uses the same OPP/devfreq data). Verify: dmesg panfrost
probe, `glxinfo` direct rendering, Cheese/pavucontrol *without*
llvmpipe env, Firefox WebGL. Rollback = restore blacklist + reboot
(or Image.orig510). Both drivers can't bind simultaneously, hence
the blacklist A/B rather than co-loading.

## Hard constraints learned

1. **Vermagic must stay identical** — the prebuilt out-of-tree
   `rk915.ko` (WiFi) only loads on kernel release
   `5.10.252-arkos4clone` with matching MODVERSIONS CRCs. So:
   keep `VERSION=5.10.252` + `LOCALVERSION=-arkos4clone` exactly.
   (rk915 uses cfg80211/SDIO/MMC symbols only — BT/USB-serial config
   toggles shouldn't disturb their CRCs; BT core structs are not used
   by it. Still verify `modinfo vermagic` matches before install.)
2. **Baseline config = the running kernel's own.** Extract
   `/proc/config.gz` from the device (full .config of the current
   5.10.252-arkos4clone) and start from it verbatim. Deltas only:
   - ~~`CONFIG_BT_MGMT=y`~~ — REMOVED 2026-12-21: no such symbol in
     this BSP tree (mgmt.o unconditional in net/bluetooth/Makefile).
     One intended delta remains:
   - `CONFIG_USB_SERIAL_CH341=m` (matches the other serial drivers'
     modular pattern; `=y` also fine). CH343/CH348 support does not
     exist in 5.10 at all (mainline CH343 ~6.5; CH348 only in 2025
     patches) — optional stretch: backport the single newer
     `drivers/usb/serial/ch341.c` file into the BSP tree (module-
     isolated, low risk to the rest of the kernel), or build WCH's
     vendor `ch341ser_linux` out-of-tree module instead (covers
     340/341/342/343/348; then keep in-tree CH341 disabled to avoid
     double-bind). No CH343/CH348 device encountered yet (2026-12-21).
3. **DTBs unchanged** (boot.ini loads Image + clone DTB as today);
   all current DTB hardware descriptions carry over.

## Source tree: CONFIRMED (forensics 2026-12-21)

Running kernel banner: `Linux version 5.10.252-arkos4clone
(lcdyk@LAPTOP-VOJF2PPR) (aarch64-linux-gnu-gcc (Linaro GCC
6.3-2017.05) 6.3.1, GNU ld 2.27) #54 SMP Mon Dec 7 15:47:24 CST 2026`.
Config is full of BSP-only symbols (`CONFIG_MALI_BIFROST=y`,
`ROCKCHIP_MPP_*`, `ROCKCHIP_VENDOR_STORAGE`, `ROCKCHIP_FIQ_DEBUGGER`)
that don't exist in mainline — definitive Rockchip BSP (Android
common kernel base). lcdyk0517's matching source tree is public:
**https://github.com/lcdyk0517/arkos.bsp.5.10** (full BSP tree with
`build.config.rockchip`). The arkos4clone repo itself ships only
prebuilt `Image` binaries — no source/config there.
Plan: clone arkos.bsp.5.10 at the commit current on/before
2026-12-07 build, seed `.config` from device `/proc/config.gz`
(6933 lines, `CONFIG_LOCALVERSION="-arkos4clone"` already set),
apply the two deltas. Toolchain fidelity: banner proves Linaro
GCC 6.3.1 (2017.05) + binutils 2.27 — fetch that exact Linaro
release archive for the build (modern gcc may fail on BSP-era code;
vermagic CRCs are compiler-independent, banner string will differ
harmlessly). Mainline-stable fallback (option B) is now unnecessary.

## Build + install sketch (SkyNet, cross-compile)

1. Baseline .config extracted from device `/proc/config.gz` → saved
   as `kernel/config-5.10.252-arkos4clone` in this repo ✓ (2026-12-21).
   arkos.bsp.5.10 HEAD Makefile verified VERSION=5.10.252 exact match.
2. Apply delta with `scripts/config -m USB_SERIAL_CH341`
   (next rebuild also: `-m USB_IPHETH` for iPhone USB tethering —
   Android RNDIS is already =y; user phone-internet path).
   (+ `make olddefconfig`).
3. `make -j8 ARCH=arm64 CROSS_COMPILE=<linaro63>/bin/aarch64-linux-gnu-`
   `CC=<linaro63>/bin/aarch64-linux-gnu-gcc` (CC override bypasses the
   tree's python2-era `scripts/gcc-wrapper.py`, whose `env python`
   shebang + assembler probe rejects Linaro binutils on this host):
   `Image dtbs modules` (~30–75 min on i7-7700).
4. Verify `include/config/kernel.release` == `5.10.252-arkos4clone`
   and `modinfo rk915.ko` vermagic still matches.
5. Install on device (SSH): backup first —
   `tar` the current `/lib/modules/5.10.252-arkos4clone` (or copy dir
   to `…-orig` sibling), backup current BOOT `Image` → `Image.orig510`,
   then `modules_install` (same dir name → overwrites built-in module
   set incl. btusb/cp210x/ftdi; rk915.ko untouched by kbuild) and
   place new `Image` as BOOT `Image`.
6. Rollback = restore `Image.orig510` (module dir backup if needed).

## Post-build test checklist (in order)

1. Boots to IceWM desktop (panel, X llvmpipe — and on option B,
   accept kbase loss; check for panfrost probe lines in dmesg)
2. WiFi: `nmcli` associates to YOUR_SSID (rk915.ko loaded!)
3. `btmgmt info` lists hci0; `bluetoothctl show` works; pair-test
   with any BT keyboard/phone
4. CH340 cable + (tr)uSDX CAT + Arduino clone each → `/dev/ttyUSB*`
5. Regressions: audio (paplay tone), joypad-mouse service, volume
   keys, RG35xxSDR launch, suspend/resume sanity

## Effort estimate

Source hunt + config extract: ~15 min. Build: ~1 hr wall (mostly
waiting). Install + test cycle: ~30 min. Main risk is option-B BSP
quirks if arkos4clone's tree isn't obtainable; fallback card makes
every failure recoverable by card swap.
