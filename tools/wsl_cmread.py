#!/usr/bin/env python3
"""Run in WSL with the NT-USB attached via usbipd. READ-ONLY by construction: every control transfer is checked to be
device-to-host (bmRequestType bit 7 set). Dumps lsusb -v, the raw HID report descriptor, and C-Media vendor reads:
  C3/02 register read (wValue = start address, 64 B), C3/04 flash read (CM6533 datasheet 6.5)."""
import usb.core, subprocess, glob, os, sys, json
OUT = sys.argv[1] if len(sys.argv) > 1 else 'dumps/linux'
os.makedirs(OUT, exist_ok=True)
d = usb.core.find(idVendor=0x19f7, idProduct=0x0003); assert d, 'NT-USB not attached'
open(f'{OUT}/lsusb-v.txt', 'w').write(subprocess.run(['lsusb', '-v', '-d', '19f7:0003'], capture_output=True, text=True).stdout)
for p in glob.glob('/sys/class/hidraw/hidraw*/device/report_descriptor'):
    if '19F7' in open(os.path.dirname(p) + '/uevent').read().upper():
        rd = open(p, 'rb').read(); open(f'{OUT}/hid_report_descriptor.bin', 'wb').write(rd); print('report descriptor', len(rd), 'B')
def rd(bm, req, val, idx, n):
    assert bm & 0x80, 'refusing host-to-device request'
    try: return bytes(d.ctrl_transfer(bm, req, val, idx, n, timeout=500))
    except usb.core.USBError as e: return e
res = {}
for name, req in (('reg', 0x02), ('flash', 0x04)):
    blob = bytearray(); first = rd(0xC3, req, 0, 0, 64)
    print(name, 'addr 0:', first if isinstance(first, Exception) else first.hex(' '))
    if isinstance(first, Exception): res[name] = str(first); continue
    limit = 0x10000 if name == 'reg' else 0x40000
    for a in range(0, min(limit, 0x10000), 64):
        r = rd(0xC3, req, a, 0, 64)
        if isinstance(r, Exception): print(name, f'stop at {a:#06x}: {r}'); break
        blob += r
    open(f'{OUT}/{name}_C3_{req:02X}.bin', 'wb').write(blob); res[name] = len(blob); print(name, 'dumped', len(blob), 'B')
json.dump(res, open(f'{OUT}/summary.json', 'w'), indent=1)
