# HID interface

Read with `HidP_GetCaps` (`tools/hidcaps.py`, raw: `dumps/hidcaps.json`); the raw 104-byte report descriptor cannot be
fetched on Windows without a filter driver (hub IOCTL only sends device-recipient requests).

| Collection | Report | Content |
|---|---|---|
| Consumer Control (0x0C/0x01) | ID 1, IN 16 B | Vol+ E9, Vol- EA, Mute E2, Next B5, Prev B6, Stop B7, Play/Pause CD; vendor page 0xFF01 bit; **vendor page 0xFF07: 11 B input** |
| same | ID 1, OUT 16 B | **vendor page 0xFF07: 15 B output** |
| Telephony Headset (0x0B/0x05) | ID 2, IN 2 B | Hook switch 0x20 |

- The media keys and telephony hook are the codec chip's generic GPIO-key template; the NT-USB has no buttons, so they
  are probably unused pins.
- **The 0xFF07 vendor channel** is the likely register / EEPROM / I2C access path of the codec chip. Both collections
  open from user mode with hidapi (no admin). Idle: no input reports in 3 s.
- **GET_REPORT (input, ID 1) works and is read-only**: returns `01 00 00 00 00 ff 00 ff f7 19 03 00 40 00 20 21`
  = C-Media register-read format (see [chip.md](chip.md)); data at register 0x0000 contains VID/PID.
- Reading other addresses needs SET_REPORT (output) to set the start-address register 0xFF: waiting for the owner's explicit OK.
  Output format (CM6533 §6.4.3): `01 addrH addrL len(<=12) data...`. **Never write register 0x3E** (flash erase).
- 2026-12-15 output-report trials (CM6533 pointer write, CM108 EEPROM read): **no effect**, GET_REPORT is static.
  See log.md. The GET_REPORT bytes are probably a fixed buffer, not a live register window. Writes wait until the chip and its command set are known (see [SAFETY.md](../SAFETY.md)).
- `tools/hid_listen.py` prints input reports passively (use while turning the knobs to see if any knob is digital).

## Raw report descriptor (104 B, read on Linux 2026-12-15: `dumps/linux/hid_report_descriptor.bin`)
- Report 1 IN: bit Vol+ E9, bit Vol- EA, bits PlayPause CD / Next B5 / Prev B6 / Stop B7 / Mute E2, 1 vendor bit,
  8 pad bits, 2 pad bytes, **11 vendor data bytes**; OUT: **15 vendor data bytes**.
- Report 2 IN: hook switch + 7 pad bits.
- **C-Media quirk:** the vendor usage pages are written byte-swapped (`06 ff 01` -> 0x01FF, `06 ff 07` -> 0x07FF,
  meant as 0xFF01/0xFF07). That is why Windows showed pages 0x1FF/0x7FF.

## Behaviour (2026-12-15)
No HID input reports at all during capture/playback start/stop, mic/headphone mute, or volume min/max; GET_REPORT
reply unchanged. On the NT-USB the HID interface is an unused CM6400 stub (no buttons wired).
