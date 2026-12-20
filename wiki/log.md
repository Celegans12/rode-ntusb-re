# Log

- 2026-12-15: Project started. Device = original NT-USB, 19F7:0003 rev 1.00, FS USB 1.1, UAC1 + HID, no serial,
  Windows inbox drivers only (usbaudio + HidUsb). Descriptors dumped read-only through the hub IOCTL (`tools/usbdesc.py`).
- 2026-12-15: HID caps read (`tools/hidcaps.py`): consumer keys + telephony hook + vendor page 0xFF07 channel
  (11 B in / 15 B out, report ID 1). Raw report descriptor not readable on Windows (hub IOCTL forces device recipient).
- 2026-12-15: UAC ranges via Windows: mic FU10 -8..+21 dB, headphone FU9 -40..-5 dB, step 1/16 dB.
- 2026-12-15: First capture = digital silence + PortAudio dither: Windows microphone consent is "Deny" for the account.
  (Later found to be wrong: access was on; see the correction below.)
- 2026-12-15: Web research started on the chip (descriptor fingerprint, teardowns, datasheets).
- 2026-12-15: Correction: mic access was ON (checked in Windows Settings); the HKCU ConsentStore `Deny` value was not the effective
  switch. First silent capture still unexplained. Float/WASAPI/MME/exclusive captures all show real signal.
- 2026-12-15: Raw 48 kHz capture (WASAPI exclusive): room -68 dBFS, L-R -99 dBFS (same capsule on both channels), all
  16 bits live, strong 100 Hz hum (+46 dB re 1-4 kHz). See audio.md.
- 2026-12-15: Web research: no public teardown names the chip; descriptor fingerprint + Linux quirk point to C-Media.
- 2026-12-15: **HID GET_REPORT(input, ID 1)** (read-only) returned the CM6533-format register read with VID/PID at
  register 0 → C-Media confirmed. Further reads need one SET_REPORT to register 0xFF; waited for an explicit OK.
- 2026-12-15: (config dump OK'd) Output reports sent, all logged in `dumps/cm_hid_log.txt`:
  `01 00 0a 00` (zero-length addr), `01 00 ff 01 0a` (CM6533: reg 0xFF := 0x0A), `01 00 00 00` (restore),
  `01 80 00 00 80/81` (CM108-style EEPROM read). **None changed the GET_REPORT reply** (always the same 16 B), no
  interrupt reports. So it is NOT CM6533 HID semantics and NOT CM108 EEPROM-read semantics. Risk noted: on CM108-class
  chips `00 ff 01` = GPIO data 0xFF / dir 0x01 (GPIO1 out high); restored with all-zero report. Audio verified fine after.
- 2026-12-15: Stopped blind output-report guessing. Next: usbipd → WSL, read raw HID report descriptor and C-Media vendor
  IN requests C3/02 (register read) and C3/04 (flash read) with `tools/wsl_cmread.py` (refuses any OUT request).
  `usbipd bind` needs admin.
- 2026-12-15: usbipd: bind needed admin (UAC by user), attach failed "used by Windows" → `bind --force` + replug →
  attached to WSL Ubuntu. Dumped lsusb -v, raw HID report descriptor (104 B), C3/02 register space (256 B, mirrored),
  C3/04 flash read = stall. 10 idle snapshots: no live registers. Detached + unbound, mic back on Windows, audio OK.
- 2026-12-15: Verdict: ROM-code C-Media part with config EEPROM (not CM6533). HID vendor pages are byte-swapped in the
  descriptor (0x01FF/0x07FF). Gain ranges found in registers 0x12-0x1D and 0x56-0x5A.
- 2026-12-15: Gain sweep on Linux (force bind + replug; pnputil restart did not clear the stale Windows interfaces).
  Mic gain = regs 0x28/0x29 (`22 - dB`), headphone = 0x24/0x25 (`7 - dB`), mute bits 0x28.6, 0x24/25.6, 0x20/22.7.
  1 dB hardware steps. Originals restored (no register diff), mic back on Windows at +3 dB / -9 dB.
- 2026-12-15: Inference: headphone field goes to code 0 (~+7 dB) while RØDE caps at -5 dB → up to ~12 dB more
  headphone level is possible in principle. Not tested (would need a register write).
- 2026-12-15: Chip identified as **C-Media CM6400** (second web-research round): public NT-USB EEPROM image (Liphip/Rode-Firmware-Fix)
  is a (reg,val) init list; all pairs match our dump. Corrected register map (little-endian limits at 13-16, 57-5A).
- 2026-12-15: Gain law: analog PGA, ~1.44 dB real per reported dB (0→+21 = 30.3 dB median of 15 pairs).
- 2026-12-15: Rates: decimation filter tracks fs (0.45 fs flat); ≤22.05 kHz channels decorrelate at high gain
  (8 kHz +21 dB corr 0.54); no L/R skew. Clock +0.3 ppm vs PC (SOF-locked). Hum = 100.0 Hz dominant, pre-PGA.
  Windows mic gain restored to +3 dB after each test.
- 2026-12-15: CORRECTION: "low rates decorrelate" was a start-up transient (differential offset decaying through the DC
  blocker, slower at low fs). Steady state is coherent at all rates. DC blocker corner ≈3.8e-5·fs; output truncates.
- 2026-12-15: Playback: 7 rates, 16-bit only. HID: silent during all stream/mute/volume events. Windows latency floor
  10 ms exclusive / 22 ms shared.
- 2026-12-15: CM6400X1 datasheet text found (Scribd, v1.1 2012-05-18): ADC hardware step 1.5 dB reported as 1 dB
  (confirms 1.44 measured); AGC + 5-band EQ are EEPROM-enabled; EQ limits rates to 44.1/48 → EQ off on our unit.
  Compared NT-USB / Yeti / Snowball EEPROMs: 5B/5C/5D = string offsets; 04/08/0A/0B/A5 still unknown.
- 2026-12-20: Repo homepage rebuilt in the house style (badges, at-a-glance, diagram, findings/measurements tables,
  roadmap); added FINDINGS.md, SAFETY.md, GLOSSARY.md, tools/README.md; GitHub description and topics set.
- 2026-12-20: Prepared for publication: repo renamed rode-ntusb-re, history squashed to one commit, machine-specific
  instance IDs removed from dumps/hidcaps.json, working-rule file kept out of git.
