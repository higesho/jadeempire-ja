import pefile, capstone, struct, re, sys
EXE = r'L:\Games\GOG\TocaRaceDriver3\Jade Empire\JadeEmpire.exe'
pe = pefile.PE(EXE, fast_load=True)
data = open(EXE, 'rb').read()
IB = pe.OPTIONAL_HEADER.ImageBase
def off2va(o):
    for s in pe.sections:
        if s.PointerToRawData <= o < s.PointerToRawData + s.SizeOfRawData:
            return IB + s.VirtualAddress + o - s.PointerToRawData
def va2off(v):
    r = v - IB
    for s in pe.sections:
        if s.VirtualAddress <= r < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + r - s.VirtualAddress
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
text = pe.sections[0]
TS, TE = text.PointerToRawData, text.PointerToRawData + text.SizeOfRawData
def dis(va, n=40):
    o = va2off(va)
    out = []
    for i in md.disasm(data[o:o + n * 8], va):
        out.append('%08x  %-8s %s' % (i.address, i.mnemonic, i.op_str))
        if len(out) >= n: break
    return '\n'.join(out)
def xrefs(va):
    pat = struct.pack('<I', va)
    res = []
    for m in re.finditer(re.escape(pat), data[TS:TE]):
        res.append(off2va(TS + m.start()))
    return res
def calls_to(va):
    res = []
    for m in re.finditer(b'\xe8', data[TS:TE]):
        o = TS + m.start()
        rel = struct.unpack('<i', data[o+1:o+5])[0]
        src = off2va(o)
        if src + 5 + rel == va: res.append(src)
    return res
def findstr(s):
    return [off2va(m.start()) for m in re.finditer(re.escape(s), data)]
def funcstart(va):
    # walk back to find int3 padding / typical prologue
    o = va2off(va)
    while o > TS:
        if data[o-1] in (0xcc, 0x90, 0xc3) and data[o] in (0x55, 0x83, 0x81, 0x56, 0x53, 0x57, 0x6a, 0x8b, 0x64, 0xa1, 0x51):
            if data[o-1] != 0xc3 or data[o-2] in (0xcc,): return off2va(o)
            return off2va(o)
        o -= 1
if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'str':
        for v in findstr(sys.argv[2].encode()):
            print(hex(v), [hex(x) for x in xrefs(v)])
    elif cmd == 'dis':
        print(dis(int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40))
    elif cmd == 'x':
        print([hex(x) for x in xrefs(int(sys.argv[2], 16))])
    elif cmd == 'c':
        print([hex(x) for x in calls_to(int(sys.argv[2], 16))])
