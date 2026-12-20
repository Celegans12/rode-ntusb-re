"""C-Media HID register reader for the NT-USB (CM6533-style reports, report ID 1, 16 bytes).
Only ever sends zero-length output reports (address only, no data) unless a mode below says otherwise. Logs every exchange."""
import hid, sys, time, json
LOG = open('dumps/cm_hid_log.txt', 'a', encoding='utf-8')
def log(s): print(s); LOG.write(time.strftime('%H:%M:%S ') + s + '\n'); LOG.flush()
def dev():
    p = [d['path'] for d in hid.enumerate(0x19f7, 3) if d['usage_page'] == 0xc][0]
    h = hid.device(); h.open_path(p); return h
def get(h):
    r = bytes(h.get_input_report(1, 16)); log('GET  ' + r.hex(' ')); return r
def set_addr(h, addr):
    assert addr != 0x3E
    pkt = bytes([1, addr >> 8 & 0xff, addr & 0xff, 0]) + bytes(12)   # length 0: no data written
    n = h.write(pkt); log(f'SET  {pkt.hex(" ")}  -> {n}'); return n
if __name__ == '__main__':
    h = dev(); mode = sys.argv[1]
    if mode == 'probe':
        get(h); set_addr(h, int(sys.argv[2], 0)); time.sleep(0.05); get(h); get(h)

def set_ptr(h, val):
    """Write ONE byte to register 0x00FF (the read start-address register, CM6533 datasheet 6.4.2 note)."""
    pkt = bytes([1, 0x00, 0xFF, 1, val & 0xff]) + bytes(11)
    n = h.write(pkt); log(f'SETP {pkt.hex(" ")}  -> {n}'); return n
if __name__ == '__main__' and sys.argv[1] == 'ptr':
    h = dev(); get(h); set_ptr(h, int(sys.argv[2], 0)); time.sleep(0.05); get(h)

def ee_read(h, addr):
    """CM108/CM119-family EEPROM word read: out [0x80, 0, 0, 0x80|addr]; result in the next input report."""
    assert 0 <= addr < 0x40
    pkt = bytes([1, 0x80, 0, 0, 0x80 | addr]) + bytes(11)
    h.set_nonblocking(1)
    while h.read(64): pass
    n = h.write(pkt); log(f'EERD {pkt.hex(" ")} -> {n}')
    t = time.time(); r = None
    while time.time() - t < 0.3:
        r = h.read(64)
        if r: log('INT  ' + bytes(r).hex(' ')); break
        time.sleep(0.005)
    return bytes(r) if r else None, get(h)
if __name__ == '__main__' and sys.argv[1] == 'ee':
    h = dev()
    for a in [int(x, 0) for x in sys.argv[2:]]: ee_read(h, a)
