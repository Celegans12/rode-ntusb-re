#!/usr/bin/env python3
"""WSL, read-only: snapshot the 256-byte C-Media register space N times (C3/02, IN only) to find live registers."""
import usb.core, sys, time
d = usb.core.find(idVendor=0x19f7, idProduct=0x0003)
n = int(sys.argv[1]); out = sys.argv[2]
snaps = []
for k in range(n):
    b = b''.join(bytes(d.ctrl_transfer(0xC3, 0x02, a, 0, 64, timeout=500)) for a in range(0, 256, 64))
    snaps.append(b); time.sleep(0.5)
open(out, 'wb').write(b''.join(snaps))
live = [i for i in range(256) if len({s[i] for s in snaps}) > 1]
print('live registers:', [f'{i:02x}' for i in live])
for i in live: print(f'{i:02x}:', ' '.join(f'{s[i]:02x}' for s in snaps))
