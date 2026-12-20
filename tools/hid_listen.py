"""Passive: print every HID input report from the NT-USB for N seconds (turn the knobs while it runs). Sends nothing."""
import hid, time, sys
sec = float(sys.argv[1]) if len(sys.argv) > 1 else 20
hs = []
for d in hid.enumerate(0x19f7, 0x0003):
    h = hid.device(); h.open_path(d['path']); h.set_nonblocking(1); hs.append((hex(d['usage_page']), h))
t0 = time.time()
while time.time() - t0 < sec:
    for name, h in hs:
        r = h.read(64)
        if r: print(f'{time.time()-t0:7.3f}s page {name}: {bytes(r).hex(" ")}', flush=True)
    time.sleep(0.002)
