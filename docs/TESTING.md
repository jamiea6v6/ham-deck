# XF40H dArkOS — open test checklist

Working state: fresh image boots to EmulationStation (2026-12-17).
Add results inline with dates as they're obtained.

## Wizard / input

- [ ] Complete ES first-run gamepad wizard with controller only
      (keyboard unplugged): press A to start, follow prompts.
      Note: F4 exits only from the initial screen; during mapping F4 is
      recorded as an input. Hold each prompt ~1s.
- [ ] Analog sticks: verify both axes register in the wizard (left stick
      prompt) and in-game. Earlier ("no indication") may just have been
      prompt order / hold time. Kernel-side the joypad registers
      `axis cnt=4` (probe2 dmesg).
- [ ] Keyboard path: seated USB-C adapter + passive USB2 hub, plugged in
      *before* power-on. Charge-only adapters don't enumerate. Dock
      untested (PD draw risk); hub confirmed working.
- [ ] Volume buttons, hotkeys (ogage), sleep/wake, suspend/resume with
      RK915 WiFi (known issue in clone releases: WiFi may not resume
      after suspend — reboot required per arkos4clone release notes).

## Network / SSH

- [ ] Confirm DHCP lease: read `wifi/example-WiFi.nmconnection` preseed took
      effect (NetworkManager autoconnect). Lease files:
      `/var/lib/NetworkManager/*.lease` on the card after a boot.
- [ ] SSH: preseeded via manual symlink + WiFi preseed, but no host
      answered SSH on the LAN during the 2026-12-17 scan (`.214` dead,
      same 8 known Debian hosts; candidates rejected default creds).
      Check on card: `/etc/ssh/ssh_host_*` exist? `systemctl status ssh`
      (via ES terminal or serial). Set/verify root password for login.
- [ ] Record the handheld's hostname/IP/MAC for future scans
      (RK915 MAC may be random per boot in the BSP driver — check
      `ip link` across two boots).

## Bluetooth question (open)

- RK915 chip is WiFi-only per datasheet/driver (802.11b/g/n), **but**
  probe4 showed SDIO functions `mmc1:0001:1` **and** `:2`. Identify
  function 2: dump `/sys/bus/sdio/devices/mmc1:0001:2/{vendor,device,class}`
  and its uevent. If it's a BT HCI function, a driver/firmware hunt
  follows; if it's a second WiFi/GPIO function, close as WiFi-only.
  Kernel carries generic BT (`btusb` etc.) → USB BT dongle is the
  fallback route either way.

## Display / DTB experiments (only if a real defect appears)

- [ ] Merged DTB candidate: clone-5.10 base + factory panel diffs
      (add `vcc18-lcd-n` regulator + `power-supply`, keep clone
      `enable-gpios` initially). Only needed if panel power sequencing
      proves flaky — current clone DTB displays correctly (splash,
      fbcon, ES all seen).
- [ ] 4.4 kernel path retest on a *clean* fs (early 4.4-dark results
      predate the corruption diagnosis and may have been fs-related):
      clone-4.4 DTB + `arkos4clone_fix` Image, ES enabled.
- [ ] Brightness control (pwm-backlight default-brightness-level=200),
      screen-off/suspend LED behavior, battery meter + charging LED
      (RK817; `arkos4clone_fix` vs `original` battery driver choice).

## firstboot / EASYROMS (deferred)

- `firstboot.service` is disabled (skips expandtoexfat + clone.sh dialog
  flow). Consequences: p3 still 301M unexpanded/unformatted, `/roms.tar`
  (483MB) not extracted, `/roms` is the rootfs dir. To finish setup
  properly: re-enable firstboot (card must be disposable/goal is the
  full flow) or do the steps manually (expand p3 to disk end, mkfs.exfat
  EASYROMS, extract roms.tar, install `fstab.exfat`). Note firstboot
  never ran even on the original card (no boot.log ever) — find out why
  if re-enabling (suspect `/boot` mount race: unit has no
  `After=local-fs.target`).

## Hygiene

