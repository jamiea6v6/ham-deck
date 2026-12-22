#!/usr/bin/env python3
"""HamDeck Tools — one-button launcher for the XF40H cyberdeck.
Audio routing, radio apps, analyzer helpers, screen toggle, probes.
Backend tools stay CLI (ham-audio, nanovna-dumb, tinysa-dumb, ...);
this panel just makes them forgettable-proof menu buttons."""
import os, subprocess, tkinter as tk
from tkinter import ttk

def run(cmd, shell=False):
    subprocess.Popen(cmd, shell=shell, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)

def term(title, cmdline):
    run(["xterm", "-T", title, "-e", "bash", "-lc", cmdline + "; exec bash"])

def audio_mode(mode):
    run(["ham-audio", mode])
    root.after(600, refresh)

def joypad_toggle():
    st = subprocess.run(["systemctl", "is-active", "joypad-mouse.service"],
                        capture_output=True, text=True).stdout.strip()
    if st == "active":
        run(["sudo", "-n", "systemctl", "stop", "joypad-mouse.service"])
    else:
        run(["sudo", "-n", "systemctl", "start", "joypad-mouse.service"])
    root.after(600, refresh)

def short_sink(s):
    if "rk817" in s: return "Built-in rk817"
    if "C-Media" in s or "usb-" in s: return "USB interface (CM108)"
    return s

def refresh():
    try:
        info = subprocess.run(["pactl", "info"], capture_output=True, text=True, timeout=5).stdout
        sink = next((l.split(": ", 1)[1] for l in info.splitlines() if l.startswith("Default Sink:")), "?")
        src = next((l.split(": ", 1)[1] for l in info.splitlines() if l.startswith("Default Source:")), "?")
    except Exception:
        sink = src = "?"
    try:
        mic = subprocess.run(["amixer", "-c0", "sget", "Capture MIC Path"],
                             capture_output=True, text=True, timeout=5).stdout
        mic = next((l.strip() for l in mic.splitlines() if "Item0" in l), "?")
    except Exception:
        mic = "?"
    try:
        xr = subprocess.run(["xrandr", "--query"], capture_output=True, text=True, timeout=5).stdout
        cur = next((l for l in xr.splitlines() if l.startswith("Screen")), "?")
    except Exception:
        cur = "?"
    try:
        jm = subprocess.run(["systemctl", "is-active", "joypad-mouse.service"],
                            capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        jm = "?"
    status.set(f"Out: {short_sink(sink)}\nIn: {short_sink(src)}\n"
               f"Mic path: {mic}\nScreen: {cur}\nJoypad-mouse: {jm}")
    joybtn.config(text="Joypad Mouse: STOP" if jm == "active" else "Joypad Mouse: START")

root = tk.Tk()
root.title("HamDeck Tools")
root.geometry("720x680+0+25")
status = tk.StringVar()
tk.Label(root, textvariable=status, justify="left", anchor="w",
         font=("TkDefaultFont", 11)).pack(fill="x", padx=8, pady=6)

def section(name):
    ttk.Label(root, text=name, font=("TkDefaultFont", 12, "bold")).pack(anchor="w", padx=8, pady=(10, 2))

def row(buttons):
    f = ttk.Frame(root); f.pack(fill="x", padx=8)
    for txt, fn in buttons:
        ttk.Button(f, text=txt, command=fn).pack(side="left", expand=True, fill="x", padx=2, pady=2)
    return f

section("Audio routing")
row([("USB Interface", lambda: audio_mode("usb")),
     ("Built-in rk817", lambda: audio_mode("rk817")),
     ("Arm rk817 Mic", lambda: audio_mode("rk817-mic"))])
row([("Pavucontrol", lambda: run(["pavucontrol-llvmpipe"])),
     ("Refresh Status", refresh)])

section("Radio apps")
row([("Fldigi", lambda: run(["fldigi"])),
     ("FLRig", lambda: run(["flrig"])),
     ("WSJT-X", lambda: run(["wsjtx"])),
     ("Gqrx", lambda: run(["gqrx"]))])

section("Analyzers & SDR")
row([("NanoVNA Saver", lambda: run(["/home/ark/.local/bin/NanoVNASaver"])),
     ("Dumb-Ham VNA", lambda: term("dumb-ham NanoVNA", "nanovna-dumb")),
     ("TinySA Dumb", lambda: term("dumb tinySA", "tinysa-dumb")),
     ("TinySA Live 20m", lambda: term("tinySA live 20m", "tinysa-dumb --band 20m --live"))])
row([("PulseView", lambda: run(["pulseview"], )),
     ("RG35xx SDR", lambda: run(["/home/ark/bin/run-rg35xxsdr.sh"])),
     ("KStars", lambda: run(["kstars"])),
     ("CHIRP", lambda: run(["chirpw"]))])

section("System & probes")
row([("Toggle Big Desktop", lambda: run(["panning-toggle"])),
     ("HamDeck Probe", lambda: term("hamdeck-probe", "sudo hamdeck-probe manual; echo; ls -t /root/hamdeck-probe-*.txt | head -1"))])
joybtn = ttk.Button(root, text="Joypad Mouse: …", command=joypad_toggle)
joybtn.pack(fill="x", padx=8, pady=2)
row([("Cheese (camera)", lambda: run(["cheese-llvmpipe"])),
     ("Refresh Status", refresh)])

refresh()
root.mainloop()
