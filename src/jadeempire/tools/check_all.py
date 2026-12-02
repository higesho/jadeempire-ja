# 全束の訳の点検（一覧を translation/report_*.tsv に書く）
import os, re, glob, sys, io, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'translation')

def load_chunks():
    src = {}
    for p in sorted(glob.glob(os.path.join(TR, 'chunks', 'B*.tsv'))):
        if p.endswith('.gloss.tsv'): continue
        b = os.path.basename(p)[:-4]
        for l in open(p, encoding='utf-8'):
            if l.startswith('#'): continue
            a = l.rstrip('\n').split('\t', 2)
            if len(a) == 3: src[a[0]] = (b, a[1], a[2])
    return src

def load_out():
    out = {}
    for p in sorted(glob.glob(os.path.join(TR, 'out', 'B*.tsv'))):
        for l in open(p, encoding='utf-8'):
            a = l.rstrip('\r\n').split('\t', 1)
            if len(a) == 2: out[a[0]] = a[1]
    return out

def gloss():
    g = {}
    for l in open(os.path.join(TR, '用語集.tsv'), encoding='utf-8'):
        if l.startswith('#'): continue
        a = l.rstrip('\n').split('\t')
        if len(a) >= 2: g[a[0]] = a[1]
    return g

def main():
    src = load_chunks(); out = load_out()
    # 組み立てと同じ仕上げを当ててから調べる
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import unify
    repl = unify.load_repl()
    for k in list(out):
        if k in src:
            NL = chr(10); ESC = chr(92) + 'n'
            out[k] = unify.fix(out[k].replace(ESC, NL), src[k][1], src[k][2].replace(ESC, NL), repl).replace(NL, ESC)
    rep = collections.defaultdict(list)
    for k, (b, kind, e) in src.items():
        if k not in out: rep['missing'].append((k, b, e)); continue
        j = out[k]
        if kind == 'P' and re.search(r'俺|僕|あたし|おれ|オレ|ぼく', j): rep['pc_pronoun'].append((k, b, j))
        if re.search(r'\.\.\.|(?<![A-Za-z0-9])[!?](?![A-Za-z0-9])', j): rep['ascii_punct'].append((k, b, j))
        if re.search(r'[｡-ﾟ]', j): rep['halfkana'].append((k, b, j))
        if re.search(r'[A-Za-z]{3,} [a-z]{3,} [a-z]{3,}', j): rep['english'].append((k, b, j))
        if re.search(r'兄弟子|姉弟子', j) and not re.search(r'brother|sister', e, re.I): rep['sibling'].append((k, b, j))
    g = gloss()
    keys = [x for x in g if len(x) >= 4 and x[0].isupper() and ' ' in x]
    cnt = collections.Counter()
    for k, (b, kind, e) in src.items():
        if k not in out: continue
        for t in keys:
            if t in e and g[t] not in out[k]:
                cnt[t] += 1
                if cnt[t] <= 3: rep['gloss'].append((k, b, '%s→%s | %s' % (t, g[t], out[k])))
    for name, rows in rep.items():
        with open(os.path.join(TR, 'report_%s.tsv' % name), 'w', encoding='utf-8', newline='\n') as f:
            for r in rows: f.write('\t'.join(r) + '\n')
        print(name, len(rows))
    print('gloss misses (top):', cnt.most_common(30))

if __name__ == '__main__':
    main()
