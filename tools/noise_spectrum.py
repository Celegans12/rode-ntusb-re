"""Record N s raw 16-bit (WASAPI exclusive, no dither, no Windows resampling) and report noise floor, L/R relation, spectrum."""
import sounddevice as sd, numpy as np, sys
sec=float(sys.argv[1]) if len(sys.argv)>1 else 10; sr=int(sys.argv[2]) if len(sys.argv)>2 else 48000; out=sys.argv[3] if len(sys.argv)>3 else None
sd.default.dither_off=True
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
x=sd.rec(int(sr*sec),samplerate=sr,channels=2,dtype='int16',device=dev,extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait()
if out: np.save(out,x)
x=x[sr//5:].astype(np.float64); L,R=x[:,0],x[:,1]; S=(L+R)/2; D=(L-R)/2
db=lambda v:20*np.log10(np.sqrt(np.mean((v-v.mean())**2))/32768+1e-15)
print(f'L {db(L):.1f}  R {db(R):.1f}  mid {db(S):.1f}  side {db(D):.1f} dBFS  DC L={L.mean():.2f} R={R.mean():.2f}  L==R {np.array_equal(L,R)}')
print('low-3-bit histogram L', np.bincount(x[:,0].astype(int)&7, minlength=8))
w=np.hanning(sr//2)
def psd(v): return np.mean([np.abs(np.fft.rfft((v[i:i+sr//2]-v[i:i+sr//2].mean())*w))**2 for i in range(0,len(v)-sr//2,sr//4)],0)
P,Pd=psd(S),psd(D); f=np.fft.rfftfreq(sr//2,1/sr); ref=10*np.log10(P[(f>1000)&(f<4000)].mean())
for b in (100,1000,5000,10000,15000,18000,19000,20000,21000,22000,23000,23800):
    k=(f>b-150)&(f<b+150)
    if k.any(): print(f'{b:6d} Hz  mid {10*np.log10(P[k].mean())-ref:6.1f} dB   side {10*np.log10(Pd[k].mean())-ref:6.1f} dB')
pk=np.argsort(P*(f>20))[-6:][::-1]; print('tonal peaks (Hz, dB re 1-4k)', [(round(f[i]),round(10*np.log10(P[i])-ref,1)) for i in pk])
