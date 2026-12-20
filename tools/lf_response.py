"""Low-frequency end: record 60 s at max gain (and 20 s at original gain) and show uncorrelated (L-R) and mid noise
spectra from 0.5 Hz, plus DC offset, to find a high-pass filter. Restores the original gain."""
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import sounddevice as sd, numpy as np, time, sys
ep=[d for d in AudioUtilities.GetAllDevices() if d.FriendlyName and 'Microphone' in d.FriendlyName and 'NT-USB' in d.FriendlyName and str(d.state).endswith('Active')][0]
iv=ep._dev.Activate(IAudioEndpointVolume._iid_,CLSCTX_ALL,None).QueryInterface(IAudioEndpointVolume); orig=iv.GetMasterVolumeLevel()
sd.default.dither_off=True
dev=[i for i,d in enumerate(sd.query_devices()) if 'NT-USB' in d['name'] and d['max_input_channels'] and 'WASAPI' in sd.query_hostapis(d['hostapi'])['name']][0]
sr=48000
def rec(s):
    x=sd.rec(sr*s,samplerate=sr,channels=2,dtype='int16',device=dev,extra_settings=sd.WasapiSettings(exclusive=True)); sd.wait(); return x[sr:].astype(float)
try:
    iv.SetMasterVolumeLevel(21.0,None); time.sleep(0.3); hi=rec(61)
    iv.SetMasterVolumeLevel(orig,None); time.sleep(0.3); lo=rec(21)
finally:
    iv.SetMasterVolumeLevel(orig,None)
np.save('dumps/lf_hi.npy',hi.astype(np.int16)); print('restored',iv.GetMasterVolumeLevel())
for name,x in (('+21 dB',hi),(f'{orig:+.0f} dB',lo)):
    L,R=x[:,0],x[:,1]; D=(L-R)/2; M=(L+R)/2
    print(f'{name}: DC L {L.mean():+.2f} R {R.mean():+.2f} LSB')
    n=sr*8; w=np.hanning(n); f=np.fft.rfftfreq(n,1/sr)
    def psd(v): return np.mean([np.abs(np.fft.rfft((v[i:i+n]-v[i:i+n].mean())*w))**2 for i in range(0,len(v)-n,n//2)],0)
    Pd,Pm=psd(D),psd(M); ref=10*np.log10(Pd[(f>300)&(f<1000)].mean())
    row=[]
    for fc in (0.5,1,2,3,5,7,10,15,20,30,40,60,80,120,200):
        k=(f>fc*0.85)&(f<fc*1.15)&(np.abs(f-50)>1.5)&(np.abs(f-100)>1.5)
        row.append(f'{fc}:{10*np.log10(Pd[k].mean())-ref:+.1f}')
    print('  side re 300-1k:', ' '.join(row))
    refm=10*np.log10(Pm[(f>300)&(f<1000)].mean())
    print('  mid  re 300-1k:', ' '.join(f'{fc}:{10*np.log10(Pm[(f>fc*0.85)&(f<fc*1.15)&(np.abs(f-50)>1.5)&(np.abs(f-100)>1.5)].mean())-refm:+.1f}' for fc in (0.5,1,2,5,10,20,40,80,200)))
