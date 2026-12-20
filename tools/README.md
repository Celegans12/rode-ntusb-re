# Tools

Python 3, Windows 11 unless marked **WSL**. Windows tools run in the project venv:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install pycaw comtypes sounddevice numpy hidapi
```

WSL tools need `python3-usb` and `usbutils` (`apt install python3-usb usbutils`) and the mic attached with usbipd.

## Device probes (read-only)

| Tool | Does | Touches the device |
|---|---|---|
| `usbdesc.py <hub path> <port> <out>` | Device, config and string descriptors via the parent hub's `IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION` | GET_DESCRIPTOR only |
| `parse_desc.py <config.bin>` | Decodes UAC1 units, AS formats, endpoints and the HID descriptor | no (file) |
| `hidcaps.py <out.json>` | HID collections and report caps (`HidP_*`) | no reports |
| `hid_listen.py [sec]` | Prints HID input reports passively | read only |
| `endpoints.py` | Windows endpoint volume ranges, levels, mute | no |
| `cm_regread.py` | HID GET_REPORT, plus the logged output-report trials (`probe`, `ptr`, `ee` modes) | **sends HID output reports** (needs OK; logs to `dumps/cm_hid_log.txt`) |

## Linux register access (**WSL**)

| Tool | Does | Touches the device |
|---|---|---|
| `wsl_cmread.py [out]` | `lsusb -v`, raw HID report descriptor (sysfs), `C3/02` register dump, `C3/04` probe | IN requests only; refuses OUT in code |
| `wsl_regsnap.py <n> <out>` | n snapshots of the 256 registers, lists any that change | IN only |
| `wsl_gainsweep.py <out.json>` | UAC SET_CUR sweep of FU9/FU10 volume and mute, register diff after each step, restores originals | allowlisted UAC volume/mute only |

### Moving the mic to WSL and back

```powershell
usbipd list                                  # find the busid of 19f7:0003
usbipd bind --force --busid <id>             # admin; then unplug and replug the mic
wsl -d Ubuntu -- sleep 1800                  # keep a WSL distro running (separate window)
usbipd attach --wsl --busid <id>
# ... run the WSL tools ...
usbipd detach --busid <id>
usbipd unbind --busid <id>                   # admin; the mic returns to Windows
```

Pitfalls: plain `bind` fails with "used by Windows" while any app holds the mic; after `bind --force` a
`pnputil /restart-device` is not enough, the mic must be replugged; in Git Bash set `MSYS_NO_PATHCONV=1` before
`wsl ... bash -c` so paths are not rewritten.

## Audio measurements (Windows, WASAPI exclusive)

Tools marked *gain* change the Windows mic level during the run and restore it at the end.

| Tool | Measures |
|---|---|
| `capture_stats.py [sec] [out]` | Quick capture: L==R, noise floor, DC, spectral peaks |
| `noise_spectrum.py [sec] [rate] [out]` | Raw 16-bit capture, mid/side levels, band spectrum, tonal peaks |
| `gain_law.py <out.json>` *gain* | Level, side noise and missing codes at 10 gain steps |
| `rate_filter.py <out.json>` *gain* | Decimation filter shape at every rate (max gain) |
| `lr_skew.py [rates…]` | L/R delay and coherence per rate |
| `lowrate_decor.py` *gain* | Per-rate coherence and levels at max gain, saves raw takes |
| `lf_response.py` *gain* | DC offset and spectrum down to 0.5 Hz at two gains |
| `clock_ppm.py [sec] [rate]` | Capture clock vs the PC clock (ppm) |
