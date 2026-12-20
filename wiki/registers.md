# C-Media register space (read 2026-12-15 from Linux, `C3/02` vendor read)

How: mic attached to WSL with usbipd (force bind, replug), `tools/wsl_cmread.py` and `tools/wsl_regsnap.py`
(both refuse any host-to-device request). Raw: `dumps/linux/reg_C3_02.bin` (64 KB read), `regsnap10.bin`.

- **`C3/02` register read works** (bmRequestType 0xC3 = vendor, IN, recipient "other"; wValue = address, 64 B).
- The space is **256 bytes**, mirrored every 0x100 across the whole 16-bit address range.
- **`C3/04` flash read stalls** → no CM6533-style SPI flash; consistent with a **ROM-code C-Media part + config EEPROM**,
  i.e. the firmware itself is probably not rewritable, only configuration.
- 10 snapshots over 5 s at idle: **no register changed** (no live meters/counters visible at idle).

## Dump
```
00: f7 19 03 00 40 00 20 21 18 00 10 1f e0 31 00 00  ....@. !.....1..
10: 08 00 f8 00 15 00 f8 00 16 00 f6 00 0c 00 e2 36  ...............6
20: 60 20 60 20 10 10 00 00 13 13 18 18 24 24 83 00  ` ` ........$$..
30: 04 00 07 04 00 00 00 08 80 d0 00 20 20 09 00 00  ...........  ...
40: 17 18 08 10 00 24 20 30 00 00 00 ff ff 00 00 ff  .....$ 0........
50: ff 16 77 00 08 00 f8 00 fb 00 d8 4e 5f 00 00 30  ..w........N_..0
60: 00 00 00 00 40 00 00 00 00 00 00 00 00 00 00 00  ....@...........
70: 00 0f 40 40 00 20 20 00 00 00 00 00 00 00 00 00  ..@@.  .........
80: a1 4e 00 73 52 4f 44 45 20 4d 69 63 72 6f 70 68  .N.sRODE Microph
90: 6f 6e 65 11 0a 07 00 00 00 00 00 77 00 00 00 00  one........w....
a0: 18 1a 1b 12 1f 1d 3f 2f 0c 0f e0 cf 91 23 00 67  ......?/.....#.g
b0: c8 91 3d ce e4 db e2 20 7a 92 01 10 3d 48 39 7b  ..=.... z...=H9{
c0: b6 2d e6 04 d9 34 03 02 6c 99 27 fe 56 38 f3 1c  .-...4..l.'.V8..
d0: 5f 4e 09 8e 2f a6 f3 39 aa a4 fe a1 d9 27 0f 50  _N../..9.....'.P
e0: ec 93 00 00 77 77 00 00 00 00 00 00 00 00 00 00  ....ww..........
f0: 01 03 03 0c 9d 5a 49 00 00 00 00 00 00 00 00 ff  .....ZI.........
```

## Live gain / mute registers (measured 2026-12-15, `tools/wsl_gainsweep.py`, `dumps/linux/gainsweep.json`)
Method: standard UAC1 SET_CUR on FU10 (mic) / FU9 (headphone) from Linux, register snapshot after each step,
original values restored (final diff vs start: none).

| Reg | Function | Encoding (1 dB steps) | Measured points |
|---|---|---|---|
| **0x28 / 0x29** | **mic (ADC) gain L / R** | `code = 22 - dB`; bits 5:0 | -8 dB→30, -5→27, 0→22, +3→19 (default), +21→1 |
| 0x28 bit 6 | mic mute (FU10 master) | set = muted | 0x13 → 0x53 |
| **0x24 / 0x25** | **headphone (DAC) volume L / R** | `code = 7 - dB` (i.e. attenuation + 7) | -40 dB→47, -37→44, -9→16 (default), -5→12 |
| 0x24/0x25 bit 6 | headphone mute | set = muted | 0x10 → 0x50 |
| 0x20 / 0x22 bit 7 | headphone mute (second path, maybe DAC L/R enable) | set = muted | 0x60 → 0xE0 |

UAC ranges the device reports (GET_MIN/MAX/RES): FU10 -8..+21 dB, FU9 -40..-5 dB, resolution 1/16 dB in the request
but the hardware moves in **1 dB steps** (the register code changes per whole dB).