- Always shut down via ES power menu or hold-power. Hard cuts corrupt
  the btrfs free-space cache (see HOW doc). After any hard cut,
  `btrfs check --readonly` before debugging anything else.
- Keep `device-trees/` md5s in sync with the card when DTBs change.

## Desktop instead of ES? (2026-12-18)

- F4 does not exit ES from the first-run input wizard (it only exits the
  wizard prompt itself) — complete the wizard with the controller first,
  then F4 at the main screen quits ES to the tty1 console (ArkOS default
  login `ark`/`ark`; `emulationstation` relaunches). Menu equivalent:
  Start → Options → Quit EmulationStation. No "Terminal" menu item
  exists in the dArkOS scripts (checked rootfs).
- No desktop environment ships in dArkOS4Clone (no
  `/usr/share/xsessions`, no DE). Options by effort:
  1. Console/SSH shell (available now; SSH verification pending above).
  2. Kodi — present in `/opt/kodi`, but its ES Ports launcher lives in
     `roms.tar`, which is not extracted while firstboot is disabled.
  3. Add Weston (DRM backend, Mali GBM/EGL) on this rootfs — plausible
     on 5.10 + clone DTB; a project, not a toggle.
  4. Custom Debian + LXDE/XFCE build around the clone kernel/DTB —
     largest job; only if 1–3 prove insufficient.

## Cyberdeck direction (2026-12-18) — preferred path

Goal: fresh 32GB card, minimal Debian + IceWM-class desktop, no emulation.
Use: fldigi / wsjt-x (one at a time), browser (WebSDR feeds, NanoVNA-Saver
UI, tinySA), keyboard via hub + simultaneous charge/power.

**Plan A (recommended): strip the dArkOS rootfs we already boot.**
It is Debian arm64 + BSP 5.10 kernel with every peripheral proven
(panel/DSI, RK915 WiFi, USB-OTG, RK817 audio, Mali EGL via ES).
Steps: fresh dArkOS4Clone image → disable/remove ES+ogage+emulators →
apt install icewm + xorg + modesetting driver (+ lightdm or tty1
autologin→startx) → ham apps from apt: fldigi, flrig, wsjt-x, gqrx,
rtl-sdr; browser firefox-esr (expect slow on 1GB RAM; zram-swap service
already in image helps); NanoVNA-Saver via pipx (supports NanoVNA *and*
TinySA over USB serial — no Windows tinySA app needed).
X11+modesetting (llvmpipe) fits FLTK/Qt ham apps at 720×720; Weston+GBM
with libMali is the Wayland alternative if X modeset fails.
Risks: X modesetting on BSP kernel (DRM modeset proven by ES/fbcon);
browser RAM; audio routing (3.5mm RK817 vs USB CM108-style dongle on hub).

Controls survive de-emulation: buttons/sticks are the kernel
`odroidgo3-joypad` platform driver from the DTB (registers as evdev
"GO-Super Gamepad" at kernel init, before userspace) — ES/emulators are
not involved. Optional userspace mappers to keep for desktop use:
`gptokeyb` (stick→mouse, buttons→keys/clicks; needs its own desktop
config) and `ogage` (hotkey combos: brightness/volume). Power button is
RK817 PMIC → logind. ES itself can be disabled/removed safely.

**Plan B: Armbian custom board.** No official RK3326/OGA image surfaced
(forum threads ask for build instructions); mainline
`rk3326-odroid-go2-v11.dts` exists upstream as a template. Custom DTS
(panel 720×720 vs OGA 480×320), RK915 out-of-tree module rebuild,
Panfrost. Cleaner long-term, much larger effort.

**Not suitable:** postmarketOS (no RK3326 handheld device support found;
Alpine/apk, phone UIs), Mobian (no RK3326 handheld support found),
ROCKNIX/JELOS/Batocera/REG-Linux (all ES-centric like dArkOS).

