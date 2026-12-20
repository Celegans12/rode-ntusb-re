#!/usr/bin/env python3
"""WSL: find live gain/mute registers. Only host-to-device requests allowed: standard UAC1 SET_CUR on
FU9 (headphone) / FU10 (mic) volume and mute -- the same requests Windows sends when a slider moves.
Reads registers with C3/02 (IN). Restores the original GET_CUR values at the end."""
import usb.core, usb.util, struct, json, sys, time
d = usb.core.find(idVendor=0x19f7, idProduct=0x0003); assert d
IFACE = 0
KD = d.is_kernel_driver_active(IFACE)
if KD: d.detach_kernel_driver(IFACE)
def regs():
    return b''.join(bytes(d.ctrl_transfer(0xC3, 0x02, a, 0, 64, timeout=500)) for a in range(0, 256, 64))
def get(unit, cs, ch, req=0x81):
    n = 1 if cs == 1 else 2
    b = bytes(d.ctrl_transfer(0xA1, req, (cs << 8) | ch, (unit << 8) | IFACE, n, timeout=500))
    return b[0] if n == 1 else struct.unpack('<h', b)[0]
def set_(unit, cs, ch, val):
    assert unit in (9, 10) and cs in (1, 2)          # allowlist: FU9/FU10 mute/volume only
    data = bytes([val]) if cs == 1 else struct.pack('<h', val)
    d.ctrl_transfer(0x21, 0x01, (cs << 8) | ch, (unit << 8) | IFACE, data, timeout=500)
def diff(a, b): return {f'{i:02x}': (a[i], b[i]) for i in range(256) if a[i] != b[i]}
log = {}
# controls: FU (master ch0 mute, ch1/ch2 volume) per descriptor
orig = {}
for u in (9, 10):
    orig[(u, 1, 0)] = get(u, 1, 0)
    for ch in (1, 2):
        orig[(u, 2, ch)] = get(u, 2, ch)
        log[f'range FU{u} ch{ch}'] = [get(u, 2, ch, r) for r in (0x82, 0x83, 0x84)]  # MIN MAX RES
print('original', orig); print('ranges', log)
base = regs()
steps = []
try:
    for u in (10, 9):
        lo, hi, res = log[f'range FU{u} ch1']
        for ch in (1, 2):
            for v in sorted({lo, hi, 0 if lo <= 0 <= hi else lo, lo + 256 * 3 if lo + 768 <= hi else hi}):
                set_(u, 2, ch, v); time.sleep(0.05); r = regs()
                steps.append({'unit': u, 'ch': ch, 'vol_raw': v, 'vol_dB': v / 256, 'changed': diff(base, r)})
                print(f'FU{u} ch{ch} vol {v/256:+6.2f} dB ->', diff(base, r))
            set_(u, 2, ch, orig[(u, 2, ch)])
        for m in (1, 0):
            set_(u, 1, 0, m); time.sleep(0.05); r = regs()
            steps.append({'unit': u, 'mute': m, 'changed': diff(base, r)}); print(f'FU{u} mute {m} ->', diff(base, r))
        set_(u, 1, 0, orig[(u, 1, 0)])
finally:
    for (u, cs, ch), v in orig.items(): set_(u, cs, ch, v)
    after = regs(); print('after restore, diff vs base:', diff(base, after))
    if KD:
        usb.util.dispose_resources(d); d.attach_kernel_driver(IFACE)
json.dump({'orig': {str(k): v for k, v in orig.items()}, 'ranges': log, 'steps': steps,
           'restore_diff': diff(base, after)}, open(sys.argv[1], 'w'), indent=1)
