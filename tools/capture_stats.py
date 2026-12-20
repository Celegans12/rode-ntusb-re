"""Record N seconds from the NT-USB (WASAPI shared) and report channel identity, noise floor, DC, used bits, spectrum peaks."""
import sounddevice as sd, numpy as np, sys
dev = [i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
sec = float(sys.argv[1]) if len(sys.argv)>1 else 5
x = sd.rec(int(48000*sec), samplerate=48000, channels=2, dtype='int16', device=dev); sd.wait()
np.save(sys.argv[2] if len(sys.argv)>2 else 'dumps/capture.npy', x)
x = x[4800:].astype(np.int64)
L, R = x[:,0], x[:,1]
print('identical L==R:', np.array_equal(L,R), ' max|L-R|:', np.abs(L-R).max(), ' corr:', np.corrcoef(L,R)[0,1].round(5))
for n,c in (('L',L),('R',R)):
    rms = np.sqrt(np.mean((c-c.mean())**2)); print(f'{n}: DC={c.mean():.2f} rms={rms:.2f} LSB = {20*np.log10(max(rms,1e-9)/32768):.1f} dBFS  peak={np.abs(c).max()}  lsb-parity(odd frac)={np.mean(c&1):.3f}  distinct={len(np.unique(c))}')
f = np.abs(np.fft.rfft((L-L.mean())*np.hanning(len(L)))); fr = np.fft.rfftfreq(len(L),1/48000)
top = np.argsort(f)[-8:][::-1]; print('spectral peaks Hz:', [round(fr[i],1) for i in top])
hi = f[fr>16000].mean()/f[(fr>1000)&(fr<8000)].mean(); print('HF(>16k)/mid ratio:', round(hi,4))