**RG35xxSDR port candidate (2026-12-18):** DevPaulTan's app is a native
SDL2 client, not built-in radio: (1) WiFi client for public
KiwiSDR/OpenWebRX/SpyServer receivers, (2) local RTL-SDR dongle via a
bundled RTL-SDR Blog driver program + PulseAudio (modes AM/SAM/SSB/CW/
NFM/WFM, waterfall, ATS auto-scan, CW/SSTV decoders, sherpa-onnx
captions). Prebuilt targets RG35XX Plus/H stock firmware — not drop-in
for XF40H. Source has `make pc` (SDL2 window) build: on our Debian arm64
IceWM rootfs that's the port path (apt SDL2 dev libs, system rtl-sdr +
pulseaudio already installed; expect 720×720 layout + joypad mapping
tweaks; skip STT initially — onnxruntime sherpa models are heavy for
1GB/A35). License: PolyForm Noncommercial 1.1+ (personal use OK, credit
required). Zero-effort equivalents already on the cyberdeck: Firefox for
WebSDR clients, Gqrx for the local dongle.

## eMMC stock-OS backup — DONE (2026-12-18)

Internal eMMC (mmcblk2, EH8EE8 7.1G) imaged partition-by-partition.
Method that worked: boot cyberdeck SD, `dd` each partition to files on
the SD itself (`~/emmc-backup/`, ~30MB/s local), sha256sum on-device,
move card to SkyNet reader, copy to `/bulk/xf40h-emmc-backup-device/`,
re-verify hashes (all OK). Contents: head16m (MBR/GPT+bootloader area),
p1/p2 (4M stubs), boot0/boot1 (eMMC boot partitions), p3 EMUELEC 2G,
p4 swap 512M, p5 STORAGE 4.6G, partitions.txt, SHA256SUMS.
⚠️ Do NOT use `/bulk/xf40h-emmc-backup/` (earlier partials from failed
WiFi streams — superseded). WiFi pull lesson: RK915 bursts ~515MB then
power-sleeps; sustained SSH throughput collapses to <1MB/s. Physical
card transfer always wins for multi-GB captures. The 64G cyberdeck card
(rootfs expanded to 58G) is now the primary boot card; 32G card is the
pre-expansion fallback (untouched clone source).

## Cyberdeck status (2026-12-18 evening)

- [x] 64G primary card: bit-clone of the 32G cyberdeck card (f3probe-
      verified genuine Onn), rootfs expanded 11G→58G (p3 placeholder
      deleted, `/roms` fstab line removed). 32G card untouched fallback.
- [x] Desktop: IceWM/X11 via tty1 autologin (getty@tty1 was *disabled*
      for ES — enabled + autologin override). Fonts: Xft.dpi 110,
      xterm instance resources (`xterm*…` — lowercase instance patterns
      required, xterm launches `-class UXTerm` so `XTerm*` never matches),
      black/green + ANSI palette, 52×26 @15pt geometry. lxappearance +
      xsettingsd installed for GUI tweaking. Oversized-window escape:
      `panning-toggle` (Super+P / Alt+Ctrl+P / Programs menu) switches
      720×720 ↔ 1440×1440 RandR panning on demand (default 720; panning
      moves the taskbar to the virtual bottom — toggle back when done).
- [x] Accounts: shadow entries added for ark/root (pw `ark`) —
      firstboot/clone normally provisions them; `systemd-journal` user
      added (persistent journal now works).
- [x] Firefox works: `mali-select` symlinked `libwayland-egl.so.1 →
      libMali.so` breaking GTK3 (`wl_egl_window_destroy` missing);
      restored real lib + disabled mali-select on cyberdeck card only.
- [x] WiFi: SSID is `YOUR_SSID` (case-sensitive! preseed fixed).
      RK915 scan/driver/RF all healthy. SSH works (host keys generated
      by hand); hostname `g350`, MAC `XX:XX:XX:XX:XX:XX`.
- [x] PulseAudio installed/configured (gqrx). Ham stack present:
      fldigi, flrig, wsjtx, gqrx-sdr, rtl-sdr utils (all verified in dpkg).
