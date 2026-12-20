# Findings

Everything we know about the original RØDE NT-USB, one subsystem at a time. Labels: **[M]** measured on our unit,
**[S]** stated by a source, **[I]** inferred. Detail and raw data are on the linked wiki pages.

## Identity
- RØDE NT-USB, original 2014 model, USB `19F7:0003`, bcdDevice 1.00, strings "RODE Microphones" / "RODE NT-USB",
  **no serial number** (Windows makes up an instance ID per port). **[M]** → [usb](wiki/usb.md)
- Windows runs it entirely on inbox drivers: `usbccgp`, `usbaudio` (UAC1), `HidUsb`. RØDE ships no driver, no
  software and no firmware for this model; RØDE Central does not support it. **[M][S]** → [chip](wiki/chip.md)

## Chip and "firmware"
- **C-Media CM6400** USB headset controller + **24C02 EEPROM**. A public NT-USB EEPROM image (Liphip/Rode-Firmware-Fix)
  is a list of (register, value) pairs, and every pair matches our live register dump. **[M][S]** → [chip](wiki/chip.md)
- The CM6400 program is **mask ROM**. The EEPROM is a 256-byte **register-init script**:
  `43 4d` ("CM") · `04` (format) · `28` (length of the pair list) · 20 (reg, val) pairs · strings from `0x4E`
  (length byte, then one byte per character). **[S][I]**
- RØDE's pairs: VID/PID, option bytes `04=40 08=18 0A=10 0B=1F`, mic range `13–16`, headphone range `57–5A`,
  string offsets `5B/5C`, `A5=01`. **[S][M]**
- A blank or corrupt EEPROM makes the mic enumerate as **`0D8C:016C`** (C-Media default); C-Media's Config6400 rewrites
  it. Every public brick report comes from Config6400's write path. **[S]**
- Datasheet facts (CM6400X1 v1.1, 2012): mic ADC −12…+45 dB hardware; DAC 0…−40 dB; analog monitor mixer −30…+32 dB;
  AGC and 5-band EQ (100/350/1k/3.5k/13k Hz) both enabled by EEPROM; with EQ on only 44.1/48 kHz work;
  "ADC DC offset cancellation high-pass filter". **[S]**
- EQ is **off** on our unit (all 7 rates work). AGC is **probably off** (linear gain steps, no compression seen). **[I]**

## USB and audio interfaces
- USB 1.1 full speed, EP0 16 bytes, bus powered 100 mA, 4 interfaces. **[M]** → [usb](wiki/usb.md)
- UAC 1.0 topology: `IT1 USB → FU9 (mute, vol L/R) → OT6 speaker` and `IT2 mic → FU10 (mute, vol L/R) → SU8 → OT7 USB`.
  **No mixer unit**: the monitor mix is analog. **[M]**
- Playback EP `0x01` iso synchronous, capture EP `0x82` iso asynchronous, both 200 B, PCM 16-bit stereo,
  8 / 11.025 / 16 / 22.05 / 32 / 44.1 / 48 kHz. 88.2/96 kHz refused; no 24-bit on the wire. **[M]**
- Host ranges: mic −8…+21 dB, headphone −40…−5 dB, reported in 1/256 dB. **[M]**

## HID
- IF3, interrupt IN `0x87`, 16-byte reports. Report 1: Vol+/Vol−/Play/Next/Prev/Stop/Mute bits + an 11-byte vendor IN
  and 15-byte vendor OUT field; report 2: telephony hook switch. **[M]** → [hid](wiki/hid.md)
- Vendor usage pages are written **byte-swapped** in the descriptor (`06 ff 01` → 0x01FF, `06 ff 07` → 0x07FF). **[M]**
- **Unused on the NT-USB**: no input reports during capture/playback start/stop, mute or volume changes. **[M]**
- HID GET_REPORT returns register data in the CM6533 layout, but it is a static snapshot: CM6533 pointer writes and
  CM108-style EEPROM reads had no effect (all sent packets logged). **[M]**

## Registers
- Vendor request `C3/02` (IN, wValue = address, 64 B) reads a **256-byte register space**, mirrored every 0x100.
  `C3/04` (flash read on CM6533) stalls. **[M]** → [registers](wiki/registers.md)
- Live controls, found with a UAC sweep from Linux (originals restored, no residual diff): **[M]**

  | Reg | Function | Encoding |
  |---|---|---|
  | `0x28 / 0x29` | mic gain L / R | code = 22 − reported dB; bit 6 of `0x28` = mute |
  | `0x24 / 0x25` | headphone L / R | code = 7 − dB; bit 6 = mute |
  | `0x20 / 0x22` bit 7 | headphone mute (second path) | set = muted |
- Limits (little-endian, 1/256 dB): mic max `13/14` = +21, min `15/16` = −8; headphone max `57/58` = −5,
  min `59/5A` = −40. **[M][S]**
- `80–95` buffers the last EEPROM string read; `A0–DF` look like volatile working RAM; `F0–F6` unknown. **[I]**
- Nothing changes at idle (10 snapshots over 5 s). **[M]**

## Audio path
- **Gain is analog** (PGA before the ADC, no missing codes). Each reported "1 dB" is **1.5 dB** in hardware
  (datasheet) / **1.44 dB** measured: 0 → +21 dB reported = 30.3 dB real. **[M][S]** → [audio](wiki/audio.md)
- Same capsule on both channels; uncorrelated L−R noise at the 16-bit floor (−99 dBFS) up to +3 dB, then preamp noise
  takes over. No L/R skew, level match 0.1 dB. **[M]**
- Decimation filter tracks every rate: flat to ~0.45 fs, −3 dB ~0.47 fs, −8 dB at Nyquist. **[M]**
- DC blocker corner ≈ **3.8e-5 × fs** (≈1.8 Hz at 48 kHz, 0.3 Hz at 8 kHz). No rumble filter. Output is truncated to
  16 bits (constant −0.5 LSB offset). **[M]**
- **Start-up transient**: each stream begins with an L−R offset step that decays through the DC blocker (settled after
  ~0.5 s at 48 kHz, ~2.5 s at 8 kHz). An earlier "low rates decorrelate" result was this transient. **[M]**
- Capture clock **+0.3 ppm** against the PC: locked to the USB frame clock although the endpoint says asynchronous. **[M]**
- Hum: **100.0 Hz** at −66.8 dBFS (50 Hz −87 dBFS, odd harmonics ≤ −100), equal in both channels, before the PGA.
  Pattern fits transformer/PSU buzz or rectifier ripple more than a USB ground loop. Source not yet tested. **[M][I]**
- Windows latency floor: WASAPI exclusive 10 ms per direction, shared 22 ms (limit of `usbaudio.sys`). **[M]**

## Linux
- Mainline `snd-usb-audio` has `QUIRK_FLAG_MIXER_PLAYBACK_MIN_MUTE` for `19f7:0003` (since 5.18). **[S]**
- Under WSL2 (usbipd) the mic binds to `snd-usb-audio`; our tools detach it for vendor reads and reattach it. **[M]**

## Open
- Hum source (physical test), self-noise in a quiet room.
- Meaning of option bytes `04/08/0A/0B/A5` (candidates: no-mixer topology, AGC/EQ enable, HID disable, clip LED).
- Louder headphones / lower mic gain through a volatile register write (needs the owner's explicit OK).
