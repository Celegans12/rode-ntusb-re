"""Read-only: list HID collections of VID 19F7 and their report caps (HidP_*), no reports sent."""
import ctypes, ctypes.wintypes as wt, uuid, struct, json, sys
hid = ctypes.WinDLL('hid'); sa = ctypes.WinDLL('setupapi'); k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateFileW.restype = wt.HANDLE
class GUID(ctypes.Structure): _fields_=[('a',ctypes.c_ulong),('b',ctypes.c_ushort),('c',ctypes.c_ushort),('d',ctypes.c_ubyte*8)]
g = GUID(); hid.HidD_GetHidGuid(ctypes.byref(g))
sa.SetupDiGetClassDevsW.restype = ctypes.c_void_p
hdev = sa.SetupDiGetClassDevsW(ctypes.byref(g), None, None, 0x12)
class IFD(ctypes.Structure): _fields_=[('cb',wt.DWORD),('g',GUID),('f',wt.DWORD),('r',ctypes.c_void_p)]
class CAPS(ctypes.Structure): _fields_=[('Usage',ctypes.c_ushort),('UsagePage',ctypes.c_ushort),('InLen',ctypes.c_ushort),('OutLen',ctypes.c_ushort),('FeatLen',ctypes.c_ushort),('res',ctypes.c_ushort*17),('nLinkColl',ctypes.c_ushort),('nInBtn',ctypes.c_ushort),('nInVal',ctypes.c_ushort),('nInData',ctypes.c_ushort),('nOutBtn',ctypes.c_ushort),('nOutVal',ctypes.c_ushort),('nOutData',ctypes.c_ushort),('nFBtn',ctypes.c_ushort),('nFVal',ctypes.c_ushort),('nFData',ctypes.c_ushort)]
class BCAP(ctypes.Structure): _fields_=[('UsagePage',ctypes.c_ushort),('ReportID',ctypes.c_ubyte),('IsAlias',ctypes.c_ubyte),('BitField',ctypes.c_ushort),('LinkCollection',ctypes.c_ushort),('LinkUsage',ctypes.c_ushort),('LinkUsagePage',ctypes.c_ushort),('IsRange',ctypes.c_ubyte),('IsStringRange',ctypes.c_ubyte),('IsDesignatorRange',ctypes.c_ubyte),('IsAbsolute',ctypes.c_ubyte),('ReportCount',ctypes.c_ushort),('Reserved2',ctypes.c_ushort),('Reserved',ctypes.c_ulong*9),('UsageMin',ctypes.c_ushort),('UsageMax',ctypes.c_ushort),('sMin',ctypes.c_ushort),('sMax',ctypes.c_ushort),('dMin',ctypes.c_ushort),('dMax',ctypes.c_ushort),('diMin',ctypes.c_ushort),('diMax',ctypes.c_ushort)]
class VCAP(ctypes.Structure): _fields_=[('UsagePage',ctypes.c_ushort),('ReportID',ctypes.c_ubyte),('IsAlias',ctypes.c_ubyte),('BitField',ctypes.c_ushort),('LinkCollection',ctypes.c_ushort),('LinkUsage',ctypes.c_ushort),('LinkUsagePage',ctypes.c_ushort),('IsRange',ctypes.c_ubyte),('IsStringRange',ctypes.c_ubyte),('IsDesignatorRange',ctypes.c_ubyte),('IsAbsolute',ctypes.c_ubyte),('HasNull',ctypes.c_ubyte),('Reserved',ctypes.c_ubyte),('BitSize',ctypes.c_ushort),('ReportCount',ctypes.c_ushort),('Reserved2',ctypes.c_ushort*5),('UnitsExp',ctypes.c_ulong),('Units',ctypes.c_ulong),('LogicalMin',ctypes.c_long),('LogicalMax',ctypes.c_long),('PhysicalMin',ctypes.c_long),('PhysicalMax',ctypes.c_long),('UsageMin',ctypes.c_ushort),('UsageMax',ctypes.c_ushort),('sMin',ctypes.c_ushort),('sMax',ctypes.c_ushort),('dMin',ctypes.c_ushort),('dMax',ctypes.c_ushort),('diMin',ctypes.c_ushort),('diMax',ctypes.c_ushort)]
out=[]; i=0
while True:
    ifd = IFD(); ifd.cb = ctypes.sizeof(IFD)
    if not sa.SetupDiEnumDeviceInterfaces(ctypes.c_void_p(hdev), None, ctypes.byref(g), i, ctypes.byref(ifd)): break
    i += 1; need = wt.DWORD()
    sa.SetupDiGetDeviceInterfaceDetailW(ctypes.c_void_p(hdev), ctypes.byref(ifd), None, 0, ctypes.byref(need), None)
    buf = ctypes.create_string_buffer(need.value); struct.pack_into('<I', buf, 0, 8)
    sa.SetupDiGetDeviceInterfaceDetailW(ctypes.c_void_p(hdev), ctypes.byref(ifd), buf, need, None, None)
    path = ctypes.wstring_at(ctypes.addressof(buf)+4)
    if 'vid_19f7' not in path.lower(): continue
    h = k32.CreateFileW(path, 0, 3, None, 3, 0, None)  # access 0: query only
    pp = ctypes.c_void_p(); hid.HidD_GetPreparsedData(ctypes.c_void_p(h), ctypes.byref(pp))
    c = CAPS(); hid.HidP_GetCaps(pp, ctypes.byref(c))
    e = {'path': path, 'usagePage': hex(c.UsagePage), 'usage': hex(c.Usage), 'inLen': c.InLen, 'outLen': c.OutLen, 'featLen': c.FeatLen, 'items': []}
    for rt, nb, nv in ((0, c.nInBtn, c.nInVal), (1, c.nOutBtn, c.nOutVal), (2, c.nFBtn, c.nFVal)):
        if nb:
            arr=(BCAP*nb)(); n=ctypes.c_ushort(nb); hid.HidP_GetButtonCaps(rt, arr, ctypes.byref(n), pp)
            for b in arr[:n.value]: e['items'].append({'rt':['in','out','feat'][rt],'kind':'btn','page':hex(b.UsagePage),'rid':b.ReportID,'usage':(hex(b.UsageMin),hex(b.UsageMax)) if b.IsRange else hex(b.UsageMin),'abs':b.IsAbsolute})
        if nv:
            arr=(VCAP*nv)(); n=ctypes.c_ushort(nv); hid.HidP_GetValueCaps(rt, arr, ctypes.byref(n), pp)
            for v in arr[:n.value]: e['items'].append({'rt':['in','out','feat'][rt],'kind':'val','page':hex(v.UsagePage),'rid':v.ReportID,'usage':(hex(v.UsageMin),hex(v.UsageMax)) if v.IsRange else hex(v.UsageMin),'bits':v.BitSize,'count':v.ReportCount,'lmin':v.LogicalMin,'lmax':v.LogicalMax})
    hid.HidD_FreePreparsedData(pp); k32.CloseHandle(wt.HANDLE(h)); out.append(e)
json.dump(out, open(sys.argv[1],'w'), indent=1); print(json.dumps(out, indent=1))