- [x] Joypad-as-mouse: `scripts/joypad-mouse.py` (+ .service) —
      left stick→mouse (deadzone 320, max speed 7), silk Y→left click,
      silk X→right click. Grabs joypad exclusively; stop service for games.
      Volume rocker (rg351-keys VOLUMEUP/DOWN) → PulseAudio ±5% steps with
      repeat-while-held (cookie-auth pactl as root). ogage disabled:
      it held the exclusive grab and its amixer path targets a
      nonexistent "Master" control on rk817 (brightness hotkeys lost).
      Quirk (2026-12-21): after an RG35xxSDR session via the desktop
      launcher, one restarted instance had live clicks but a dead mover
      thread (no traceback); a fresh restart fixed it. If stick dies
      post-app: `sudo systemctl restart joypad-mouse.service`.
      (Also: SDL app exit leaves the X cursor hidden — launcher warps
      pointer center + xsetroot left_ptr after the app exits.)
- [ ] **BT dongle TODO:** NOT a kernel-config issue — BSP 5.10 builds
      mgmt.o unconditionally (no BT_MGMT symbol exists in this tree).
      Blocker is the clone Realtek dongle (6655:8771): btrtl probe hits
      `hci0 command 0x1004 tx timeout`, chip init never completes, so
      no mgmt index is created (raw HCI ioctls still answer).       Re-test 2026-12-22: SAME dongle initialized cleanly (mgmt
      1 item, Powered: yes) after replug on the powered hub — init is
      intermittent (power/reset timing). RX scans empty on HamDeck
      (ADV+phone tests) because firmware never loads: BSP 5.10 btrtl
      predates RTL8761BU support (chip is RTL8761B; rtl8761bu_fw.bin
      already in /lib/firmware/rtl_bt/). Same dongle on SkyNet
      (modern kernel) initializes instantly — fw loads, mgmt 1 item,
      Powered: yes. Fix = backport newer btrtl.c at next kernel
      rebuild. Store CSR-clone dongle (0a12:0001) also stalls in
      btusb CSR setup (workarounds loop, never registers mgmt index)
      on BSP kernel — but on SkyNet's modern kernel the same CSR
      clone initializes cleanly (force-suspend workaround, mgmt
      1 item, Powered: yes). Both "duds" are fine hardware; BSP
      btusb/btrtl vintage is the sole blocker (backport next rebuild).
      `bt-test` verdict
      hardened to index-count + scan demo. USB HID
      keyboards meanwhile (2.4G now; Cardputer ADV as USB HID planned).
- [ ] **Same kernel rebuild also needs `CONFIG_USB_SERIAL_CH341`:**
      CHIRP (installed, runs) can't see the CH340 programming cable
      (1a86:7523 enumerates, no driver: not in config, no ch341.ko).
      FTDI/CP210x/PL2303 drivers ARE present as modules — use those
      cables meanwhile (ark is in dialout). CDC-ACM is built-in (=y):
      NanoVNA / TinySA / ESP32-S2/S3-native / Arduino-Uno-class devices
      enumerate as ttyACM with no work. CH343/CH348 (newer WCH UARTs)
      need post-5.10 driver source, not a config flip. User ran apt update+upgrade
      2026-12-18 evening; device still boots/SSH fine after.
- [x] NanoVNA: STMicro 0483:5740 "ChibiOS/RT Virtual COM Port" →
      ttyACM0 via built-in cdc_acm; NanoVNA-Saver connects + sweeps ✓
- [x] TinySA: same VID:PID, product="tinySA" mfr="tinysa.org" →
      ttyACM1 via cdc_acm; NanoVNA-Saver (tinySA device type) connects ✓
      (distinguish the two by product/manufacturer strings, not VID:PID)
- [ ] Plug-and-probe queue (`scripts/hamdeck-probe.sh`, installed on
      device at /usr/local/bin/hamdeck-probe): FT-817 DIY CAT cable,
      Xiegu G106 cable, DMR handhelds (USB-serial inside radio), junkbox
      MCU boards (chip lottery per USB-serial audit above).

### HamDeck peripheral audit summary (2026-12-21, first pass)

