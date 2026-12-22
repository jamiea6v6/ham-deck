#!/usr/bin/env python3
"""Dumb-ham NanoVNA sweeper: minimal terminal SWR checker for field use.

Sets center/span, sweeps 101 points, reads S11, prints SWR summary +
sparkline. Interactive loop: Enter repeats, c=center, s=span, q=quit.
Args: --port (default first /dev/ttyACM*), --center MHz, --span MHz.
Protocol: original NanoVNA/H ASCII (sweepfreq + data 0). TinySA detected
and refused with guidance (use NanoVNA-Saver for TinySA)."""
import argparse, glob, math, re, serial, sys, time

def open_port(explicit):
    cands = [explicit] if explicit else sorted(glob.glob('/dev/ttyACM*'))
    for p in cands:
        try:
            return serial.Serial(p, 115200, timeout=2), p
        except Exception:
            continue
    sys.exit('no ttyACM device found (NanoVNA plugged in?)')

def send(s, cmd):
    s.write((cmd + '\r\n').encode())
    time.sleep(0.15)

def read_all(s, idle=1.2, cap=8.0):
    out = b''; t0 = time.time(); last = time.time()
    while time.time() - t0 < cap:
        chunk = s.read(4096)
        if chunk:
            out += chunk; last = time.time()
        elif out and time.time() - last > idle:
            break
    return out.decode(errors='replace')

def sweep(s, center_hz, span_hz, points=101):
    start = int(center_hz - span_hz / 2); stop = int(center_hz + span_hz / 2)
    send(s, f'sweepfreq {start} {stop} {points}')
    time.sleep(points / 50.0)  # device sweeps ~50-100 pts/s
    send(s, 'data 0')
    txt = read_all(s)
    if 'sweepfreq?' in txt or 'ch>' in txt and len(txt) < 200:
        pass  # TinySA-style error detection handled by caller via parse fail
    toks = re.findall(r'-?\d+\.\d+(?:e[+-]?\d+)?', txt)
    vals = [float(t) for t in toks]
    pairs = [(vals[i], vals[i+1]) for i in range(0, len(vals) - 1, 2)]
    return start, stop, pairs

def cswr(v, width=5):
    """SWR value with ANSI color: green <2, yellow 2-2.5, red >2.5."""
    code = '\033[32m' if v < 2.0 else ('\033[33m' if v <= 2.5 else '\033[31m')
    return f"{code}{v:{width}.2f}\033[0m"

def swr_of(re_, im_):
    g = (re_*re_ + im_*im_) ** 0.5
    if g >= 0.999: return 99.9
    return (1 + g) / (1 - g)

def main():
    ap = argparse.ArgumentParser(description='Dumb-ham NanoVNA SWR sweeper')
    ap.add_argument('--port', default='')
    ap.add_argument('--center', type=float, default=14.200, help='MHz')
    ap.add_argument('--span', type=float, default=4.000, help='MHz')
    a = ap.parse_args()
    s, port = open_port(a.port)
    print(f'dumb-ham on {port}')
    center, span = a.center, a.span
    while True:
        start, stop, pairs = sweep(s, center * 1e6, span * 1e6)
        if len(pairs) < 10:
            print('No sweep data parsed — is this a NanoVNA (not TinySA)? '
                  'Use NanoVNA-Saver for TinySA.')
            s.close(); return
        n = len(pairs)
        swrs = [swr_of(r, i) for r, i in pairs]
        freqs = [start + (stop - start) * k / (n - 1) for k in range(n)]
        kmin = min(range(n), key=lambda k: swrs[k])
        print(f'\nSweep {start/1e6:.3f}–{stop/1e6:.3f} MHz  ({n} pts)')
        print(f'  Best SWR {cswr(swrs[kmin], 4)} @ {freqs[kmin]/1e6:.4f} MHz   '
              f'Center SWR {cswr(swrs[n//2], 5)}   Worst {cswr(max(swrs), 6)}')
        blocks = ' ▁▂▃▄▅▆▇█'
        def blk(v):  # log-ish: spreads the useful 1–10 SWR range over all blocks
            return blocks[min(8, int(math.log2(max(v, 1.0)) * 2.2))] if v > 1 else blocks[0]
        print('  SWR sparkline (1 char = 1 point, log scale, full block = SWR ≥ ~11):')
        print(f'  |{"".join(blk(v) for v in swrs)}|')
        print(f"    {'MHz':>9}   SWR")
        for k in range(0, n, 10):
            print(f'    {freqs[k]/1e6:9.4f} MHz  SWR {cswr(swrs[k])}')
        if (n - 1) % 10 != 0:
            print(f'    {freqs[-1]/1e6:9.4f} MHz  SWR {cswr(swrs[-1])}')
        try:
            cmd = input('\n[Enter]=repeat, c=center, s=span, q=quit: ').strip().lower()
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
    s.close()

if __name__ == '__main__':
    main()
