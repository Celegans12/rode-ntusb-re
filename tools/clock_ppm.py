"""Measure the capture sample clock vs the PC clock (async IN endpoint): fit frames received vs QPC time."""
import sounddevice as sd, numpy as np, time, sys
sec=float(sys.argv[1]) if len(sys.argv)>1 else 90; sr=int(sys.argv[2]) if len(sys.argv)>2 else 48000
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
pts=[]; tot=[0]
def cb(indata, frames, t, status):
    tot[0]+=frames; pts.append((time.perf_counter(), tot[0]))
with sd.InputStream(samplerate=sr, channels=2, dtype='int16', device=dev, callback=cb, blocksize=0, extra_settings=sd.WasapiSettings(exclusive=True)):
    time.sleep(sec)
a=np.array(pts[50:]); t=a[:,0]-a[0,0]; n=a[:,1]-a[0,1]
k=np.polyfit(t,n,1)[0]; res=n-np.polyval(np.polyfit(t,n,1),t)
# lower envelope fit is more robust to scheduling delay: use per-second minima of (n - sr*t)
print(f'{sr} Hz nominal: measured {k:.3f} Hz = {(k/sr-1)*1e6:+.1f} ppm vs PC clock over {t[-1]:.0f} s; callbacks {len(a)}, residual rms {res.std():.1f} frames')
