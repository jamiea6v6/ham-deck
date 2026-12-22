#!/usr/bin/env python3
"""Dumb-ham tinySA sweeper: minimal terminal spectrum view for field use.

Sets center/span via `scan`, reads trace via `data`, prints peak/noise
summary + sparkline + table. The tinySA's own screen shows the same sweep.
Args: --port (default first /dev/ttyACM*), --center MHz, --span MHz,
--points (default 290). Protocol: tinySA console commands (scan/data).
"""
import argparse, glob, re, serial, sys, time, statistics

def open_port(explicit):
    cands = [explicit] if explicit else sorted(glob.glob('/dev/ttyACM*'))
    for p in cands:
        try:
            return serial.Serial(p, 115200, timeout=2), p
        except Exception:
            continue
    sys.exit('no ttyACM device found (tinySA plugged in?)')

def send(s, cmd):
    s.write((cmd + '\r\n').encode())
    time.sleep(0.15)

def read_all(s, idle=1.2, cap=10.0):
    out = b''; t0 = time.time(); last = time.time()
    while time.time() - t0 < cap:
        chunk = s.read(8192)
        if chunk:
            out += chunk; last = time.time()
        elif out and time.time() - last > idle:
            break
    return out.decode(errors='replace')

def cmd_data(s, args):
    send(s, f'data {args}')
    txt = read_all(s)
    toks = re.findall(r'-?\d+\.\d+(?:e[+-]?\d+)?', txt)
    return [float(t) for t in toks]

def sweep(s, center_hz, span_hz, points):
    start = int(center_hz - span_hz / 2); stop = int(center_hz + span_hz / 2)
    send(s, f'scan {start} {stop} {points}')
    time.sleep(2.0)  # device sweeps continuously; let trace fill
    vals = cmd_data(s, '0')
    if len(vals) < 20:
        vals = cmd_data(s, '')
    send(s, 'resume')  # keep the tinySA screen sweeping live between reads
    return start, stop, vals

# Ham band presets (US allocations): name, center MHz, span MHz (full band)
BANDS = [
    ('160m', 1.900, 0.200), ('80m', 3.750, 0.500), ('60m', 5.367, 0.075),
    ('40m', 7.150, 0.300), ('30m', 10.125, 0.050), ('20m', 14.175, 0.350),
    ('17m', 18.118, 0.100), ('15m', 21.225, 0.450), ('12m', 24.940, 0.100),
    ('10m', 28.850, 1.700), ('6m', 52.000, 4.000), ('2m', 146.000, 4.000),
    ('70cm', 435.000, 30.000),
]

def pick_band():
    print('\nBands:')
    for i, (name, c, sp) in enumerate(BANDS, 1):
        print(f'  {i:2d} {name:5s} center {c:g} span {sp:g} MHz')
    v = input('band number/name: ').strip().lower()
    for name, c, sp in BANDS:
        if v == name:
            return c, sp
    try:
        i = int(v)
        if 1 <= i <= len(BANDS):
            return BANDS[i-1][1], BANDS[i-1][2]
    except ValueError:
        pass
    return None

def main():
    ap = argparse.ArgumentParser(description='Dumb-ham tinySA terminal sweeper')
    ap.add_argument('--port', default='')
    ap.add_argument('--center', type=float, default=14.200, help='MHz')
    ap.add_argument('--span', type=float, default=4.000, help='MHz')
    ap.add_argument('--points', type=int, default=290)
    ap.add_argument('--band', default='', help='ham band preset e.g. 40m, 20m, 70cm')
    ap.add_argument('--live', action='store_true', help='continuous scope scrolling (Ctrl-C exits)')
    ap.add_argument('bandpos', nargs='*', help='optional band preset, e.g. 20m ("band" word ignored)')
    a = ap.parse_args()
    s, port = open_port(a.port)
    print(f'dumb-tinySA on {port}')
    center, span = a.center, a.span
    if not a.band and a.bandpos:
        for tok in a.bandpos:
            if tok.lower() in [b[0] for b in BANDS]:
                a.band = tok.lower(); break
    bandname = ''
    if a.band:
        hit = [b for b in BANDS if b[0] == a.band.lower()]
        if hit:
            bandname, center, span = hit[0]
            print(f'band {bandname}: center {center} span {span} MHz')
    if a.live:
        print(f'live scope {center}±{span/2} MHz (Ctrl-C exits)')
        try:
            while True:
                start, stop, vals = sweep(s, center * 1e6, span * 1e6, a.points)
                if len(vals) < 20:
                    print('no trace data — tinySA disconnected?'); break
                n = len(vals)
                kp = max(range(n), key=lambda k: vals[k])
                f0 = start + (stop - start) * kp / (n - 1)
                lo, hi = min(vals), max(vals)
                if hi - lo < 1: hi = lo + 1
                blocks = ' ▁▂▃▄▅▆▇█'
                line = ''.join(blocks[min(8, int((v - lo) / (hi - lo) * 8.99))] for v in vals)
                med = statistics.median(vals)
                print(f'peak {vals[kp]:.1f} dBm @{f0/1e6:.4f} MHz  noise {med:.1f}  |{line}|', flush=True)
        except KeyboardInterrupt:
            pass
        s.close(); return
    while True:
        start, stop, vals = sweep(s, center * 1e6, span * 1e6, a.points)
        if len(vals) < 20:
            print('No trace data parsed — is this a tinySA (not NanoVNA)? '
                  'Use nanovna-dumb for NanoVNA, NanoVNA-Saver for either.')
            s.close(); return
        n = len(vals)
        freqs = [start + (stop - start) * k / (n - 1) for k in range(n)]
        kpeak = max(range(n), key=lambda k: vals[k])
        med = statistics.median(vals)
        print(f'\nSweep {start/1e6:.3f}–{stop/1e6:.3f} MHz  ({n} pts)')
        print(f'  Peak {vals[kpeak]:.1f} dBm @ {freqs[kpeak]/1e6:.4f} MHz   '
              f'Noise median {med:.1f} dBm   Range {min(vals):.1f}..{max(vals):.1f} dBm')
        lo, hi = min(vals), max(vals)
        if hi - lo < 1: hi = lo + 1
        blocks = ' ▁▂▃▄▅▆▇█'
        line = ''.join(blocks[min(8, int((v - lo) / (hi - lo) * 8.99))] for v in vals)
        print(f'  Level sparkline ({lo:.0f}..{hi:.0f} dBm auto-scale):')
        print(f'  |{line}|')
        stride = max(1, n // 12)
        print(f"    {'MHz':>9}   dBm")
        for k in range(0, n, stride):
            print(f'    {freqs[k]/1e6:9.4f} MHz  {vals[k]:6.1f}')
        if (n - 1) % stride != 0:
            print(f'    {freqs[-1]/1e6:9.4f} MHz  {vals[-1]:6.1f}')
        try:
            cmd = input('\n[Enter]=repeat, c=center, s=span, b=band, q=quit: ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if cmd == 'q':
            break
        elif cmd == 'c':
            v = input('center MHz: ').strip()
            if v: center = float(v)
        elif cmd == 's':
            v = input('span MHz: ').strip()
            if v: span = float(v)
        elif cmd == 'b':
            got = pick_band()
            if got: center, span = got
    s.close()

if __name__ == '__main__':
    main()