**Works today:** NanoVNA + TinySA (CDC-ACM, Saver ✓), Cardputer
(ESP32-S3 CDC ✓), Pi Debug Probe (CDC + CMSIS-DAP libusb ✓), Pico
(BOOTSEL drive ✓), Teensy LC (RawHID hidraw ✓ udev rule), Saleae
Logic clone (sigrok/PulseView ✓), Trinket ATtiny85 (USBtiny/avrdude ✓),
CP210x + PL2303 serial adapters (ttyUSB ✓), CM108 audio ✓, FT-817 DIY
interface (CP2104 CAT + CM108 audio ✓ full), trifold USB keyboard ✓,
Casio fx-CG10 + second Casio (MSC ✓), TI-84 Plus C + Silver (tilp2 ✓),
joypad-mouse + volume keys ✓, RG35xxSDR port ✓, dumb-ham NanoVNA +
tinysa-dumb (band presets, live scope) ✓.
**Blocked by kernel (one rebuild: CH341):** all CH340 devices
(programming cable, (tr)uSDX CAT, uBitX CAT, DE-19 CAT, Arduino
clones ×3). Bluetooth: clone dongles init intermittently on BSP btusb
(Realtek proven mgmt-up once; CSR stalls) — backport in rebuild.
**Alive but misdiagnosed:** generic R820T RTL-SDR sticks ×2 (FM scan
proof 2026-12-22; PLL warning benign — see stick bullet below).
**Proprietary-only:** TI-Nspire family (vendor bulk, no MSC/tty).
**Charge-only:** FNIRSI 2C53P scope USB-C.
- [x] M5Stack Cardputer (standard): Espressif 303a:1001 USB-Serial-JTAG
      (ESP32-S3 native USB) → ttyACM0 via built-in cdc_acm; serial
      console live (boot log on DTR/RTS reset). JTAG iface present,
      driver none (only needed for OpenOCD flashing). Future role:
      USB HID keyboard for HamDeck (native USB HID app) — BT blocked
      by kernel, USB path open. ADV variant (ESP32-S3, same 303a:1001)
      also ttyACM0 ✓ — serial shell answers with ham-radio command
      menu (WIFI SCAN LINK RADIO CALL GRID FREQ …). No CH348 involved.
      Since fielded as USB HID keyboard/mouse incl. accelerometer
      pointer ✓ (kernel log input13 "Cardputer-Keyboard-Mouse").
- [x] Tri-fold USB keyboard: SiGma Micro 1c4f:0063 (folds tiny, good
      feel) → usbhid keyboard (HS-HW186A by-id nodes), typing confirmed
      in USB mode. Known-working peripheral for field text entry.
      (No mouse interface on the trifold — keyboard + consumer-control
      only; the Onn 2.4G mouse remains the pointer.)
- [x] CP2104 USB-UART adapter (junkbox): Silicon Labs 10c4:ea60 →
      ttyUSB0 via cp210x module ✓ (contrast CH340 cable: enumerates,
      no driver — see kernel TODO).
- [x] PL2303 console cable (blue USB box + 4 Dupont leads): Prolific
      067b:2303 → ttyUSB0 via pl2303 module ✓ opens/writes.
- [x] ESP board w/ CP2102N bridge (10c4:ea60): → ttyUSB0 via cp210x ✓
      opens/writes (Silicon Labs family consistently working).
- [x] DV codec dongle (FT230X 0403:6015): → ttyUSB0 via ftdi_sio ✓
      opens at 460800 (AMBE baud). First physical FTDI device tested —
      works as predicted from module presence. AMBE protocol handshake
      untested (needs proper DVSI framing / D-Star software).
- [x] FNIRSI 2C53P scope: USB-C is **charge-only** — powered on with a
      known data cable, zero USB attach events in kernel log (not a
      driver gap; no data transceiver active). Standalone instrument,
      no HamDeck integration path over USB.