### What the encoding implies (inferred; no register write tested)
- **Headphones:** RØDE caps the host range at -5 dB (code 12). The register field goes down to code 0 → **about +7 dB,
  i.e. up to ~12 dB louder headphones** than Windows allows, if the analog stage does not clip. Lever: the volume
  ranges kept in the EEPROM/config (registers 0x56-0x5A hold the -5/-40 dB limits).
- **Mic:** max exposed +21 dB = code 1; code 0 = +22 dB (only +1 dB more). Below -8 dB the 6-bit field continues
  (codes 31..63) → **lower gain for loud sources** should be possible.
- Testing either needs a **register write** (vendor `43/01`, volatile until replug) — not done; needs the owner's explicit OK.

## Map after the CM6400 identification (E = set by the NT-USB EEPROM, D = chip default)
16-bit values are **little-endian** UAC 1/256 dB (earlier rows below used the wrong byte pairing for 0x12-0x1D, 0x56-0x5A).

| Reg | Value | Meaning |
|---|---|---|
| 00-03 | f7 19 03 00 | VID/PID (E) |
| 04, 08, 0A, 0B | 40, 18, 10, 1F | option bits (E); meaning unknown (Snowball: 04=80, 08=38, 0B=17, 0C=5C) |
| 0F/10, 11/12 | +8 dB, -8 dB | unknown pair (D); same pattern at 53/54, 55/56 |
| **13/14** | 0x1500 = +21 dB | **mic max** (E) |
| **15/16** | 0xF800 = -8 dB | **mic min** (E) |
| 17/18, 19/1A | +22, -10 dB | probably analog mixer/monitor range (D) = datasheet "default -10..+22" |
| 1B/1C, 1D/1E | +12, -30 dB | unknown (D) |
| 20/22 bit 7 | | headphone mute (measured) |
| 24/25 | code = 7 - dB, bit 6 mute | headphone DAC L/R (measured) |
| 28/29 | code = 22 - reported dB, bit 6 mute (0x28) | mic ADC gain L/R; **each code = 1.5 dB real** (datasheet + measurement) |
| **57/58** | 0xFB00 = -5 dB | **headphone max** (E) |
| **59/5A** | 0xD800 = -40 dB | **headphone min** (E) |
| 5B, 5C | 4E, 5F | EEPROM offsets of the manufacturer / product strings (E) (5D = serial, absent) |
| 80-95 | | buffer of the last EEPROM string read (inferred) |
| A0-DF | | volatile working RAM (EQ/AGC?); the EEPROM's a5=01 does not stick |
| F0-F6 | 01 03 03 0c 9d 5a 49 | unknown, maybe ROM ID |

## Partial map (first pass, superseded)
| Addr | Bytes | Reading |
|---|---|---|
| 00–03 | `f7 19 03 00` | VID 0x19F7, PID 0x0003 (little endian) |
| 04–07 | `40 00 20 21` | unknown (config flags) |
| 12–1D | `f8 00 15 00 f8 00 16 00 f6 00 0c 00` | gain ranges in UAC 1/256 dB, big-endian bytes: **0xF800 = -8 dB, 0x1500 = +21 dB** = the mic FU10 range Windows shows; further pairs -8/+22, -10/+12 |
| 56–5A | `f8 00 fb 00 d8 ..` | **0xFB00 = -5 dB, 0xD8xx = -40 dB** = headphone FU9 range |
| 80–96 | `a1 4e 00 73 "RODE Microphone" 11 0a 07` | EEPROM/string shadow (manufacturer string, truncated) |
| A0–DF | high-entropy bytes | scratch RAM or a table; unknown |
| F0–F6 | `01 03 03 0c 9d 5a 49` | unknown (maybe chip revision / IDs) |
| FF | `ff` | — |

The HID GET_REPORT reply (`... ff 00 ff f7 19 03 00 40 00 20 21`) contains registers 0x00–0x07 after a short header,
so the HID channel exposes the same space, but its read pointer did not move with the CM6533 or CM108 commands.

## Next
- Compare the map against CM6xxx/CM1xx datasheets that list register tables (CM6206, CM6300, CM119B) to name the part.
- Watch registers while changing Windows gain/mute and while audio streams (still read-only), to find the live
  volume/mute registers.
- Board photo of the chip marking would settle the part number.
