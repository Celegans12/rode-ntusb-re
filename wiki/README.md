# RØDE NT-USB (original) — reverse-engineering wiki

## Current status (2026-12-15)
- **Chip: C-Media CM6400** + 24C02 EEPROM (public NT-USB EEPROM image matches our register dump pair for pair).
  Program is mask ROM; RØDE's "firmware" is a 256-byte EEPROM register-init script (IDs, strings, gain limits).
  Recovery path for a corrupted EEPROM exists (enumerates as 0D8C:016C, Config6400). See chip.md.
- 256-byte register space dumped; live gain/mute registers found (mic 0x28/29, headphone 0x24/25).
- Measured: analog PGA with **~1.44 dB real per reported dB** (range really ~42 dB); every stream starts with a decaying offset
  (0.5 s at 48 kHz, 2.5 s at 8 kHz; DC blocker = 3.8e-5·fs, no rumble filter); Windows latency floor 10 ms excl.;
  HID is an unused stub; clock locked to USB SOF (+0.3 ppm); 100 Hz hum enters before the PGA (probably acoustic).
- Device never written except: logged HID output trials (no effect) and standard UAC volume/mute (restored).
- EQ off (all 7 rates work; EQ would limit to 44.1/48), AGC probably off. 5B/5C = string offsets.
- Open: hum source (physical test), meaning of option bytes 04/08/0A/0B/A5, headphone headroom test
  (needs a volatile register write and the owner's explicit OK).

## Pages
- [../FINDINGS.md](../FINDINGS.md) — one-page summary of every result · [../SAFETY.md](../SAFETY.md) · [../tools/README.md](../tools/README.md)
- [usb.md](usb.md) — descriptors, audio topology, formats, gain ranges
- [hid.md](hid.md) — HID collections and the vendor 0xFF07 channel
- [audio.md](audio.md) — recordings: noise floor, L/R, hum, spectrum
- [registers.md](registers.md) — 256-byte register dump and partial map
- [chip.md](chip.md) — codec chip identification, internals, firmware
- [log.md](log.md) — dated log

## Tools (`tools/`)
| Tool | Does | Writes to device? |
|---|---|---|
| `usbdesc.py` | descriptor dump via parent hub IOCTL | no |
| `parse_desc.py` | UAC1/HID config descriptor parser | no |
| `hidcaps.py` | HID collections + report caps | no |
| `hid_listen.py` | passive HID input logger | no |
| `endpoints.py` | Windows endpoint volume ranges/levels | no |
| `capture_stats.py` | record + channel/noise analysis | no |
| `cm_regread.py` | HID GET_REPORT + logged output-report trials | **yes (output reports, logged)** |
| `wsl_cmread.py` | Linux: lsusb, report descriptor, C3/02 + C3/04 reads | no (refuses OUT) |
| `wsl_regsnap.py` | Linux: repeated register snapshots | no |
| `wsl_gainsweep.py` | Linux: UAC SET_CUR gain/mute sweep + register diffs, restores originals | only standard UAC volume/mute (allowlisted) |
| `gain_law.py` | mic gain sweep via Windows + noise/missing-code analysis, restores | only Windows volume |
| `rate_filter.py` | decimation filter per sample rate at max gain, restores | only Windows volume |
| `lr_skew.py` | L/R delay and coherence per rate | no |
| `clock_ppm.py` | capture clock vs PC clock | no |
| `lf_response.py` | DC + low-frequency spectrum at two gains, restores | only Windows volume |
| `lowrate_decor.py` | per-rate coherence/levels at max gain, restores | only Windows volume |
| `noise_spectrum.py` | raw WASAPI-exclusive capture + spectrum | no |