- [x] Minolta MND23 camera (Jeilin 0979:0278, UVC 1.00): needs
      `uvcvideo quirks=2` (PROBE_MINMAX) — probe-control query times
      out (-110) without it, no /dev/video. Persisted via
      /etc/modprobe.d/uvcvideo.conf. Captures 1280×720 MJPG ✓.
      Cheese needs llvmpipe software GL (Mali-G31 Zink swapchain
      fails): /usr/local/bin/cheese-llvmpipe wrapper + user .desktop
      Exec override. Camera mic does NOT enumerate (video-only
      descriptors, no UAC) — rk817 3.5mm mic remains the audio-in path.
- [x] Samson Meteor Mic (17a0:0310): USB audio mic+headphone,
      PA sink/source ✓ records via PA source (RMS ~410 on voice/
      ambient). Heavy for field carry; tiny USB dongle mic on order
      as the pocket option (test on arrival).
- [x] Gpredict 2.3 satellite tracker installed (user, 2026-12-21) with
      gpsd deps — field satellite passes. Rig Doppler via hamlib/flrig TBD.
- [ ] Packet TNC idea (2026-12-22): USB audio dongle (CM108) + Kenwood-
      style cable to handhelds → Dire Wolf software TNC (KISS); FT-817
      DIY interface as-is is the ready-made test path. QSSTV 9.5.8 also
      in repos for SSTV (camera snapshots as TX images).
- [ ] More ideas (2026-12-22): EchoLink via SvxLink (apt `svxlink`,
      CM108/rk817 audio); Google Voice via browser (no client needed);
      LoRa cap for Cardputer ADV has GPS → position source if firmware
      exposes it (ADV as keyboard/mic/speaker/LoRa/GPS node); Cardputer
      ADV mic sharing needs custom UAC firmware (stock = HID+CDC only);
      iPhone USB tether needs `USB_IPHETH` in next kernel build
      (Android RNDIS already =y, WiFi hotspot works today).
- [x] ircDDBGateway built+installed (2026-12-22,
      /usr/local/bin/ircddbgatewayd; TimerControl sub-build skipped —
      wx3.2 Logger API mismatch, peripheral). Stack clarified: AMBE-
      Server installed+running (dongle handshake V120..E100 verified,
      UDP 2460) is the ThumbDV side; ircddbgatewayd is network-side
      only (no modem classes), MMDVMHost built (RF-modem host, no
      ThumbDV/AMBE-server client in this version). Softphone path =
      BlueDV client (Windows/Android) → AMBEServer on HamDeck;
      hotspot path = MMDVM modem board + MMDVMHost + gateways.
- [ ] Future ideas (2026-12-22): MeshCore on Cardputer ADV + external
      LoRa module, BLE companion via a working BT dongle; USB/BT weather
      sensors (BME280-class) logged + local web summary; GPS puck
      (gpsd already installed via gpredict) for sensor/tracker position;
      phone internet in field (WiFi hotspot works today; Android USB
      tether via built-in RNDIS; iPhone USB needs ipheth — not set);
      RepeaterBook CSV → CHIRP channel writes (CH340 now works);
      dmrconf not in trixie repos (source build if DMR CPS needed);
      fldigi already covers CW/RTTY/PSK decoding; QSSTV for SSTV with
      camera snapshots; Cardputer ADV mic/speaker over USB needs custom
      UAC firmware (stock = HID+CDC only).
      Headset mic verified direct-ALSA (`Capture MIC Path`=Hands Free
      Mic, arecord hw:0,0 RMS>0) but the PulseAudio source records
      digital silence (PA path mapping) — radio apps should use ALSA
      hw:0,0 directly. No internal mic fitted (Main Mic path = silence).
- [x] Casio fx-CG10: in USB Flash mode → 07cf:6102 Mass Storage
      (/dev/sda1, @MainMem/Capt, 17M) ✓ mounts RO. (First attempts:
      silent — charge-only mini cable / calc-side USB mode not engaged.)
      Second Casio (07cf:6103, 3M drive nearly full, .g1a add-ins +
      .py files) also MSC via usb-storage ✓ mounts RO.
