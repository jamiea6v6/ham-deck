#!/usr/bin/env python3
"""XF40H joypad -> mouse (left stick, silk Y/X clicks) + volume rocker
(rg351-keys VOLUMEUP/DOWN) -> PulseAudio sink volume with repeat-while-held.
Runs as root via joypad-mouse.service. Grabs both input devices."""
import time, threading, subprocess, select
from evdev import InputDevice, UInput, ecodes, list_devices

DEADZONE = 350
MAXSPEED = 5.0  # px per 10ms tick at full deflection
VOL_STEP = "+5%"
VOL_REPEAT = 0.12

def find_by_names(names):
    for path in list_devices():
        try:
            d = InputDevice(path)
        except Exception:
            continue
        if any(n in d.name for n in names):
            return d
    return None

def scale(v):
    a = abs(v)
    if a <= DEADZONE:
        return 0
    return ((a - DEADZONE) / 1550.0) ** 1.5 * MAXSPEED * (1 if v > 0 else -1)

def pactl_volume(direction):
    # direction: +1 up, -1 down. Runs as root: authenticate to ark's
    # PulseAudio with its cookie (root without cookie gets Access denied).
    arg = VOL_STEP if direction > 0 else VOL_STEP.replace("+", "-")
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
           "PULSE_SERVER": "unix:/run/user/1000/pulse/native",
           "PULSE_COOKIE": "/home/ark/.config/pulse/cookie"}
    try:
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", arg],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=5, env=env)
    except Exception:
        pass

def volume_thread(stop):
    while not stop.is_set():
        vdev = find_by_names(["rg351-keys"])
        if vdev is None:
            time.sleep(2)
            continue
        print(f"joypad-mouse: volume keys on {vdev.path} {vdev.name}", flush=True)
        held = 0  # +1 VOL_UP held, -1 VOL_DOWN held, 0 none
        last = 0.0
        try:
            vdev.grab()
            while not stop.is_set():
                r, _, _ = select.select([vdev.fd], [], [], 0.05)
                now = time.time()
                if r:
                    for event in vdev.read():
                        if event.type == ecodes.EV_KEY:
                            if event.code == ecodes.KEY_VOLUMEUP and event.value == 1:
                                held = 1
                            elif event.code == ecodes.KEY_VOLUMEUP and event.value == 0:
                                held = 0
                            elif event.code == ecodes.KEY_VOLUMEDOWN and event.value == 1:
                                held = -1
                            elif event.code == ecodes.KEY_VOLUMEDOWN and event.value == 0:
                                held = 0
                    if held:
                        pactl_volume(held)
                        last = now
                elif held and now - last >= VOL_REPEAT:
                    pactl_volume(held)
                    last = now
        except OSError as e:
            print(f"joypad-mouse: volume device lost ({e}), retrying", flush=True)
        finally:
            try: vdev.ungrab()
            except Exception: pass
            time.sleep(1)

def main():
    while True:
        dev = find_by_names(["GO-Super", "joypad"])
        if dev is None:
            time.sleep(2)
            continue
        print(f"joypad-mouse: using {dev.path} {dev.name}", flush=True)
        ui = UInput({
            ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y],
            ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT],
        }, name="joypad-mouse", version=0x1)
        state = {"x": 0, "y": 0}
        stop = threading.Event()

        def mover():
            while not stop.is_set():
                dx = scale(state["x"]); dy = scale(state["y"])
                if dx or dy:
                    if dx: ui.write(ecodes.EV_REL, ecodes.REL_X, int(dx))
                    if dy: ui.write(ecodes.EV_REL, ecodes.REL_Y, int(dy))
                    ui.syn()
                time.sleep(0.01)

        t = threading.Thread(target=mover, daemon=True)
        vt = threading.Thread(target=volume_thread, args=(stop,), daemon=True)
        try:
            dev.grab()
            t.start(); vt.start()
            for event in dev.read_loop():
                if event.type == ecodes.EV_ABS:
                    if event.code == ecodes.ABS_X: state["x"] = event.value
                    elif event.code == ecodes.ABS_Y: state["y"] = event.value
                elif event.type == ecodes.EV_KEY:
                    if event.code == 308:      # silk Y (WEST) -> left click
                        ui.write(ecodes.EV_KEY, ecodes.BTN_LEFT, event.value); ui.syn()
                    elif event.code == 307:    # silk X (NORTH) -> right click
                        ui.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, event.value); ui.syn()
                    elif event.code == 547:    # BTN_THUMB_L (L3, if wired)
                        ui.write(ecodes.EV_KEY, ecodes.BTN_LEFT, event.value); ui.syn()
                    elif event.code == 705 and event.value == 1:  # START (TRIGGER_HAPPY2) toggles big desktop (panning)
                        subprocess.Popen(
                            ["runuser", "-u", "ark", "--", "/usr/local/bin/panning-toggle"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    elif event.code == 704 and event.value == 1:  # SELECT (TRIGGER_HAPPY1) toggles onboard via D-Bus
                        subprocess.Popen(
                            ["runuser", "-u", "ark", "--", "env",
                             "DISPLAY=:0", "XAUTHORITY=/home/ark/.Xauthority",
                             "XDG_RUNTIME_DIR=/run/user/1000",
                             "gdbus", "call", "--session",
                             "--dest", "org.onboard.Onboard",
                             "--object-path", "/org/onboard/Onboard/Keyboard",
                             "--method", "org.onboard.Onboard.Keyboard.ToggleVisible"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as e:
            print(f"joypad-mouse: device lost ({e}), retrying", flush=True)
        finally:
            stop.set()
            try: dev.ungrab()
            except Exception: pass
            ui.close()
            time.sleep(1)

if __name__ == "__main__":
    main()
