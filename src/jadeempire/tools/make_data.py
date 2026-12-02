# DLL に埋め込むデータを dll\data\ に作る
#   dialog.tlk（訳入り）、fonts\asian.*（日本語）、fonts\euro*.*（欧文フォントに無い記号を足したもの）
import os, sys, struct, glob
sys.path.insert(0, os.path.dirname(__file__))
import build_tlk, tlk, mkfont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.join(os.path.dirname(__file__), '..')
GAME = os.path.join(HERE, '..')
DATA = os.path.join(HERE, 'dll', 'data')
FONT = r'C:\Windows\Fonts\BIZ-UDGothicR.ttc'

def used_chars(path):
    _, T = tlk.read(path)
    cs = set()
    for _, s in T: cs |= set(s.decode('utf-8'))
    return cs

def add_euro(name, chars, size=18, top=3):
    abc = bytearray(open(os.path.join(GAME, 'fonts', name + '.abc'), 'rb').read())
    sbm = bytearray(open(os.path.join(GAME, 'fonts', name + '.sbm'), 'rb').read())
    deflt = abc[0x7f * 8: 0x7f * 8 + 8]   # DEL は「無い字」の印
    need = sorted(c for c in chars if 0x80 <= ord(c) < 0x3000 and abc[ord(c)*8: ord(c)*8+8] == deflt)
    font = ImageFont.truetype(FONT, size, index=1)
    asc, _ = font.getmetrics()
    plane = 4; cell = 0
    for ch in need:
        if plane == 4:
            cell = len(sbm); sbm += bytes(1024); plane = 0
        img = Image.new('L', (32, 32), 0)
        ImageDraw.Draw(img).text((0, top - (asc - size) - 1), ch, font=font, fill=255)
        px = img.load()
        for y in range(32):
            for x in range(32):
                q = min(3, (px[x, y] + 42) // 85)
                if q: sbm[cell + y*32 + x] |= q << (2*plane)
        B = max(1, int(round(font.getlength(ch))))
        abc[ord(ch)*8: ord(ch)*8+8] = struct.pack('<IBbBb', cell, plane, 0, B, 1)
        plane += 1
    os.makedirs(os.path.join(DATA, 'fonts'), exist_ok=True)
    open(os.path.join(DATA, 'fonts', name + '.abc'), 'wb').write(abc)
    open(os.path.join(DATA, 'fonts', name + '.sbm'), 'wb').write(sbm)
    return need

def main():
    os.makedirs(os.path.join(DATA, 'fonts'), exist_ok=True)
    tl = os.path.join(DATA, 'dialog.tlk')
    build_tlk.main(tl)
    cs = used_chars(tl)
    n = mkfont.build(os.path.join(DATA, 'fonts'), extra=''.join(cs), fontfile=FONT, index=1)
    print('asian', n)
    for nm in ('eurogui', 'eurodialog'):
        print(nm, 'added', ''.join(add_euro(nm, cs)))

if __name__ == '__main__':
    main()
