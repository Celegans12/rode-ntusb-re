# USB interface (measured 2026-12-15)

Raw: `dumps/desc/device.bin`, `config.bin`, `strings.json`; parser `tools/parse_desc.py`.

## Device
`12 01 1001 00 00 00 10 f719 0300 0001 01 02 00 01`: USB 1.1 (full speed), class from interfaces, EP0 16 bytes,
VID 0x19F7 (RØDE), PID 0x0003, bcdDevice 1.00, strings "RODE Microphones" / "RODE NT-USB", **no serial number**
(Windows makes up an instance ID per port). No device qualifier, no MS OS 0xEE descriptor. Bus powered, 100 mA.

## Audio topology (UAC 1.0)
```
IT1 USB streaming (2ch) -> FU9 [master mute, vol L/R] -> OT6 Speaker (headphone jack)
IT2 Microphone   (2ch) -> FU10 [master mute, vol L/R] -> SU8 (1 input) -> OT7 USB streaming
```
- No mixer unit: the "mix" knob (mic vs PC in the headphones) is not exposed over USB -> analog or chip-internal.
- IF1 alt1 playback: EP 0x01 iso **synchronous**, 200 B max (48 kHz * 2ch * 2B = 192 B/ms + 1 spare frame).
- IF2 alt1 capture: EP 0x82 iso **asynchronous**, 200 B max.
- Both: PCM 16-bit stereo, rates 8000/11025/16000/22050/32000/44100/48000, sample-rate control on the endpoint.
  **No 24-bit mode** in the descriptors.
- Windows view: mic gain -8..+21 dB, headphone -40..-5 dB, step 0.0625 dB (UAC 1/256 dB units, rounded by Windows).

## HID (IF3, EP 0x87 interrupt IN, 16 B, 2 ms; report descriptor 104 B)
See [hid.md](hid.md).