- [x] TI-84 Plus C Silver Edition (0451:e008): vendor-bulk iface,
      driver=none by design; `tilp2` (installed) detects + attaches
      via DirectLink as ark ✓ (`tilp -n --calc=84pce --cable=usb`).
      File transfer path ready (GUI tilp / CLI). Original TI-84 Plus
      Silver (monochrome, same 0451:e008) also detects/attaches via
      tilp (TI84+ USB) ✓.
- [x] TI-Nspire CX II (0451:e022): enumerates vendor-bulk only
      (driver=none, no MSC drive presented in current calc USB mode).
      TI proprietary link protocol (libusb userspace; no simple drive
      access like the CG10). Calc-side mode check pending (home screen
      + replug → watch for MSC personality).
- [x] TI-Nspire (original, 0451:e012): same vendor-only enumeration
      (driver=none, no MSC) — proprietary TI link protocol family.
      B&W monochrome unit re-confirmed identical descriptors.
- [x] CH340 Arduino clone (junkbox): 1a86:7523 "USB Serial" enumerates,
      iface driver=none, no tty — same CH341 kernel gap (programming
      cable, (tr)uSDX CAT, and this board all unlock with one rebuild).
      A second generic CH340 board confirmed identical behavior
      (a third CH340 MCU board later also confirmed).
- [x] Adafruit Trinket M0 (239a:801f, SAMD21E18): composite CDC +
      MSC + HID; CircuitPython 2.0.0 REPL live on ttyACM0 ✓
      (ancient firmware; neopixel sketch was running on it).
- [x] Raspberry Pi Debug Probe (2e8a:000c, RP2040): CMSIS-DAP iface
      (driver none, libusb/OpenOCD-ready) + CDC-ACM UART bridge →
      ttyACM0 via built-in cdc_acm ✓ opens fine.
- [x] Saleae Logic clone (0925:3881, FX2 8ch): sigrok-cli +
      sigrok-firmware-fx2lafw installed; device found + captures work
      as ark (libusb, plugdev ACL after fw re-enumeration; 1MS/s × 2000
      samples verified, floating channels idle). PulseView GUI
      installed + in Ham Radio menu (Mali-G31 GL/Zink warnings benign,
      software fallback renders).
- [x] Teensy LC (junkbox): Teensyduino RawHID 16c0:0486 → 2× hidraw
      (sketch-dependent protocol; no echo to arbitrary packets).
      Installed PJRC-style udev rule (hidraw MODE=0666 + plugdev group)
      → ark opens both nodes. Serial-sketch Teensys would be ttyACM
      via built-in cdc_acm instead.
- [x] Adafruit Trinket (ATtiny85, 1781:0c9f "Trinket/Adafruit"):
      USBtiny bootloader enumerates as USBtinyISP; avrdude (usbtiny)
      finds + opens it and gets to ISP signature exchange ✓
      (bootloader exits after ~10 s idle — double-click reset to
      re-enter, then flash promptly with avrdude).
- [x] Dongle batch (2026-12-21): RTL8188CUS ×2 (0bda:8176, rtl8192cu ✓
      wlan1 up + scans), RTL8188EUS (0bda:8179, staging r8188eu ✓),
      Insignia BT (Realtek clone 6655:8771 — btrtl HCI init tx timeouts
      0x0c14/0x0c25, btmgmt still 0 controllers; hardware/init issue,
      not kernel config — mgmt is built-in unconditional). Remaining
      BT test: a genuine 0bda/CSR/Intel dongle.
- [x] Pi Pico (RP2040, junkbox): plugged in BOOTSEL mode — 2e8a:0003
      "RP2 Boot", RPI-RP2 mass-storage drive (/dev/sda1), no LED blink
      (bootloader runs no user code; BOOTS held at plug-in or blank
      flash). Drag-drop UF2 to flash; normal replug runs flashed app
      (MicroPython builds appear as CDC ttyACM via built-in cdc_acm).
