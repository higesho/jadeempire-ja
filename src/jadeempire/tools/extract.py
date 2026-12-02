# TLK の英文を、会話の流れ（話し手つき）→ クエスト → 名前 → 残り の順に並べ、束に分ける
#   python tools/extract.py          → translation/pool.tsv（全件）と translation/chunks/B###.tsv
import sys, os, re, collections, struct
sys.path.insert(0, os.path.dirname(__file__))
import res, gff, tlk

HERE = os.path.join(os.path.dirname(__file__), '..')
OUT = os.path.join(HERE, 'translation')
HENCH = {'j00h_bwind': 'Black Whirlwind', 'j00h_dhand': "Death's Hand", 'j00h_dstar': 'Dawn Star',
         'j00h_ho': 'Henpecked Hou', 'j00h_sfox': 'Silk Fox', 'j00h_sky': 'Sky', 'j00h_wflower': 'Wild Flower',
         'j00h_zu': 'Sagacious Zu', 'j00h_chaika': 'Chai Ka', 'chaika': 'Chai Ka', 'j00h_kang': 'Kang the Mad',
         'j00h_yazhen': 'Yazhen', 'j00h_abbot': 'Abbot Song', 'j00h_mingjun': 'Ming Jun'}

def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\r', '\\r').replace('\n', '\\n')

def main(limit_chars=22000):
    lang, T = tlk.read(os.path.join(HERE, 'dialog.tlk.orig'))
    text = [s.decode('utf-8') for _, s in T]
    first = {}   # 英文 → 最初の番号
    for i, s in enumerate(text):
        if s.strip() and s not in first:
            first[s] = i
    done = set()
    groups = []  # (見出し, [(番号, 種類)])

    def take(sref, kind, lst):
        if sref is None or sref < 0 or sref >= len(text): return
        s = text[sref]
        if not s.strip(): return
        u = first[s]
        if u in done: return
        done.add(u); lst.append((u, kind))

    cre = {}; dlgs = {}; qsts = {}; trg = []
    for p in res.all_containers():
        for n, t, d in res.read_container(p):
            if t == 2026 and n not in cre:
                _, r = gff.read(d); v = r.get('Stats', {}).get('FNameText')
                if v: cre[n] = v[1]
            elif t == 2029 and n not in dlgs:
                dlgs[n] = (p, d)
            elif t == 3012 and n not in qsts:
                qsts[n] = d
            elif t == 2031:
                _, r = gff.read(d); v = r.get('TransitionText')
                if v: trg.append(v[1])

    def spk(tag):
        tag = tag.lower()
        if tag in HENCH: return HENCH[tag]
        for k in (tag, tag + '0', tag + '_01', tag.replace('_0', '_')):
            if k in cre and cre[k] >= 0 and text[cre[k]].strip():
                return text[cre[k]]
        return tag

    # 会話: 作品の進み具合に近い順（j00 は共通なので後ろ）
    def dkey(n):
        m = re.match(r'j(\d\d)', n)
        ch = int(m.group(1)) if m else 99
        return (ch if ch != 0 else 50, n)
    for n in sorted(dlgs, key=dkey):
        _, r = gff.read(dlgs[n][1])
        tags = [x['Tag'].decode('latin1') for x in r.get('TagList', [])]
        E = r.get('EntryList', []); R = r.get('ReplyList', [])
        lst = []
        seenE = set(); seenR = set()
        def entry(i, depth=0):
            if i in seenE or i >= len(E): return
            seenE.add(i)
            e = E[i]
            si = e.get('SpeakerIndex', 0)
            who = spk(tags[si]) if 0 <= si < len(tags) else 'NPC'
            if 'Text' in e: take(e['Text'][1], 'N:' + who, lst)
            for rr in e.get('RepliesList', []):
                reply(rr['Index'], depth + 1)
        def reply(i, depth=0):
            if i in seenR or i >= len(R): return
            seenR.add(i)
            e = R[i]
            if 'Text' in e: take(e['Text'][1], 'P', lst)
            for ee in e.get('EntriesList', []):
                entry(ee['Index'], depth + 1)
        sys.setrecursionlimit(100000)
        for s in r.get('StartingList', []):
            entry(s['Index'])
        for i in range(len(E)): entry(i)
        for i in range(len(R)): reply(i)
        if lst:
            who = sorted(set(spk(t) for t in tags))
            groups.append(('会話 %s（登場: %s）' % (n, '、'.join(who)), lst))

    # クエスト（日誌）
    lst = []
    for n in sorted(qsts):
        _, r = gff.read(qsts[n])
        for k in ('QuestName', 'QuestDescription'):
            if k in r: take(r[k][1], 'Q:日誌', lst)
        for task in r.get('TaskList', []):
            for k in ('TaskName', 'TaskSummary', 'QuestSummaryPre', 'QuestSummaryPost'):
                if k in task: take(task[k][1], 'Q:日誌', lst)
    groups.append(('日誌（クエストの題と記録）', lst))
    # 人物・怪物の名前
    lst = []
    for n in sorted(cre): take(cre[n], 'NAME:人物', lst)
    for v in trg: take(v, 'UI:場所の移動', lst)
    groups.append(('人物・怪物の名前、場所の移動', lst))
    # 残り（画面・品物・技・説明など）は TLK の順
    lst = []
    for i, s in enumerate(text):
        take(i, '-', lst)
    groups.append(('その他（画面の文・品物・技・説明・ヒントなど。番号順）', lst))

    os.makedirs(os.path.join(OUT, 'chunks'), exist_ok=True)
    with open(os.path.join(OUT, 'pool.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        for h, lst in groups:
            f.write('# ' + h + '\n')
            for u, k in lst:
                f.write('%d\t%s\t%s\n' % (u, k, esc(text[u])))
    # 束に分ける（会話の途中で切らない。長い会話は切る）
    chunks = []; cur = []; size = 0
    def flush():
        nonlocal cur, size
        if cur: chunks.append(cur)
        cur = []; size = 0
    for h, lst in groups:
        head = '# ' + h
        if size > limit_chars * 0.7: flush()
        cur.append(head)
        for u, k in lst:
            line = '%d\t%s\t%s' % (u, k, esc(text[u]))
            if size + len(line) > limit_chars:
                flush(); cur.append(head + '（続き）')
            cur.append(line); size += len(line)
    flush()
    for i, c in enumerate(chunks):
        with open(os.path.join(OUT, 'chunks', 'B%03d.tsv' % (i + 1)), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(c) + '\n')
    n = sum(len(l) for _, l in groups)
    print('units', n, 'chars', sum(len(text[u]) for _, l in groups for u, _ in l), 'chunks', len(chunks))

if __name__ == '__main__':
    main()
