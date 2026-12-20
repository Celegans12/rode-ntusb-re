"""Parse a USB configuration descriptor (focus: UAC1 + HID)."""
import struct, sys
d = open(sys.argv[1], 'rb').read(); i = 0; cur_if = None
AC = {1:'HEADER',2:'INPUT_TERMINAL',3:'OUTPUT_TERMINAL',4:'MIXER_UNIT',5:'SELECTOR_UNIT',6:'FEATURE_UNIT',7:'PROCESSING_UNIT',8:'EXTENSION_UNIT'}
FU = ['Mute','Volume','Bass','Mid','Treble','GraphicEQ','AGC','Delay','BassBoost','Loudness']
while i < len(d):
    L, T = d[i], d[i+1]; b = d[i:i+L]
    if T == 2: print(f'CONFIG total={struct.unpack_from("<H",b,2)[0]} nIf={b[4]} attr={b[7]:#x} maxPower={b[8]*2}mA')
    elif T == 4: cur_if = (b[5], b[6]); print(f'\nIF {b[2]} alt {b[3]} nEP={b[4]} class={b[5]:#x}/{b[6]:#x}/{b[7]:#x} iIf={b[8]}')
    elif T == 5: print(f'  EP {b[2]:#04x} attr={b[3]:#x} maxPkt={struct.unpack_from("<H",b,4)[0]} interval={b[6]}' + (f' refresh={b[7]} synch={b[8]:#x}' if L>7 else ''))
    elif T == 0x21 and cur_if and cur_if[0] == 3: print(f'  HID bcd={b[3]:x}.{b[2]:02x} country={b[4]} nDesc={b[5]} type={b[6]:#x} reportLen={struct.unpack_from("<H",b,7)[0]}')
    elif T == 0x24 and cur_if == (1,1):
        st = b[2]; name = AC.get(st, st)
        if st == 1: print(f'  AC HEADER bcdADC={b[4]:x}.{b[3]:02x} total={struct.unpack_from("<H",b,5)[0]} inCollection={b[7]} ifs={list(b[8:])}')
        elif st == 2: print(f'  AC IT id={b[3]} type={struct.unpack_from("<H",b,4)[0]:#06x} assocOT={b[6]} ch={b[7]} chcfg={struct.unpack_from("<H",b,8)[0]:#x}')
        elif st == 3: print(f'  AC OT id={b[3]} type={struct.unpack_from("<H",b,4)[0]:#06x} assocIT={b[6]} src={b[7]}')
        elif st == 4:
            n=b[4]; srcs=list(b[5:5+n]); ch=b[5+n]; cs=b[5+n+3:L-1]
            print(f'  AC MIXER id={b[3]} srcs={srcs} outCh={ch} controls={cs.hex()}')
        elif st == 5: n=b[4]; print(f'  AC SELECTOR id={b[3]} srcs={list(b[5:5+n])}')
        elif st == 6:
            cs = b[5]; n = (L-7)//cs; ctl=[]
            for c in range(n):
                v = int.from_bytes(b[6+c*cs:6+(c+1)*cs],'little'); ctl.append([FU[k] for k in range(10) if v>>k&1])
            print(f'  AC FEATURE id={b[3]} src={b[4]} controls(master,ch1..)={ctl}')
        else: print(f'  AC {name} {b.hex()}')
    elif T == 0x24 and cur_if == (1,2):
        st=b[2]
        if st==1: print(f'  AS GENERAL terminalLink={b[3]} delay={b[4]} format={struct.unpack_from("<H",b,5)[0]:#x}')
        elif st==2:
            rates=[int.from_bytes(b[8+3*k:11+3*k],'little') for k in range(b[7])] if b[7] else [int.from_bytes(b[8:11],'little'),int.from_bytes(b[11:14],'little')]
            print(f'  AS FORMAT_I ch={b[4]} subframe={b[5]} bits={b[6]} rates={rates}')
        else: print('  AS', b.hex())
    elif T == 0x25: print(f'  CS_EP attr={b[3]:#x} lockUnits={b[4]} lockDelay={struct.unpack_from("<H",b,5)[0]}')
    else: print('  ?', b.hex())
    i += L
