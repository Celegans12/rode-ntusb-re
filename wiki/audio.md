# Audio measurements

Tools: `tools/noise_spectrum.py` (WASAPI exclusive, raw int16, no dither), `tools/capture_stats.py`.

## 2026-12-15, room, mic gain +3 dB (Windows), 48 kHz, 10 s
| | value |
|---|---|
| Room level L / R | -68.2 / -68.1 dBFS |
| (L-R)/2 "side" | **-99.2 dBFS** → L and R are the same capsule signal; they differ only by ~1 LSB of independent noise (two ADC paths or a dithered duplicate) |
| DC offset | about -0.55 LSB |
| Low 3 bits | uniform → all 16 bits are live |
| Hum | **strong 100 Hz** (+46 dB re 1–4 kHz band), plus 150/300 Hz. Source not yet known (room, USB supply, ground loop) |
| HF | mid channel falls ~20 dB from 1–4 kHz to 23.8 kHz; side noise flat to 21 kHz, -2 dB at 23.8 kHz |

Earlier first capture (shared mode, int16) was digital silence + PortAudio dither — cause unknown (the Windows privacy
setting was **not** the reason: mic access was confirmed on in Windows Settings; the `Deny` value under HKCU ConsentStore is not the
effective switch).

WDM-KS opened once at 44.1 kHz and then returned "Invalid device" (the pin was probably in use by the shared engine);
use WASAPI exclusive for raw captures.

## Gain law (2026-12-15, `tools/gain_law.py`, `dumps/gain_law.json`)
- Gain is **analog** (PGA before the ADC): no missing codes at any gain (gcd 1, code fill ~1.0); uncorrelated L-R noise
  stays at the 16-bit floor (~-100 dBFS) up to +3 dB, then rises with gain (preamp/PGA noise dominates above +3 dB).
- **The real step is ~1.44 dB per reported "1 dB"** (datasheet: hardware step 1.5 dB, reported as 1 dB): alternating 0 / +21 dB 15 times gave a median **30.3 dB** change
  (not 21). The full reported -8..+21 dB range is really ~42 dB. Windows/UAC under-report the mic gain.
- Practical: Windows gain value ≠ real dB; +3 dB is the point where ADC and preamp noise are equal.

## Sample rates / decimation (`tools/rate_filter.py`, `dumps/rate_filter.json`)
- The ADC really runs every advertised rate (WASAPI exclusive, no Windows SRC): the filter shape scales with fs —
  flat to ~0.45 fs, -3 dB ~0.47 fs, -8 dB at Nyquist (mild aliasing in the top 5 % of each band).
- ~~Rates ≤ 22.05 kHz misbehave at higher gain~~ **CORRECTED 2026-12-15:** not a steady-state fault. It is a
  **start-up transient**: every stream opens with a differential (L-R) offset step (-600..-730 LSB at +21 dB) that
  decays through the digital DC blocker. Settled after ~0.5 s at 48 kHz, ~1.25 s at 16 kHz, ~2.5 s at 8 kHz. The
  first runs used short 4 s takes that included it. After settling all rates are coherent (≥0.98, L/R level match
  0.1-0.2 dB). (`tools/lowrate_decor.py`, `dumps/decor_*.npy`)
- L/R timing: no skew at any rate (|delay| ≤ 0.05 samples), L/R gain match 0.1 dB.

## DC blocker / low end (`tools/lf_response.py`)
- DC offset -0.5 LSB at every gain → DC removed digitally after the PGA; the -0.5 LSB is **truncation** (not rounding)
  in the final 16-bit conversion.
- Single DC-blocking high-pass, corner **≈3.8e-5 × fs** (≈1.8 Hz at 48 kHz, 0.3 Hz at 8 kHz; from the start-up
  decay fits; LF spectrum agrees). **No rumble filter**: desk bumps/HVAC down to ~2 Hz reach the recording.
- Start-up thump: first 50 ms peak ≈ -25 dBFS at max gain, mostly differential.

## Playback path
- Device rates exactly the 7 advertised (88.2/96 kHz refused); 16-bit on the wire (24/32/float in apps = host
  conversion). Silent exclusive playback works at every rate.

## Latency (Windows, `usbaudio.sys` UAC1)
- WASAPI exclusive floor **10 ms** per direction (capture and playback), shared **22 ms**; no xruns at any setting.
  Lower needs another host stack (Linux snd-usb-audio can do ~1-2 ms periods). Monitoring through the mic's
  headphone jack is analog = zero latency regardless.

## Clock (`tools/clock_ppm.py`)
- 48 kHz capture runs at **48000.016 Hz (+0.3 ppm vs PC clock, 89 s)**. The endpoint says "asynchronous" but the
  rate is locked to the USB SOF clock (C-Media PLL adjustment) → no drift vs other devices on the same PC.

## Hum (`dumps/capture_excl_48k.npy`)
| Harmonic | 50 | **100** | 150 | 200 | 250 | 300 |
|---|---|---|---|---|---|---|
| mid dBFS | -87.3 | **-66.8** | -104.6 | -101.8 | -105.0 | -100.1 |
- Exactly 100.0 Hz, mains-locked; odd harmonics weak. In both channels equally (side 45 dB lower) and scales with
  the PGA → enters before the gain stage (capsule/preamp/acoustic). Pattern fits **acoustic transformer/PSU buzz or
  rectifier ripple** better than a USB ground loop (which gives 50 Hz + odd harmonics). Needs a physical test:
  cover/turn the mic, move it away from PSUs/adapters, try a laptop on battery.

## Open
- Hum source: repeat on another USB port / laptop on battery; check if it is acoustic (cover the mic).
- Self-noise: needs a quiet room or the capsule covered; measure at max gain.
- Gain law: step FU10 through its range and compare to the CM EEPROM gain field.
