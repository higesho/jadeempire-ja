import struct
def read(fn):
    d = open(fn, 'rb').read()
    assert d[:8] == b'TLK V4.0'
    lang, n, eoff, soff = struct.unpack('<IIII', d[8:24])
    ents = []
    for i in range(n):
        snd, off, ln = struct.unpack('<IIH', d[eoff + i*10: eoff + i*10 + 10])
        ents.append([snd, d[off:off+ln]])
    return lang, ents
def write(fn, lang, ents):
    n = len(ents)
    eoff = 0x20; soff = eoff + n*10
    hdr = b'TLK V4.0' + struct.pack('<IIII', lang, n, eoff, soff) + b'\0'*8
    tab = bytearray(); body = bytearray()
    cache = {}
    for snd, s in ents:
        if s in cache and s:
            off = cache[s]
        else:
            off = soff + len(body); body += s
            if s: cache[s] = off
        tab += struct.pack('<IIH', snd, off, len(s))
    open(fn, 'wb').write(hdr + bytes(tab) + bytes(body))
