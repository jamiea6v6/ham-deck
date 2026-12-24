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
already in /lib/firmware/rtl_bt/ on device). Assessment 2026-12-22:
wholesale btrtl.c replace = ~950-line diff + post-5.10 HCI APIs
(hci_cmd_sync era) → cherry-pick the specific 8761BU-support and
CSR-force-suspend commits instead; deferred to a focused session,
config-only build proceeds first. Same session also
backport `btusb.c` CSR-clone handling (force-suspend workaround —
store CSR clone verified working on modern kernel 2026-12-22).
Context: Debian 13 userspace rides a 6.12 LTS kernel upstream; the
HamDeck kernel is a 5.10 BSP (2020 driver vintage) kept for SoC
support — the BT gap is driver vintage, not config trimming
(CONFIG_BT=y, HIDP=m, mgmt unconditional in BSP).

## BT backport evaluation (2026-12-22): two small cherry-picks

Diffed BSP drivers against upstream v6.12 (`btrtl.c` 918 diff-lines,
`btusb.c` 2688 — wholesale replacement rejected: post-5.10 HCI APIs
(`hci_cmd_sync`/`devm_hci_alloc` era) don't exist here). Targeted picks:

1. **btusb CSR-clone force-suspend** — upstream `csr_setup()` clone
   block adds `HCI_QUIRK_BROKEN_FILTER_CLEAR_ALL` +
   `HCI_QUIRK_NO_SUSPEND_NOTIFIER` (latter already in BSP hci.h:248;
   add the former bit) and a `pm_runtime_allow` → suspend(200 ms) →
   `pm_runtime_forbid` + `device_set_wakeup_capable(false)` sequence.
   All APIs/variables exist in BSP 5.10 (`enable_autosuspend` static
   at btusb.c:32). ~25 lines in btusb.c + 1 in hci.h. LOW risk.
2. **btrtl RTL8761BU** — BSP struct already carries `has_rom_version`/
   `rom_version`; upstream distinguishes 8761B-UART from 8761BU-USB by
   bus type (5.10 hci_dev has no `bus_type` field). Minimal port: add
   USB-parent check (`to_usb_interface(hdev->dev.parent)`) in the BSP
   detect loop + BU table entry (`rtl8761bu_fw`/`rtl8761bu_config`,
   fw already in /lib/firmware/rtl_bt/ on device). Fallback hack if
   detection proves fiddly: repoint the single 8761B entry's fw/cfg
   names at the `bu` files (no UART 8761B hardware in our fleet).

Acceptance: both dongles init first-try on HamDeck, `btmgmt` index
present, scan finds phone + Cardputer-Keyboard-Mouse, ADV pairs as
BT keyboard. Effort: ~1 focused session incl. incremental module
rebuild + install cycle.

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

### Static diagnosis (2026-12-22, read-only): root cause found

The 2026-12-22 A/B oops is a BSP bug in `drivers/thermal/devfreq_cooling.c`,
not a DTB problem:

1. `panfrost_devfreq_init` calls
   `of_devfreq_cooling_register(dev->of_node, devfreq)`
   (`drivers/gpu/drm/panfrost/panfrost_devfreq.c:146`) — a wrapper for
   `of_devfreq_cooling_register_power(np, df, NULL)`
   (`devfreq_cooling.c:586-589`). `dfc` is kzalloc'd (:517) and
   `power_ops` is set only when power data is passed (:523-524), so
   panfrost (and lima, same call) legitimately has
   `dfc->power_ops == NULL`.
2. The oops site, `devfreq_cooling_get_status` (:248-265), dereferences
   it unchecked at :256 (`dfc->power_ops->get_real_power`) — the
   BSP-added real-power sampling block (comment :245-246).
3. Why it gets called at all: `devfreq_cooling_ops` is one global
   struct (:399-403); `register_power` mutates it to install
   `get_requested_power`/`state2power`/`power2state` whenever any
   caller passes power data (:526-529). `rockchip_dmc` does
   (`CONFIG_ARM_ROCKCHIP_DMC_DEVFREQ=y`;
   `drivers/devfreq/rockchip_dmc.c:3907` with `&ddr_cooling_power_data`;
   the clone DTB has a `rockchip,px30-dmc` node), and every devfreq
   cooling device shares that same ops pointer (:549-550) — so
   panfrost's NULL-power cdev inherits the power callbacks.
4. Trigger: the clone DTB `gpu-thermal` zone
   (`device-trees/decompiled/clone-5.10-*.dts:1172`, passive polling
   100 ms :1173, `sustainable-power` :1176, cooling-map to the GPU
   phandle) plus `CONFIG_THERMAL_DEFAULT_GOV_POWER_ALLOCATOR=y`
   (baseline and tree configs) — the power-allocator governor calls
   the power callbacks on the panfrost cdev.
5. Same-class latent derefs: `get_static_power` :179,
   `get_requested_power` :292 and `power_table[state]` :311
   (power_table only exists when `power_ops` :435/:477),
   `state2power` :348, `power2state` :369/:390. Guarding :256 alone
   is not enough.

Fix plan for the next rebuild (proven DTB untouched — the earlier
DTB cooling-cells patch that hung boot is now unnecessary):

- `drivers/thermal/devfreq_cooling.c`: NULL-guard `power_ops` in
  `get_status` (:256) and `get_static_power` (:179); early `-EINVAL`
  in `get_requested_power`/`state2power`/`power2state` when
  `!power_ops` (power_table is NULL then too).
- `drivers/gpu/drm/panfrost/panfrost_devfreq.c`: skip the
  `of_devfreq_cooling_register` call (:146) — the devfreq governor
  itself is unaffected; only GPU thermal-zone actuation is lost
  (soc-thermal still protects the package).
- Config deltas already in the tree `.config`: `DRM_PANFROST=m`,
  `MALI_BIFROST=m`, plus `USB_IPHETH=m` from the plan above.

Constraint: `devfreq_cooling` is built-in (`CONFIG_DEVFREQ_THERMAL=y`),
so the root guards need a full Image rebuild (no hot-load); the
panfrost skip alone is module-only, but a bind test still needs a
kbase-as-module boot (the running v1 kernel has kbase built-in and
already owns the GPU). Fold both fixes into one full rebuild, card
backup first. Verify: panfrost binds with no oops in dmesg,
`glxinfo` direct rendering, Cheese/pavucontrol without llvmpipe.

**Result (2026-12-23, v3 rebuild DONE):** full Image+modules rebuilt
as planned (plus `USB_IPHETH=m`, BT cherry-picks folded in; tree
commits `5613d6763`, `2be4a5fe7`, `746bb2371`). Boot 1 (kbase
default): PASS — rk915 WiFi loads (vermagic CRC ✓), joypad/IceWM ✓.
Boot 2 (panfrost): devfreq oops GONE, but probe then failed at
`IRQ gpu not found` — second BSP/DTB mismatch: clone DTB names
interrupts `GPU/MMU/JOB` (uppercase) while panfrost looks up
lowercase; kbase reads by index so never noticed. Fixed panfrost-side
with uppercase byname fallbacks in gpu/mmu/job init (module-only
rebuild, hot-swapped `panfrost.ko`). Boot 3: `Initialized panfrost
1.1.0 ... minor 1`, card1/renderD129 present, no oops — EGL
surfaceless renderer reports Mali-G31 (Panfrost) after restoring
Mesa EGL/GLES sonames (image had them symlink-hijacked to libMali;
`apt reinstall libegl-mesa0 libegl1 libgles1 libgles2`). Remaining
limitation is userspace, not kernel: Xorg modesetting (VOP card0)
can't pair with panfrost renderD129 through Mesa's loader (platform
devices, no PCI matching), so glamor/GLX still falls back to
llvmpipe — llvmpipe wrappers remain the X11 GL path; hardware GL is
available to EGL clients. Default boot is now panfrost (kbase
blacklisted); switching GPU driver = swap the blacklist file + EGL
provider. GPU clock is stuck at 200 MHz (lowest OPP, 950 mV;
`cur_freq`/`trans_stat` show zero successful transitions): governor
ramps fail at `_set_opp_voltage -22` on the `vdd_logic` regulator
and the OPP core aborts before changing the clock — minimum-power
point, negligible battery impact, ⅓ peak clocks. Plain X11 GL apps
(glxgears/cheese/pavucontrol) now launch without llvmpipe wrappers
(Mesa drisw auto-fallback); wrappers are harmless but unnecessary.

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
