# GFF V3.2 の読み書き（Aurora/Odyssey 系）
import struct

SIMPLE = {0: '<B', 1: '<b', 2: '<H', 3: '<h', 4: '<I', 5: '<i', 8: '<f'}

class Struct(dict):
    def __init__(self, sid=0):
        super().__init__(); self.sid = sid; self.types = {}

def read(d):
    sig = d[:8]
    (so, sc, fo, fc, lo, lc, fdo, fdc, fiio, fiic, lio, lic) = struct.unpack('<12I', d[8:56])
    structs = [struct.unpack('<III', d[so + i*12: so + i*12 + 12]) for i in range(sc)]
    fields = [struct.unpack('<III', d[fo + i*12: fo + i*12 + 12]) for i in range(fc)]
    labels = [d[lo + i*16: lo + i*16 + 16].split(b'\0')[0].decode('latin1') for i in range(lc)]
    fd = d[fdo:fdo] if False else None
    def fidx(i):
        return struct.unpack('<I', d[fiio + i*4: fiio + i*4 + 4])[0]
    def lidx(off):
        n = struct.unpack('<I', d[lio + off: lio + off + 4])[0]
        return [struct.unpack('<I', d[lio + off + 4 + j*4: lio + off + 8 + j*4])[0] for j in range(n)]
    def field(i):
        t, li, v = fields[i]
        lab = labels[li]
        if t in SIMPLE:
            val = struct.unpack(SIMPLE[t], struct.pack('<I', v)[:struct.calcsize(SIMPLE[t])])[0]
        elif t in (6, 7, 9):
            val = struct.unpack({6: '<Q', 7: '<q', 9: '<d'}[t], d[fdo + v: fdo + v + 8])[0]
        elif t == 10:
            n = struct.unpack('<I', d[fdo + v: fdo + v + 4])[0]
            val = d[fdo + v + 4: fdo + v + 4 + n]
        elif t == 11:
            n = d[fdo + v]
            val = d[fdo + v + 1: fdo + v + 1 + n]
        elif t == 12:
            tot, sref, cnt = struct.unpack('<IiI', d[fdo + v: fdo + v + 12])
            p = fdo + v + 12; subs = []
            for _ in range(cnt):
                sid, ln = struct.unpack('<II', d[p:p+8]); subs.append((sid, d[p+8:p+8+ln])); p += 8 + ln
            val = ('LOC', sref, subs)
        elif t == 13:
            n = struct.unpack('<I', d[fdo + v: fdo + v + 4])[0]
            val = d[fdo + v + 4: fdo + v + 4 + n]
        elif t == 14:
            val = st(v)
        elif t == 15:
            val = [st(j) for j in lidx(v)]
        elif t == 16:
            val = struct.unpack('<4f', d[fdo + v: fdo + v + 16])
        elif t == 17:
            val = struct.unpack('<3f', d[fdo + v: fdo + v + 12])
        elif t == 18:
            val = ('STRREF', struct.unpack('<i', d[fdo + v + 4: fdo + v + 8])[0])
        else:
            val = ('RAW', t, v)
        return lab, t, val
    def st(i):
        sid, di, n = structs[i]
        s = Struct(sid)
        if n == 1:
            idxs = [di]
        else:
            idxs = [fidx(di // 4 + j) for j in range(n)]
        for fi in idxs:
            lab, t, val = field(fi)
            s[lab] = val; s.types[lab] = t
        return s
    root = st(0)
    return sig, root

def walk(s, path=''):
    """全ての (path, type, value) を出す"""
    for k, v in s.items():
        t = s.types.get(k)
        p = path + '/' + k
        if t == 14:
            yield from walk(v, p)
        elif t == 15:
            for i, e in enumerate(v):
                yield from walk(e, '%s[%d]' % (p, i))
        else:
            yield p, t, v
