# Codec chip

## Verdict (2026-12-15, second research round)
**C-Media CM6400** (single-chip USB headset controller: 16-bit ADC + DAC, 5-band EQ, mic AGC) with a **24C02 EEPROM**.
Confidence: high.
- A public NT-USB EEPROM image (`RODE NT-USB.bin`, 256 B, in https://github.com/Liphip/Rode-Firmware-Fix, commits
  2025-01-23; mirrors a ~2024-02 r/rode repair thread naming the "cm6400 chip" and C-Media's **Config6400** tool) is a
  list of (register, value) pairs. **Every pair matches our live register dump** (checked: 00-04, 08, 0A, 0B, 13-16,
  57-5C). The Blue Snowball iCE (CM6400) image has the same structure (https://github.com/qurbat/blue-snowball, 2023-02).
- Blue Yeti Rev8C uses CM6400 + 24LC02B (hackaday.io/project/189215, 2023-01/02).
- Bricked CM6400 units (blank/corrupt EEPROM) enumerate as the C-Media default **0D8C:016C**; Config6400 can rewrite
  the EEPROM then. That is the **recovery path** if the EEPROM is ever damaged.
- Datasheet: CM6400X1 v1.1 (C-Media download centre, 2020-12-23; mirrors blocked). Snippets: mic ADC -12..+45 dB,
  DAC 0..-40 dB (init -9 dB), analog mixer -30..+32 dB with default report range -10..+22 dB, EEPROM sets VID/PID/
  strings/serial/volume ranges/initial volume/HID disable/EQ/AGC, MCU/EEPROM/GPIO via HID/vendor command, I2C 0x38.

### Datasheet facts (CM6400X1 v1.1, 2012-05-18 and CM6400 rev 1.05, 2012-11-02; Scribd copies, no register map)
- **"The real hardware gain step for ADC is 1.5dB though the reported gain step to the host system is 1.0dB"** →
  matches our measured 1.44 dB/step (21 steps: 31.5 dB stated vs 30.3 dB measured). Reported -8..+21 dB = ~43.5 dB real.
- Hardware mic gain -12..+45 dB. DAC 0..-40 dB. Analog monitor mixer -30..+32 dB.
- AGC (two-channel independent, fixed gain 0-45 dB in 1.5 dB steps, threshold/pre-threshold, attack/hold/release) and
  5-band EQ (100/350/1k/3.5k/13k Hz, ±12 dB, 4 presets or one custom curve, optional Treble/Bass controls) are both
  **enabled by EEPROM**. "Only 48K & 44.1KHz are available when EQ function is enabled" → our unit runs all 7 rates,
  so **EQ is off**. AGC: no direct proof, but the linear 1.5 dB steps and no compression seen → **probably off**.
- "ADC DC offset cancellation high-pass filter" (our measured corner ≈3.8e-5·fs, no control bit documented).
- Clip-detection LED pin (EEPROM-enabled), playback/record mute LED pins; topology Headset/Speaker/Mic by EEPROM.
- Default IDs 0d8c:016f (X1); blank-EEPROM CM6400 units: 0d8c:016c.

### EEPROM images compared (copies in `dl/eeprom/`, not in git)
| Reg | NT-USB | Blue Yeti | Snowball iCE | Meaning |
|---|---|---|---|---|
| 04 | 40 | — | 80 | unknown option |
| 08 | 18 | 38 | 38 | option (NT-USB lacks bit 5) |
| 0A | 10 | — | — | option |
| 0B | 1f | 17 | 17 | option (NT-USB adds bit 3) |
| 0C | — | 5c | 5c | option |
| 13/14 | +21 dB | +14 | +14 | mic max (reported) |
| 15/16 | -8 dB | -8 | -8 | mic min |
| 17-1A | — | +7 / -30 | +7 / -30 | monitor mixer range (Blue mics expose it; NT-USB has no mixer unit) |
| 57-5A | -5 / -40 dB | — | — | headphone max/min |
| 5B/5C/5D | 4e 5f — | 4e 5f 76 | 4e 68 76 | **EEPROM offsets of manufacturer/product/serial strings** |
| A5 | 01 | — | — | unknown |
Candidates for the unknown bits: topology (no mixer on NT-USB), HID disable, AGC/EQ enable, clip LED.

### "Firmware" = 256-byte EEPROM register-init script
```
00: 43 4d            magic "CM"
02: 04               format/version (inferred)
03: 28               length of the pair list (0x28 bytes = 20 pairs)
04: (reg,val) pairs: 00=f7 01=19 02=03 03=00 04=40 08=18 0a=10 0b=1f ff=ff 13=00 14=15 15=00 16=f8
                     57=00 58=fb 59=00 5a=d8 5b=4e 5c=5f a5=01
4e: 22 "RODE Microphones"  18 "RODE NT-USB"   (bLength, then 1 byte per char)
```
The program itself is mask ROM: not changeable. Everything RØDE customised (IDs, names, gain limits, 0x04-0x0B option
bits, 0x5B/0x5C) is in these pairs. **The volume limits come from the EEPROM.**

**Safety:** all public brick reports come from Config6400's write path (FILE → EEPROM). Do not run it in write mode.

## Earlier reasoning (kept for the record)
### First verdict (2026-12-15)
**C-Media USB audio controller (strong evidence); exact part not yet known.** Update: the HID reply turned out to be
static (pointer writes had no effect), so it shows the CM6533 *format* but is not a working register window.

Evidence:
1. **HID GET_REPORT layout matches the C-Media CM6533 datasheet** (v1.6, 2015-10-29, §6.4.2) byte for byte:
   `GET_REPORT input id1` -> `01 00 00 00 00 ff 00 ff f7 19 03 00 40 00 20 21`
   = report ID 1 | HID event bits `00 00` | start address `0x0000` | int flags `ff` | data[0x0000..9]
   `00 ff f7 19 03 00 40 00 20 21`. The data holds **VID 0x19F7 / PID 0x0003** -> the register space at 0 is the
   configuration image (EEPROM/flash-backed), so this channel reaches the config storage.
2. Descriptor fingerprint: same unit numbering as C-Media headset chips (IT1/IT2/OT6/OT7/SU8/FU9/FU10;
   0d8c:000c adds FU13 + mixer 15 for sidetone, which the NT-USB lacks), EP0 16 B, bcdDevice 1.00, HID EP 0x87 16 B,
   the C-Media 7-rate list 8–48 kHz (CM6307A datasheet rev 1.7, 2010).
3. Linux (since 5.18, commit 0f306cca42fe, 2022-03) gives 19f7:0003 `QUIRK_FLAG_MIXER_PLAYBACK_MIN_MUTE`, the flag that
   before only covered C-Media 0d8c:000c and 0d8c:0014.

Candidates:
| Part | Fits | Against |
|---|---|---|
| CM6533 family (8051 + 256 KB SPI flash, firmware-defined topology) | exact GET_REPORT layout, 16 B reports on 0x87 | default topology has a mixer + 24/96; datasheet v1.0 is 2014-07, close to NT-USB launch → needs custom RØDE firmware |
| CM6307A/6317A/6327A (ROM + 24C02 EEPROM) | rates, EP0/HID fields, no-serial behaviour | ADC-only parts (no DAC) — NT-USB has a headphone DAC |
| CM108/CM119 class (ROM + EEPROM, codec inside) | topology, headset HID | fixed CM108 HID descriptor has no 0xFF07 vendor page |

**2026-12-15 update:** vendor `C3/02` register read works (256-byte space, see [registers.md](registers.md)); `C3/04`
flash read stalls → **ROM-code part with config EEPROM, not CM6533**. Remaining candidates: CM6xxx/CM1xx ROM parts with DAC.

**Next distinguishing step (old):** read more of the register space (needs one write to the start-address register 0xFF,
waiting for the owner's explicit OK) or a board photo of the chip marking.

## Analog side (public sources)
- JFET impedance converter + bipolar output buffer like the NT1 (recordinghacks).
- **Zero-latency monitoring is analog**: the mix knob blends the DAW return with the pre-converter mic signal (Sound On
  Sound review, 2015-12). Consistent with no mixer unit in the descriptors.
- ADC/DAC: 16-bit/48 kHz (RØDE manual). Whether inside the C-Media part or separate: unknown.

## Firmware
- RØDE lists no firmware/software for the original NT-USB (help.rode.com, seen via search only); RØDE Central does not
  support it. So nothing official to download.
- If CM6533: firmware is in SPI flash and reprogrammable (vendor requests 43/03 flash write, C3/04 read, 43/05 erase).
  If a ROM part: only the config EEPROM (VID/PID/strings/gain defaults) is changeable.
- **Danger list** (from the CM6533 datasheet): writing CS_SEL=CS2 into register 0x3E makes the firmware **erase the
  whole flash**. Never write 0x3E. No register writes at all without the owner's explicit OK.

## Sources
- CM6533 datasheet v1.6: https://www.silicondevice.com/file.upload/images/Gid1503Pdf_CM6533_Series-Datasheet_v1.6.pdf
- CM6307A datasheet v1.7: https://www.mikrocontroller.net/attachment/128719/CM6307A_Datasheet_v1.7.pdf
- C-Media headset lsusb: https://gist.github.com/matoken/1c1c1217a4af9cdd8be2
- Linux quirk: https://github.com/torvalds/linux/commit/0f306cca42fe879694fb5e2382748c43dc9e0196
- linux-hardware.org (174 PCs, works): https://linux-hardware.org/?id=usb:19f7-0003
- USB-C conversion board (no IC names): https://github.com/CityRunner/rode-nt-usb-c
