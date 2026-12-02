# asian.abc / asian.sbm を作る。32x32 の枠、2 ビット濃淡、1 バイトに 4 字（plane 0..3）
import struct, sys
from PIL import Image, ImageDraw, ImageFont
GAME = r'L:\Games\GOG\TocaRaceDriver3\Jade Empire'
def jis_chars():
    cs = set()
    for hi in range(0x81, 0xF0):
        for lo in range(0x40, 0xFD):
            try:
                c = bytes([hi, lo]).decode('cp932')
            except UnicodeDecodeError:
                continue
            if len(c) == 1 and ord(c) >= 0x3000: cs.add(c)
    return cs
def build(outdir, extra='', fontfile=r'C:\Windows\Fonts\BIZ-UDGothicR.ttc', index=1,
          size=18, top=3, bold=0):
    base_abc = bytearray(open(GAME + r'\fonts\eurogui.abc', 'rb').read())
    base_sbm = bytearray(open(GAME + r'\fonts\eurogui.sbm', 'rb').read())
    chars = sorted(jis_chars() | {c for c in extra if ord(c) >= 0x3000 and ord(c) < 0xFFFF})
    font = ImageFont.truetype(fontfile, size, index=index)
    asc, desc = font.getmetrics()
    sbm = base_sbm
    abc = base_abc
    cell = None; plane = 4
    for ch in chars:
        if plane == 4:
            cell = len(sbm); sbm += bytes(1024); plane = 0
        img = Image.new('L', (32, 32), 0)
        dr = ImageDraw.Draw(img)
        # 全角の箱の上端を top に合わせる: em 上端 = baseline - asc 付近
        dr.text((0, top - (asc - size) - 1), ch, font=font, fill=255,
                stroke_width=bold, stroke_fill=255)
        adv = font.getlength(ch)
        px = img.load()
        for y in range(32):
            for x in range(32):
                v = px[x, y]
                q = (v + 42) // 85
                if q > 3: q = 3
                if q:
                    sbm[cell + y*32 + x] |= q << (2*plane)
        B = max(1, int(round(adv)))
        abc[ord(ch)*8: ord(ch)*8+8] = struct.pack('<IBbBb', cell, plane, 0, B, 1)
        plane += 1
    open(outdir + r'\asian.abc', 'wb').write(abc)
    open(outdir + r'\asian.sbm', 'wb').write(sbm)
    return len(chars), len(sbm)
if __name__ == '__main__':
    import os
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    print(build(out))
