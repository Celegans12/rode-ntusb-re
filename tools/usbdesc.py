"""Read-only USB descriptor dump via the parent hub (IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION).
Usage: python usbdesc.py <hub interface path> <port> <outdir>
Sends only GET_DESCRIPTOR requests (device, config, strings). No driver change, no writes."""
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = wt.HANDLE
IOCTL_GET_DESC = 0x220410
def open_hub(path):
    h = k32.CreateFileW(path, 0x40000000, 2, None, 3, 0, None)  # GENERIC_WRITE, FILE_SHARE_WRITE (as usbview does)
    if h in (None, wt.HANDLE(-1).value): raise OSError(ctypes.get_last_error(), 'open hub')
    return h
def get_desc(h, port, dtype, idx, lang=0, length=4096):
    hdr = struct.pack('<IB', port, 0) + b'\0\0\0' # padding handled below
    # USB_DESCRIPTOR_REQUEST: ULONG ConnectionIndex; struct {UCHAR bmRequest; UCHAR bRequest; USHORT wValue; USHORT wIndex; USHORT wLength;} SetupPacket; UCHAR Data[];
    req = struct.pack('<IBBHHH', port, 0x80, 6, (dtype << 8) | idx, lang, length) + b'\0' * length
    buf = ctypes.create_string_buffer(req, len(req)); ret = wt.DWORD()
    ok = k32.DeviceIoControl(h, IOCTL_GET_DESC, buf, len(req), buf, len(req), ctypes.byref(ret), None)
    if not ok: return None
    return buf.raw[12:ret.value]
def main():
    path, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    os.makedirs(out, exist_ok=True); h = open_hub(path)
    dev = get_desc(h, port, 1, 0, length=18); open(f'{out}/device.bin','wb').write(dev)
    cfg9 = get_desc(h, port, 2, 0, length=9); total = struct.unpack_from('<H', cfg9, 2)[0]
    cfg = get_desc(h, port, 2, 0, length=total); open(f'{out}/config.bin','wb').write(cfg)
    langs = get_desc(h, port, 3, 0, length=255) or b''
    strings = {}
    lang = struct.unpack_from('<H', langs, 2)[0] if len(langs) >= 4 else 0x409
    for i in range(1, 16):
        s = get_desc(h, port, 3, i, lang, 255)
        if s and len(s) > 2: strings[i] = s[2:s[0]].decode('utf-16le', 'replace')
    # also try BOS / device qualifier (expected to fail on FS-only)
    q = get_desc(h, port, 6, 0, length=10)
    json.dump({'langids': langs.hex(), 'strings': strings, 'qualifier': q.hex() if q else None}, open(f'{out}/strings.json','w'), indent=1)
    print('device', dev.hex()); print('config', total, 'bytes'); print('strings', strings); print('qualifier', q.hex() if q else None)
main()
