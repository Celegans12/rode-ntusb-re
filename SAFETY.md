# Safety rules

We have one NT-USB. The CM6400 program is ROM, so the only thing that can break is the 24C02 EEPROM; a corrupt EEPROM
makes the mic enumerate as `0D8C:016C` and needs C-Media's Config6400 to recover. Every rule below was followed for all results in
this repo.

## Free (read-only)
- USB descriptors (through the hub IOCTL), HID capabilities, passive HID input reads, HID GET_REPORT.
- Vendor **IN** requests `C3/02` (register read) and `C3/04` (stalls) from Linux. `tools/wsl_cmread.py` and
  `wsl_regsnap.py` refuse any host-to-device request in code.
- Audio capture and playback (silent buffers for playback tests).
- Standard UAC volume/mute through Windows or the allowlisted `wsl_gainsweep.py`; every tool restores the original
  values.

## Only with the owner's explicit OK
| What | Why |
|---|---|
| HID OUTPUT/FEATURE reports on report ID 1 (vendor page) | Register/EEPROM path on C-Media chips; formats are undocumented for the CM6400 |
| Vendor **OUT** requests (`43/xx`) | Register writes; one wrong target can change the chip state |
| Volatile register writes (e.g. headphone headroom test) | Lost on replug, but untested analog stages could clip or be loud: headphones off the ears first |
| usbipd `bind --force` | Swaps Windows' driver for the usbipd stub until `usbipd unbind` (needs admin and a replug) |

## Never
| What | Why |
|---|---|
| Config6400 "FILE → EEPROM" or any EEPROM write | Every public NT-USB / Blue Yeti brick report comes from this path |
| Register `0x3E` writes | On the related CM6533 this triggers a full flash erase |
| A different Windows driver (Zadig/WinUSB) | Changes how Windows talks to the mic; usbipd is the reversible route |
| Windows privacy/security setting changes | The owner's call |

## Good to know
- Before any EEPROM work: read and save the full image first (Config6400 "EEPROM → FILE" is a read), keep the public
  NT-USB image as a second reference.
- Every HID output report ever sent is logged in `dumps/cm_hid_log.txt`; none had any effect.
- `.venv/`, `dl/` (third-party images, datasheets), `work/` and audio captures stay out of git.
