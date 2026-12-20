"""Read-only: Windows view of the NT-USB endpoints (volume range from UAC feature units, current level, mix format)."""
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
import ctypes
for d in AudioUtilities.GetAllDevices():
    if not d.FriendlyName or 'NT-USB' not in d.FriendlyName: continue
    print(d.FriendlyName, d.state)
    try:
        iv = d._dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None).QueryInterface(IAudioEndpointVolume)
        r = iv.GetVolumeRange(); print(f'  range {r[0]:.2f}..{r[1]:.2f} dB step {r[2]:.4f}  steps={iv.GetVolumeStepInfo()}  now {iv.GetMasterVolumeLevel():.2f} dB  mute={iv.GetMute()} ch={iv.GetChannelCount()}')
        print('  per-ch dB', [round(iv.GetChannelVolumeLevel(c),2) for c in range(iv.GetChannelCount())])
    except Exception as e: print('  ', e)
    for k,v in d.properties.items():
        if 'Format' in str(k) or 'f19f064d' in str(k).lower(): print('  ', k, v)
