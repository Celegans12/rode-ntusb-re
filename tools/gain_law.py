"""Step the mic gain (Windows endpoint volume = UAC FU10 SET_CUR), record raw 16-bit at each step, and check whether
the gain is analog (ADC noise constant) or digital (noise scales, missing codes). Restores the original gain."""
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import sounddevice as sd, numpy as np, json, sys, time
ep = [d for d in AudioUtilities.GetAllDevices() if d.FriendlyName and 'Microphone' in d.FriendlyName and 'NT-USB' in d.FriendlyName and str(d.state).endswith('Active')][0]
iv = ep._dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None).QueryInterface(IAudioEndpointVolume)
orig = iv.GetMasterVolumeLevel(); print('original', orig)
sd.default.dither_off = True
dev = [i for i, d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
res = []
try:
    for g in (-8, -4, 0, 3, 6, 9, 12, 15, 18, 21):
        iv.SetMasterVolumeLevel(float(g), None); time.sleep(0.3)
        x = sd.rec(48000 * 4, samplerate=48000, channels=2, dtype='int16', device=dev, extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait()
        x = x[9600:].astype(np.int64); L, R = x[:, 0], x[:, 1]
        db = lambda v: 20 * np.log10(np.sqrt(np.mean((v - v.mean()) ** 2)) / 32768 + 1e-15)
        used = len(np.unique(L)); span = L.max() - L.min() + 1
        g_ = int(np.gcd.reduce(np.abs(L - L.min())))
        r = dict(gain=g, L=round(db(L), 2), mid=round(db((L + R) / 2), 2), side=round(db((L - R) / 2), 2),
                 codes_used=used, code_span=int(span), fill=round(used / span, 3), gcd=g_, peak=int(np.abs(x).max()))
        res.append(r); print(r, flush=True)
finally:
    iv.SetMasterVolumeLevel(orig, None); print('restored', iv.GetMasterVolumeLevel())
json.dump(res, open(sys.argv[1], 'w'), indent=1)
