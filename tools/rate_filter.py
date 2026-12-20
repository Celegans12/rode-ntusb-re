"""At max mic gain (amplifier noise >> 16-bit floor), record each supported rate (WASAPI exclusive) and show the
uncorrelated-noise (L-R) spectrum shape vs fraction of fs -> reveals the anti-alias/decimation filter per rate.
Restores the original gain."""
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import sounddevice as sd, numpy as np, json, sys, time
ep=[d for d in AudioUtilities.GetAllDevices() if d.FriendlyName and 'Microphone' in d.FriendlyName and 'NT-USB' in d.FriendlyName and str(d.state).endswith('Active')][0]
iv=ep._dev.Activate(IAudioEndpointVolume._iid_,CLSCTX_ALL,None).QueryInterface(IAudioEndpointVolume); orig=iv.GetMasterVolumeLevel()
sd.default.dither_off=True
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
fr=(0.1,0.2,0.3,0.4,0.42,0.44,0.45,0.46,0.47,0.48,0.49,0.5); res={}
try:
    iv.SetMasterVolumeLevel(21.0,None); time.sleep(0.3)
    for sr in (48000,44100,32000,22050,16000,11025,8000):
        try:
            x=sd.rec(sr*6,samplerate=sr,channels=2,dtype='int16',device=dev,extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait()
        except Exception as e: print(sr,'ERR',e); continue
        x=x[sr//2:].astype(float); D=(x[:,0]-x[:,1])/2; n=4096; w=np.hanning(n)
        P=np.mean([np.abs(np.fft.rfft((D[i:i+n]-D[i:i+n].mean())*w))**2 for i in range(0,len(D)-n,n//2)],0); f=np.fft.rfftfreq(n,1/sr)
        ref=P[(f>0.05*sr)&(f<0.15*sr)].mean(); row={}
        for q in fr:
            k=np.argmin(np.abs(f-q*sr)); row[q]=round(10*np.log10(P[max(k-3,0):k+3].mean()/ref),1)
        dens=10*np.log10(ref/ (n*0.375) *2/ sr)-20*np.log10(32768)   # approx dBFS/Hz
        res[sr]=dict(shape=row, side_dBFS=round(20*np.log10(np.std(D)/32768),1), density_dBFS_Hz=round(float(dens),1))
        print(sr, res[sr], flush=True)
finally:
    iv.SetMasterVolumeLevel(orig,None); print('restored', iv.GetMasterVolumeLevel())
json.dump({str(k):v for k,v in res.items()},open(sys.argv[1],'w'),indent=1)
