<div align="center">

# RØDE NT-USB: reverse engineering

**What is inside the original RØDE NT-USB, what its "firmware" really is, what the PC can control, and how it measures.**

![chip](https://img.shields.io/badge/chip-C--Media%20CM6400-informational)
![config](https://img.shields.io/badge/config-24C02%20EEPROM%2C%20256%20B-informational)
![usb](https://img.shields.io/badge/USB-1.1%20full%20speed%2C%20UAC1-blue)
![audio](https://img.shields.io/badge/audio-16--bit%2C%208--48%20kHz-blue)
![registers](https://img.shields.io/badge/registers-256%20B%20dumped%2C%20gain%2Fmute%20mapped-brightgreen)
![measurements](https://img.shields.io/badge/measurements-gain%2C%20filters%2C%20clock%2C%20hum%2C%20latency-green)
![writes](https://img.shields.io/badge/EEPROM%20writes-none-lightgrey)

[Findings](FINDINGS.md) · [Wiki](wiki/README.md) · [Chip](wiki/chip.md) · [Registers](wiki/registers.md) · [Audio](wiki/audio.md) · [USB](wiki/usb.md) · [HID](wiki/hid.md) · [Tools](tools/README.md) · [Safety](SAFETY.md) · [Glossary](GLOSSARY.md) · [Log](wiki/log.md)

</div>

---

## At a glance

| | |
|---|---|
| **Microphone** | RØDE NT-USB, original 2014 model. USB `19F7:0003`, bcdDevice 1.00, no serial number |
| **Chip** | **C-Media CM6400** USB headset controller (16-bit ADC + DAC, 5-band EQ, mic AGC) with a **24C02 EEPROM**. Program in mask ROM |
| **"Firmware"** | A 256-byte EEPROM **register-init script**: `"CM"`, version, length, then (register, value) pairs, then the USB strings. RØDE's customisation is 20 pairs |
| **USB** | USB 1.1 full speed, bus powered 100 mA, USB Audio Class 1.0 (capture + headphone playback) and a HID interface. Windows inbox drivers only |
| **Audio** | 16-bit stereo, 8 / 11.025 / 16 / 22.05 / 32 / 44.1 / 48 kHz both ways; one capsule on both channels |
| **Host controls** | Mic gain (reported −8…+21 dB), headphone level (−40…−5 dB), mute on each. The monitor mix knob is analog and invisible to USB |
| **Read from the device** | Descriptors, raw HID report descriptor, the full 256-byte register space (vendor request `C3/02`, from Linux via usbipd), live gain/mute registers |
| **Measured** | Gain law, decimation filters, DC blocker, start-up transient, L/R match, clock accuracy, hum, Windows latency floor |
| **State** | Chip, EEPROM format and register map identified; audio path characterised. **Nothing has been written to the EEPROM.** Open: hum source, a few option bits, louder-headphone test |

## Contents

- [Goals](#goals)
- [The microphone in one picture](#the-microphone-in-one-picture)
- [Headline findings](#headline-findings)
- [Measurements at a glance](#measurements-at-a-glance)
- [What could be improved](#what-could-be-improved)
- [How to read this repo](#how-to-read-this-repo)
- [Reproducing the results](#reproducing-the-results)
- [Roadmap](#roadmap)
- [Safety](#safety)
- [Credits](#credits)

## Goals

1. **Understand the whole device**: chip, configuration storage, USB/UAC/HID interfaces, register map.
2. **Measure the audio path** properly: real gain, filters, noise, clock, latency.
3. **Find what can be improved**: hidden headroom, limits RØDE set in the EEPROM, settings the PC never sees.
4. Do it **without risking the mic**: reads first, every write only with an explicit OK and a way back.

## The microphone in one picture

```mermaid
flowchart LR
  C["Capsule<br/>JFET impedance converter"] --> PRE["Analog front end"]
  PRE -- "mic signal" --> MIX["Mix knob<br/>(analog, zero latency)"]
  PRE --> PGA["CM6400 PGA<br/>1.5 dB real steps<br/>reg 0x28/0x29"]
  PGA --> ADC["16-bit ADC ×2<br/>decimation filter ~0.45 fs<br/>DC blocker ≈3.8e-5·fs"]
  ADC -- "USB 1.1 iso IN, EP 0x82" --> PC["PC<br/>usbaudio.sys / snd-usb-audio"]
  PC -- "iso OUT, EP 0x01" --> DAC["16-bit DAC<br/>reg 0x24/0x25"]
  DAC --> MIX
  MIX --> HP["Headphone jack"]
  E[("24C02 EEPROM<br/>CM · 04 · len · (reg,val)…<br/>strings at 0x4E")] -- "power-up init script" --> REG[("256-byte register space<br/>VID/PID, gain limits, live gain")]
  REG -. "vendor read C3/02" .- PC
```

- **One chip does the digital side.** The CM6400 enumerates, converts both ways and holds all state in a 256-byte register space.
- **The EEPROM only configures it.** At power-up the chip runs the EEPROM's (register, value) list: IDs, strings, the mic and headphone ranges, a few option bytes. The code itself is ROM.
- **Monitoring never touches the chip.** The mix knob blends the pre-converter mic signal with the PC return in analog, which is why the USB descriptors have no mixer unit.

## Headline findings

| Area | Finding | Source |
|---|---|---|
| **Chip** | C-Media **CM6400** + 24C02: a public NT-USB EEPROM image matches our live register dump pair for pair | [chip](wiki/chip.md) |
| **"Firmware"** | Not code: a 256-byte register-init script. The CM6400 program is mask ROM | [chip](wiki/chip.md) |
| **Recovery path** | A blank or corrupt EEPROM makes the mic enumerate as C-Media default `0D8C:016C`; C-Media's Config6400 can rewrite it (also the tool behind every public brick report) | [chip](wiki/chip.md) |
| **Register access** | Vendor request `C3/02` reads all 256 registers (mirrored across 64 KB); `C3/04` flash read stalls (no flash) | [registers](wiki/registers.md) |
| **Live registers** | Mic gain `0x28/0x29` (code = 22 − reported dB, bit 6 mute); headphone `0x24/0x25` (code = 7 − dB); headphone mute also `0x20/0x22` bit 7 | [registers](wiki/registers.md) |
| **Limits** | Mic −8…+21 dB at `0x13–0x16`, headphone −5…−40 dB at `0x57–0x5A`, both set by the EEPROM | [registers](wiki/registers.md) |
| **Gain is mis-reported** | Hardware step is **1.5 dB**, reported as 1 dB (datasheet; measured 1.44 dB). The "29 dB" range is really ~43.5 dB | [audio](wiki/audio.md) |
| **EQ and AGC** | EQ off (it would limit the chip to 44.1/48 kHz; ours runs all 7 rates); AGC probably off (linear steps, no compression) | [chip](wiki/chip.md) |
| **HID** | Media keys, telephony hook and a 15/11-byte vendor channel, all unused: no reports during any event. Vendor usage pages are written byte-swapped (0x01FF/0x07FF) | [hid](wiki/hid.md) |
| **HID register path** | GET_REPORT returns registers in CM6533 format but is static; CM6533 pointer writes and CM108 EEPROM reads have no effect | [hid](wiki/hid.md) |
| **Prior work** | Bricked-unit fixes (Liphip), Blue Yeti/Snowball CM6400 notes, a Linux quirk for this mic (playback minimum = mute) | [chip](wiki/chip.md) |

Everything, subsystem by subsystem, is in **[FINDINGS.md](FINDINGS.md)**.

## Measurements at a glance

All on our unit, Windows 11, WASAPI exclusive (raw 16-bit, no dither) unless noted.

| What | Result | Tool |
|---|---|---|
| Gain law | Analog PGA (no missing codes); 0 → +21 dB reported = **30.3 dB real** (median of 15 pairs) | `gain_law.py` |
| Noise | Room at +3 dB: −68 dBFS; uncorrelated L−R −99 dBFS (16-bit floor); preamp noise dominates above +3 dB | `gain_law.py`, `noise_spectrum.py` |
| Channels | Same capsule on both; no L/R skew (≤ 0.05 samples), level match 0.1 dB | `lr_skew.py` |
| Decimation | Real filter at every rate: flat to ~0.45 fs, −3 dB ~0.47 fs, −8 dB at Nyquist | `rate_filter.py` |
| Low end | DC blocker only, corner ≈ **3.8e-5 × fs** (≈1.8 Hz at 48 kHz): **no rumble filter**; output truncates (−0.5 LSB offset) | `lf_response.py` |
| Start-up | Every stream starts with a decaying L−R offset: settled in ~0.5 s at 48 kHz, ~2.5 s at 8 kHz; first 50 ms peak ≈ −25 dBFS at max gain | `lowrate_decor.py` |
| Clock | 48000.016 Hz, **+0.3 ppm** vs PC: locked to USB SOF despite the "asynchronous" endpoint | `clock_ppm.py` |
| Hum | **100.0 Hz** at −66.8 dBFS, 50 Hz −87, odd harmonics weak; common to both channels, before the PGA | `noise_spectrum.py` |
| Latency (Windows) | WASAPI exclusive floor **10 ms** per direction, shared 22 ms, no xruns; monitoring is analog | — |

## What could be improved

Nothing here has been applied. Each item names the lever and its risk.

| Idea | Lever | Status |
|---|---|---|
| **~12 dB louder headphones** | Headphone register reaches code 0 (~+7 dB) while RØDE caps the host range at −5 dB | Inferred; needs a volatile register write (lost on replug) to test, with the owner's explicit OK |
| Lower mic gain for loud sources | The 6-bit gain field continues below the −8 dB floor | Inferred; same test path |
| Honest gain scale, custom limits, own name or a serial number | Edit the EEPROM pairs at `0x13–0x16`, `0x57–0x5A`, strings at `0x4E` | Format known; EEPROM writes not planned (brick risk; recovery path documented) |
| AGC or EQ on/off | EEPROM option bytes; which bits is still unknown (`04/08/0A/0B/A5`) | Open |
| Cleaner recordings today (no device change) | Record at 44.1/48 kHz, add a high-pass in software, drop the first ~0.5 s, keep gain near +3…+12 dB | Usable now |

## How to read this repo

| Where | What |
|---|---|
| [FINDINGS.md](FINDINGS.md) | One-page summary of every result |
| [wiki/](wiki/README.md) | Working knowledge base: current status, USB, HID, registers, chip, audio, dated log |
| [tools/](tools/README.md) | Read-only probes, Linux register readers, measurement scripts; which ones touch the device and how |
| [SAFETY.md](SAFETY.md) | What we do and never do to the mic |
| [GLOSSARY.md](GLOSSARY.md) | Terms used across the repo |
| `dumps/desc`, `dumps/linux` | Descriptors, HID caps, raw report descriptor, register dumps, sweep results (no device identifiers: the mic has no serial) |

## Reproducing the results

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install pycaw comtypes sounddevice numpy hidapi
.venv\Scripts\python tools\usbdesc.py "\\?\USB#VID_<hub>&PID_<hub>#<instance>#{f18a0e88-c30c-11d0-8815-00a0c906bed8}" <port> dumps\desc
.venv\Scripts\python tools\gain_law.py dumps\gain_law.json      # changes Windows mic gain, restores it
```

The register reads need Linux: share the mic with WSL using [usbipd-win](https://github.com/dorssel/usbipd-win)
(`usbipd bind --force --busid <id>` as admin, replug, `usbipd attach --wsl --busid <id>`), then run
`tools/wsl_cmread.py` (refuses any host-to-device request). `usbipd unbind` hands it back to Windows.
Details and pitfalls: [tools/README.md](tools/README.md).

C-Media datasheets and third-party EEPROM images are not in this repo; the sources are linked in [wiki/chip.md](wiki/chip.md).

## Roadmap

- [x] Enumerate the mic read-only: descriptors, HID caps, Windows view
- [x] Identify the chip family from the HID and descriptor fingerprint
- [x] Read the raw HID report descriptor and the 256-byte register space from Linux
- [x] Find the live gain and mute registers (UAC sweep, originals restored)
- [x] Identify the exact part (CM6400) and the EEPROM format; compare with other CM6400 mics
- [x] Characterise the audio path: gain law, filters, DC blocker, start-up, clock, latency, hum spectrum
- [ ] Hum source (needs a physical test: cover the mic, move it, laptop on battery)
- [ ] Self-noise in a quiet room
- [ ] Meaning of option bytes `04/08/0A/0B/A5`
- [ ] Louder-headphone test with a volatile register write (only with the owner's explicit OK)

## Safety

One mic. Read-only by default; HID output reports, vendor writes and anything that could touch the EEPROM need an explicit OK.
Config6400's write function is never used. Full rules: [SAFETY.md](SAFETY.md).

## Credits

- [Liphip/Rode-Firmware-Fix](https://github.com/Liphip/Rode-Firmware-Fix): the NT-USB EEPROM image and the Config6400 recovery notes that identified the CM6400.
- [qurbat/blue-snowball](https://github.com/qurbat/blue-snowball), [itsjfx/notes](https://github.com/itsjfx/notes/blob/master/docs/blue-yeti/README.md), [Blue Yeti repair on Hackaday.io](https://hackaday.io/project/189215): other CM6400 images and board notes.
- Lars-Peter Clausen: the Linux `snd-usb-audio` quirk for this mic ([commit 0f306cca42fe](https://github.com/torvalds/linux/commit/0f306cca42fe879694fb5e2382748c43dc9e0196)).
- [usbipd-win](https://github.com/dorssel/usbipd-win), [pyusb](https://github.com/pyusb/pyusb), [hidapi](https://github.com/trezor/cython-hidapi), [python-sounddevice](https://github.com/spatialaudio/python-sounddevice), [pycaw](https://github.com/AndreMiras/pycaw).

RØDE and NT-USB are trademarks of RØDE Microphones; C-Media is a trademark of C-Media Electronics. This is independent research on our own device.