- [ ] QtTinySA (https://github.com/g4ixt/QtTinySA) — review on a bigger
      display machine for UI/feature ideas for the HamDeck tinySA scope
      (user request 2026-12-19; not yet analyzed).
- [x] Audio output verified (2026-12-18): rk817 sink via PulseAudio,
      Playback Path=SPK_HP, tones audible at 30% and 85%; default sink
      volume set to 70% (remembered by PA per-sink). pavucontrol
      works via llvmpipe wrapper (same Mali-G31 GL workaround as Cheese;
      /usr/local/bin/pavucontrol-llvmpipe + user .desktop Exec override).
      Audio switching: `ham-audio` helper (status/usb/rk817/usb-mic/
      rk817-mic) + Ham Radio menu entries — PA sink/source defaults for
      rk817 vs CM108 (FT-817/DE-19); rk817 headset mic needs ALSA
      hw:0,0 in-app (PA source silent). (tr)uSDX has no USB audio
      (analog 3.5mm only, CH340 CAT now works post-rebuild).
      All custom tools also exposed via the HamDeck Tools GUI panel
      (Programs menu / `hamdeck-tools`): audio routing, radio apps,
      analyzer helpers, probes, panning + joypad-mouse toggles, with
      live status readouts (sink/source/mic path/screen/service).
- [ ] Panfrost GL follow-up rebuild: `DRM_PANFROST=m` + `MALI_BIFROST=m`
      A/B via modprobe blacklist (see docs/KERNEL-REBUILD-PLAN.md) —
      hardware GL for Cheese/pavucontrol/Firefox instead of llvmpipe.
- [x] **Kernel rebuild DONE (2026-12-21):** arkos.bsp.5.10 + Linaro 6.3.1,
      baseline config + `USB_SERIAL_CH341=m` only delta (BT_MGMT loop
      closed: mgmt unconditional in BSP, clone dongle init is the BT
      blocker). New kernel booted first try: rk915 WiFi ✓ (vermagic
      identical), CH340 cable → ttyUSB0 ✓, audio/joypad/X all ✓.
      Rollback on device: `~/kernel-backup/` (Image.orig510 + modules
      tarball). See docs/KERNEL-REBUILD-PLAN.md.
- [ ] Radio tests: WSJTX + (tr)uSDX — CAT is CH340 serial (1a86:7523,
      verified by unplug test), so CAT blocked with the CH341 gap above.
      Digital modes still possible today via analog audio: rk817 3.5mm
      speaker/mic ↔ (tr)uSDX audio jack, PTT via radio VOX, frequency/
      mode set manually on the radio. USB audio dongle (CM108, verified
      enumerating + PA sink/source) is the alternate audio path.
- [x] Xiegu DE-19 interface: composite box (Genesys hub + CM108 audio
      ✓ ALSA/PA works + CH340 CAT ✗ blocked, same CH341 gap).
- [x] FT-817 DIY interface: CP2104 CAT → ttyUSB0 via cp210x ✓ + CM108
      audio ✓ — full CAT+audio works today (flrig-ready at FT-817
      38400 baud when radio connected).
- [x] uBitX v6 interface (2026-12-21): CAT presents as CH340 (1a86:7523,
      Raduino Nano clone) → enumerates, driver=none, no tty — same
      CH341 kernel gap. Analog audio path (3.5mm) unaffected/tested
      via rk817.
- [x] Adafruit PyRuler (239a:804c, SAMD21E18 + CircuitPython 4.1):
      composite CDC+MSC+HID+Audio; REPL live on ttyACM0 (cdc_acm),
      executes code ✓. (2019 firmware — could update via drive drop.)
- [x] RTL-SDR sticks ALIVE (verdict corrected 2026-12-22): generic
      RTL2838/R820T ×2 both receive FM broadcast on SkyNet (rtl_power
      peaks ~20 dB vs ~6 dB floor: 90.3/99.5/104.8/106.9 MHz…) with NO
      antenna attached. Earlier "PLL not locked = dead" call was wrong:
      a single PLL warning is benign (RTL-SDR Blog: normal if not
      constantly scrolling), and narrowband IQ stdev ~0.5 with no
      signal/antenna is just quantization. Proper test = rtl_power
      spectrum / demod with antenna. Blog V4 still a fine upgrade.
- [ ] `apt upgrade` — only after a full card backup (expansion gives
      room now; btrfs corruption history says backup first).
