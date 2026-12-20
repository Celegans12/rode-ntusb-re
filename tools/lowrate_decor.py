"""Where does the low-rate L/R decorrelation live? At max gain, per rate: absolute side and mid density (dBFS/Hz) in
bands, coherence, and whether the excess is tonal. Restores the original gain."""
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import sounddevice as sd, numpy as np, time, json
ep=[d for d in AudioUtilities.GetAllDevices() if d.FriendlyName and 'Microphone' in d.FriendlyName and 'NT-USB' in d.FriendlyName and str(d.state).endswith('Active')][0]
iv=ep._dev.Activate(IAudioEndpointVolume._iid_,CLSCTX_ALL,None).QueryInterface(IAudioEndpointVolume); orig=iv.GetMasterVolumeLevel()
sd.default.dither_off=True
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
bands=[(20,100),(100,300),(300,1000),(1000,2000),(2000,3500),(3500,5000),(5000,10000),(10000,15000)]
out={}
try:
    iv.SetMasterVolumeLevel(21.0,None); time.sleep(0.3)
    for sr in (48000,32000,22050,16000,8000):
        x=sd.rec(sr*10,samplerate=sr,channels=2,dtype='int16',device=dev,extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait()
        np.save(f'dumps/decor_{sr}.npy',x); x=x[sr:].astype(float)
        L,R=x[:,0]-x[:,0].mean(),x[:,1]-x[:,1].mean(); n=2048; w=np.hanning(n); U=(w**2).sum(); f=np.fft.rfftfreq(n,1/sr)
        segs=range(0,len(L)-n,n//2)
        FL=np.array([np.fft.rfft(L[i:i+n]*w) for i in segs]); FR=np.array([np.fft.rfft(R[i:i+n]*w) for i in segs])
        PL,PR=(np.abs(FL)**2).mean(0),(np.abs(FR)**2).mean(0); S=(FL*np.conj(FR)).mean(0); coh=np.abs(S)**2/(PL*PR)
        FD=(FL-FR)/2; PD=(np.abs(FD)**2).mean(0); k2=2/(U*sr)/32768**2
        row={}
        for a,b in bands:
            if b>sr/2: continue
            k=(f>=a)&(f<b); row[f'{a}-{b}']=dict(side=round(10*np.log10(PD[k].mean()*k2),1),L=round(10*np.log10(PL[k].mean()*k2),1),R=round(10*np.log10(PR[k].mean()*k2),1),coh=round(float(coh[k].mean()),3))
        # tonal excess in side: top peaks relative to median
        rel=10*np.log10(PD/np.median(PD)); pk=np.argsort(rel*(f>20))[-5:][::-1]
        out[sr]=dict(bands=row,side_peaks=[(round(float(f[i])),round(float(rel[i]),1)) for i in pk])
        print(sr, json.dumps(out[sr]), flush=True)
finally:
    iv.SetMasterVolumeLevel(orig,None); print('restored',iv.GetMasterVolumeLevel())
json.dump({str(k):v for k,v in out.items()},open('dumps/lowrate_decor.json','w'),indent=1)
