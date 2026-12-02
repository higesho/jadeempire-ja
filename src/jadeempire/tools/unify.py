# 訳の仕上げ（組み立ての直前に当てる）
#   - translation/置換.tsv: 訳文中の語の置き換え（揺れの統一）。「元<TAB>先」
#       行頭が re: なら正規表現。「re:元<TAB>先」
#       三つ目の欄があれば、英文がその正規表現に合うときだけ当てる
#   - 能力値（Body/Mind/Spirit）の語を 体・心・霊 にそろえる
#   - 主人公の台詞（P）の一人称を「私」に
#   - 「...」→「……」、日本語に続く ! ? を全角に、日本語どうしの間の半角空白を取る
import os, re
TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'translation')
JA = r'[　-ヿ一-鿿！-～]'

def load_repl():
    rs = []
    p = os.path.join(TR, '置換.tsv')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            l = l.rstrip('\r\n')
            if not l or l.startswith('#'): continue
            a = l.split('\t')
            if len(a) >= 2:
                cond = re.compile(a[2]) if len(a) >= 3 and a[2] else None
                if a[0].startswith('re:'):
                    rs.append((re.compile(a[0][3:]), a[1], cond))
                else:
                    rs.append((a[0], a[1], cond))
    rs.sort(key=lambda x: -len(x[0]) if isinstance(x[0], str) else -999)
    return rs

def load_kinds():
    k = {}
    for l in open(os.path.join(TR, 'pool.tsv'), encoding='utf-8'):
        if l.startswith('#'): continue
        a = l.rstrip('\n').split('\t', 2)
        if len(a) == 3: k[int(a[0])] = (a[1], a[2])
    return k

STAT = {'Body': '体', 'Mind': '心', 'Spirit': '霊'}
STATJ = r'(?:体格|体力|知力|霊力|精神力|精神|肉体|身体|体|知|心|霊|魂)'
SPIRIT_ATTR = r'\bSpirit\b(?! Monk| Thief| Cave| of| Journey| Shard| Call|s)'

def attr_fix(s, en):
    # 能力値の行（"Body +2" など）は英文と行をそろえて頭の語を直す
    el = en.split('\n'); jl = s.split('\n')
    if len(el) == len(jl):
        for i, e in enumerate(el):
            m = re.match(r'\s*(Body|Mind|Spirit)\s*([+\-]\d+)', e)
            if m:
                jl[i] = re.sub(r'^(\s*)' + STATJ + r'(\s*[+\-－])', r'\g<1>' + STAT[m.group(1)] + r'\2', jl[i])
        s = '\n'.join(jl)
    has_health = re.search(r'\bHealth\b', en)
    if re.search(r'\bBody\b', en) and not has_health:
        s = s.replace('体力', '体')
    if re.search(r'\bMind\b', en):
        s = s.replace('知力', '心')
        s = re.sub(r'(?<![^\n\s、。と（「])知(?=[をがのと+\-])', '心', s)
    if re.search(SPIRIT_ATTR, en):
        s = s.replace('霊力', '霊')
    return s

def fix(text, kind, en, repl):
    s = text
    for a, b, cond in repl:
        if cond and not cond.search(en): continue
        if isinstance(a, str):
            if a in s: s = s.replace(a, b)
        else:
            s = a.sub(b, s)
    s = attr_fix(s, en)
    if kind == 'P':
        s = re.sub(r'(?<![下公従])僕(?!ら|達|たち)', '私', s)
        s = s.replace('俺', '私').replace('おれ', '私').replace('オレ', '私').replace('あたし', '私')
    if re.search(r'senior student', en, re.I):
        s = s.replace('兄弟子', '先輩').replace('姉弟子', '先輩')
    s = re.sub(r'\.{3,}', '……', s)
    s = re.sub(r'(?<=' + JA + r')!', '！', s)
    s = re.sub(r'(?<=' + JA + r')\?', '？', s)
    s = re.sub(r'(?<=' + JA + r') +(?=' + JA + r')', '', s)
    s = s.replace('…………', '……')
    return s
