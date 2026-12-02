# 用語集（用語集_基本.tsv ＋ terms/*.out.tsv → 用語集.tsv）を作り、束ごとに出てくる語だけを B###.gloss.tsv に書く
import os, re, glob, sys
HERE = os.path.join(os.path.dirname(__file__), '..', 'translation')

def load_tsv(p):
    d = {}
    if not os.path.exists(p): return d
    for l in open(p, encoding='utf-8'):
        l = l.rstrip('\n')
        if not l or l.startswith('#'): continue
        p2 = l.split('\t')
        if len(p2) >= 2 and p2[1]:
            d.setdefault(p2[0], p2[1])
    return d

def build():
    base = load_tsv(os.path.join(HERE, '用語集_基本.tsv'))
    g = dict(base)
    for p in sorted(glob.glob(os.path.join(HERE, 'terms', '*.out.tsv'))):
        for k, v in load_tsv(p).items():
            if k not in g: g[k] = v
    fix = load_tsv(os.path.join(HERE, '用語集_直し.tsv'))
    g.update(fix)
    with open(os.path.join(HERE, '用語集.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# 用語集（英語<TAB>訳）。必ずこの訳を使う\n')
        for k in sorted(g, key=lambda x: (-len(x), x)):
            f.write('%s\t%s\n' % (k, g[k]))
    return g

def per_chunk(g):
    # 固有名詞らしい語（大文字で始まる・2 文字以上）だけを照合に使う
    # 本文に小文字でも出てくる一語（Help, Well など普通の英単語）は外す
    lower = set()
    for p in glob.glob(os.path.join(HERE, 'chunks', 'B*.tsv')):
        if p.endswith('.gloss.tsv'): continue
        lower |= set(re.findall(r'\b[a-z][a-z]+\b', open(p, encoding='utf-8').read()))
    keys = [k for k in g if len(k) >= 2 and not k.startswith('ERROR')
            and not (' ' not in k and k.lower() in lower)]
    pats = [(k, re.compile(r'(?<![A-Za-z])' + re.escape(k) + r'(?![A-Za-z])')) for k in keys]
    for p in sorted(glob.glob(os.path.join(HERE, 'chunks', 'B*.tsv'))):
        if p.endswith('.gloss.tsv'): continue
        txt = open(p, encoding='utf-8').read()
        body = '\n'.join(l.split('\t', 2)[-1] for l in txt.splitlines() if not l.startswith('#'))
        hit = [k for k, r in pats if k in body and r.search(body)]
        hit.sort(key=lambda x: (-len(x), x))
        with open(p[:-4] + '.gloss.tsv', 'w', encoding='utf-8', newline='\n') as f:
            f.write('# この束に出てくる用語（英語<TAB>訳）。必ずこの訳を使う\n')
            for k in hit: f.write('%s\t%s\n' % (k, g[k]))

if __name__ == '__main__':
    g = build()
    print('glossary', len(g))
    per_chunk(g)
