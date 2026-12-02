# Jade Empire の資源（chitin.key/bif、RIM、ERF/MOD）を読む
import struct, os, glob
GAME = r'L:\Games\GOG\TocaRaceDriver3\Jade Empire'

def read_rim(path):
    d = open(path, 'rb').read()
    assert d[:8] == b'RIM V1.0', path
    n, off = struct.unpack('<II', d[12:20])
    res = []
    for i in range(n):
        e = d[off + i*32: off + i*32 + 32]
        name = e[:16].split(b'\0')[0].decode('latin1').lower()
        typ, rid, o, sz = struct.unpack('<IIII', e[16:32])
        res.append((name, typ, d[o:o+sz]))
    return res

def read_erf(path):
    d = open(path, 'rb').read()
    sig = d[:8]
    assert sig[4:] == b'V1.0', (path, sig)
    lc, ls, n, olang, okey, ores = struct.unpack('<IIIIII', d[8:32])
    res = []
    for i in range(n):
        k = d[okey + i*24: okey + i*24 + 24]
        name = k[:16].split(b'\0')[0].decode('latin1').lower()
        rid, typ, _ = struct.unpack('<IHH', k[16:24])
        o, sz = struct.unpack('<II', d[ores + i*8: ores + i*8 + 8])
        res.append((name, typ, d[o:o+sz]))
    return res

def read_key(game=GAME):
    d = open(os.path.join(game, 'chitin.key'), 'rb').read()
    assert d[:8] == b'KEY V1  '
    nb, nk, ofile, okey = struct.unpack('<IIII', d[8:24])
    bifs = []
    for i in range(nb):
        sz, noff, nlen = struct.unpack('<IIH', d[ofile + i*12: ofile + i*12 + 10])
        bifs.append(d[noff:noff+nlen].split(b'\0')[0].decode('latin1').replace('\\', os.sep))
    keys = []
    for i in range(nk):
        k = d[okey + i*22: okey + i*22 + 22]
        name = k[:16].split(b'\0')[0].decode('latin1').lower()
        typ, rid = struct.unpack('<HI', k[16:22])
        keys.append((name, typ, rid >> 20, rid & 0xFFFFF))
    return bifs, keys

def read_bifs(game=GAME):
    bifs, keys = read_key(game)
    cache = {}
    res = []
    for name, typ, bi, idx in keys:
        if bi not in cache:
            p = os.path.join(game, bifs[bi])
            d = open(p, 'rb').read()
            nv, nf, ov = struct.unpack('<III', d[8:20])
            tab = {}
            for j in range(nv):
                rid, o, sz, t = struct.unpack('<IIII', d[ov + j*16: ov + j*16 + 16])
                tab[rid & 0xFFFFF] = (o, sz)
            cache[bi] = (d, tab)
        d, tab = cache[bi]
        if idx in tab:
            o, sz = tab[idx]
            res.append((name, typ, d[o:o+sz], bifs[bi]))
    return res

def all_containers(game=GAME):
    out = []
    for p in sorted(glob.glob(os.path.join(game, 'data', '*.rim'))) + sorted(glob.glob(os.path.join(game, 'data', '*', '*.rim'))):
        out.append(p)
    for p in sorted(glob.glob(os.path.join(game, 'data', '*.mod'))) + sorted(glob.glob(os.path.join(game, 'data', '*', '*.mod'))):
        out.append(p)
    return out

def read_container(p):
    return read_rim(p) if p.lower().endswith('.rim') else read_erf(p)
