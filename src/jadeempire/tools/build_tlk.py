# 訳（translation/out/*.tsv、番号<TAB>訳）から JadeJP\dialog.tlk を組み立てる
#   同じ英文の番号すべてに同じ訳を入れる。訳のない文は英語のまま。
import os, sys, glob, re
sys.path.insert(0, os.path.dirname(__file__))
import tlk

HERE = os.path.join(os.path.dirname(__file__), '..')
TR = os.path.join(HERE, 'translation')
GAME = os.path.join(HERE, '..')

def unesc(s):
    out = []; i = 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            n = s[i+1]
            out.append({'n': '\n', 't': '\t', 'r': '\r', '\\': '\\'}.get(n, '\\' + n)); i += 2
        else:
            out.append(c); i += 1
    return ''.join(out)

def load_out():
    tr = {}
    files = sorted(glob.glob(os.path.join(TR, 'out', '*.tsv')))
    for p in files:
        for l in open(p, encoding='utf-8'):
            l = l.rstrip('\r\n')
            if not l or l.startswith('#'): continue
            a = l.split('\t', 1)
            if len(a) == 2 and a[0].isdigit() and a[1].strip():
                tr[int(a[0])] = unesc(a[1])
    # 直し（番号<TAB>訳）は最後に当てる
    fx = os.path.join(TR, 'ja_fix.tsv')
    if os.path.exists(fx):
        for l in open(fx, encoding='utf-8'):
            l = l.rstrip('\r\n')
            if not l or l.startswith('#'): continue
            a = l.split('\t', 1)
            if len(a) == 2 and a[0].isdigit(): tr[int(a[0])] = unesc(a[1])
    return tr

def main(out=os.path.join(GAME, 'JadeJP', 'dialog.tlk')):
    lang, T = tlk.read(os.path.join(HERE, 'dialog.tlk.orig'))
    text = [s.decode('utf-8') for _, s in T]
    first = {}
    for i, s in enumerate(text):
        if s.strip() and s not in first: first[s] = i
    tr = load_out()
    import unify
    repl = unify.load_repl(); kinds = unify.load_kinds()
    for u in list(tr):
        kd, en = kinds.get(u, ('-', text[u]))
        tr[u] = unify.fix(tr[u], kd, text[u], repl)
    n = 0
    for i, s in enumerate(text):
        if not s.strip(): continue
        u = first[s]
        if u in tr:
            T[i][1] = tr[u].encode('utf-8'); n += 1
    # 番号ごとの直し（同じ英文でも場所で訳を変える。番号<TAB>訳）
    fr = os.path.join(TR, 'ja_ref.tsv')
    if os.path.exists(fr):
        for l in open(fr, encoding='utf-8'):
            l = l.rstrip('\r\n')
            if not l or l.startswith('#'): continue
            a = l.split('\t', 1)
            if len(a) == 2 and a[0].isdigit(): T[int(a[0])][1] = unesc(a[1]).encode('utf-8')
    tlk.write(out, lang, T)
    print('translated', n, 'of', sum(1 for s in text if s.strip()), '->', out)

if __name__ == '__main__':
    main(*sys.argv[1:])
