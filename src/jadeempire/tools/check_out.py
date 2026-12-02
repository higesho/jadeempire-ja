# 束の訳の検査: python check_out.py B001 [B002 ...]
import os, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'translation')

TOK = re.compile(r'<[A-Za-z/][^>]*>|%[dsi%]')

def check(name):
    src = {}
    order = []
    for l in open(os.path.join(TR, 'chunks', name + '.tsv'), encoding='utf-8'):
        l = l.rstrip('\n')
        if not l or l.startswith('#'): continue
        a = l.split('\t', 2)
        src[a[0]] = a[2]; order.append(a[0])
    p = os.path.join(TR, 'out', name + '.tsv')
    if not os.path.exists(p):
        print(name, 'NO OUTPUT'); return False
    out = {}; bad = []
    for n, l in enumerate(open(p, encoding='utf-8'), 1):
        l = l.rstrip('\r\n')
        if not l: continue
        a = l.split('\t')
        if len(a) != 2 or not a[0].isdigit():
            bad.append('行%d: 書式が違う（番号<TAB>訳 でない）: %s' % (n, l[:60])); continue
        if a[0] not in src:
            bad.append('行%d: 入力にない番号 %s' % (n, a[0])); continue
        if a[0] in out:
            bad.append('番号 %s が二度ある' % a[0])
        out[a[0]] = a[1]
    miss = [k for k in order if k not in out]
    for k in miss: bad.append('番号 %s の訳がない' % k)
    for k, v in out.items():
        e = src[k]
        if sorted(TOK.findall(e)) != sorted(TOK.findall(v)):
            bad.append('番号 %s: <…> や %%d の数・つづりが原文と違う 原文=%s 訳=%s' % (k, TOK.findall(e), TOK.findall(v)))
        if e.count('\\n') != v.count('\\n') and e.count('\\n') > 0:
            bad.append('番号 %s: \\n の数が原文(%d)と違う(%d)' % (k, e.count('\\n'), v.count('\\n')))
        if re.search(r'[A-Za-z]{4,}', v) and not re.search(r'[぀-ヿ一-鿿]', v) and re.search(r'[a-z]{3,} [a-z]{3,}', e):
            bad.append('番号 %s: 訳が英語のまま' % k)
    for b in bad[:200]: print(name, b)
    if not bad: print(name, 'OK', len(out))
    return not bad

if __name__ == '__main__':
    ok = all([check(n) for n in sys.argv[1:]])
    sys.exit(0 if ok else 1)
