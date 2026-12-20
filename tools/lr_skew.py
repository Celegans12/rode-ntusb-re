"""Measure the time offset between L and R (cross-spectrum phase slope) and coherence at each sample rate."""
import sounddevice as sd, numpy as np, sys
sd.default.dither_off=True
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
for sr in [int(a) for a in sys.argv[1:]] or (48000,16000,8000):
    x=sd.rec(sr*8,samplerate=sr,channels=2,dtype='int16',device=dev,extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait()
    x=x[sr//2:].astype(float); L,R=x[:,0]-x[:,0].mean(),x[:,1]-x[:,1].mean(); n=2048; w=np.hanning(n)
    segs=range(0,len(L)-n,n//2)
    FL=np.array([np.fft.rfft(L[i:i+n]*w) for i in segs]); FR=np.array([np.fft.rfft(R[i:i+n]*w) for i in segs])
    Sxy=(FL*np.conj(FR)).mean(0); coh=np.abs(Sxy)**2/((np.abs(FL)**2).mean(0)*(np.abs(FR)**2).mean(0)); f=np.fft.rfftfreq(n,1/sr)
    k=(coh>0.9)&(f>50)&(f<0.4*sr)
    if k.sum()>5:
        slope=np.polyfit(2*np.pi*f[k],np.unwrap(np.angle(Sxy[k])),1)[0]
        print(f'{sr:6d} Hz: coherent bins {k.sum():4d}, L-R delay {slope*1e6:+8.2f} us = {slope*sr:+.3f} samples, mean coh {coh[k].mean():.3f}, gain L/R {10*np.log10((np.abs(FL)**2).mean(0)[k].sum()/(np.abs(FR)**2).mean(0)[k].sum()):+.2f} dB')
    else: print(sr,'too few coherent bins', k.sum())
