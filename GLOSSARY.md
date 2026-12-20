# Glossary

| Term | Meaning here |
|---|---|
| **CM6400** | C-Media single-chip USB headset controller: USB 1.1, 16-bit ADC + DAC, PGA, AGC, 5-band EQ, mask-ROM program |
| **24C02** | 256-byte I²C EEPROM next to the CM6400; holds RØDE's register-init script and USB strings |
| **Register-init script** | The EEPROM format: `"CM"`, version, length, then (register, value) pairs the chip applies at power-up |
| **Config6400** | C-Media's Windows tool that reads/writes CM6400 EEPROMs (used in public repair guides; its write path bricks units) |
| **`0D8C:016C`** | USB ID a CM6400 shows when its EEPROM is blank or corrupt |
| **`C3/02`, `C3/04`** | C-Media vendor control requests (bmRequestType 0xC3, bRequest 2 / 4): register read / flash read |
| **UAC1** | USB Audio Class 1.0, the standard the mic implements; handled by `usbaudio.sys` on Windows |
| **IT / OT / FU / SU** | UAC units: input terminal, output terminal, feature unit (volume/mute), selector unit |
| **SET_CUR / GET_MIN/MAX/RES** | UAC class requests to set a control or read its range |
| **PGA** | Programmable-gain amplifier before the ADC; the mic gain control |
| **HID** | Human Interface Device interface; on this mic an unused stub with a vendor data field |
| **GET_REPORT / SET_REPORT** | HID class requests to read / send a report over the control pipe |
| **SOF** | USB start-of-frame, a 1 kHz clock from the host; the CM6400 locks its audio PLL to it |
| **Async / sync endpoint** | UAC endpoint clocking modes; the capture endpoint claims async but is SOF-locked |
| **WASAPI exclusive** | Windows audio mode that hands raw device samples to one app (no mixing, no resampling) |
| **dBFS** | Level relative to digital full scale (0 dBFS = largest 16-bit value) |
| **LSB** | Least significant bit: one step of the 16-bit sample value |
| **Mid / side** | (L+R)/2 and (L−R)/2. With one capsule, side shows only per-channel (uncorrelated) noise |
| **DC blocker** | Very low high-pass filter that removes DC offset; here ≈ 3.8e-5 × fs |
| **Decimation filter** | Digital low-pass that sets the usable band at each sample rate (~0.45 fs here) |
| **usbipd** | usbipd-win: shares a Windows USB device with WSL2 so Linux tools can talk to it |
| **Bind / attach** | usbipd steps: bind (admin) shares the device, `--force` replaces the Windows driver; attach hands it to WSL |
