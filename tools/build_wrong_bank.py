#!/usr/bin/env python3
"""錯題單一資料來源 → 兩區 HTML

資料：wrong-bank/<週次>.json（每題只寫一次）＋ wrong-bank/chapters.json（章節重點整理）
產生：
  1. 週次區：weekly/<週次>.html ＋ weekly/index.html（依週次檢討）
  2. 累積區：把同一批題目自動併入各科 wrong-questions.html 的對應章節
     （國文併入 chinese/grade-7/first-midterm-wrong-questions.html 的題庫 JSON）
改題目只改 JSON，再執行：python3 tools/build_wrong_bank.py
"""
import glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, 'wrong-bank')
SUBJ = {
    'chinese': ('國文', 'chinese/grade-7/first-midterm-wrong-questions.html'),
    'math': ('數學', 'math/wrong-questions.html'),
    'geography': ('地理', 'geography/wrong-questions.html'),
    'history': ('歷史', 'history/wrong-questions.html'),
    'civics': ('公民', 'civics/wrong-questions.html'),
    'physics-chemistry': ('理化', 'physics-chemistry/wrong-questions.html'),
    'biology': ('生物', 'biology/wrong-questions.html'),
    'english': ('英文', 'english/wrong-questions.html'),
    'earth-science': ('地科', 'earth-science/wrong-questions.html'),
}
ORDER = list(SUBJ)
L = 'ABCDEFGH'
e = html.escape


def load():
    chapters = json.load(open(os.path.join(BANK, 'chapters.json'), encoding='utf-8'))
    weeks = []
    for p in sorted(glob.glob(os.path.join(BANK, '20*-W*.json'))):
        weeks.append(json.load(open(p, encoding='utf-8')))
    return chapters, weeks


def as_mcq(q):
    """國文 row 題轉成選擇題（週次頁用）。"""
    if q.get('kind') != 'row':
        return q
    q = dict(q)
    q['stem'] = f"選出正確的字：{q['word']}"
    q['topic'] = q['word']
    q['ans'] = L[q['opts'].index(q['ans'])]
    q['mine'] = L[q['opts'].index(q['mine'])] if q['mine'] in q['opts'] else q['mine']
    q['key'] = f"正確寫法：{q['word'].split('「')[0]}{q['opts'][L.index(q['ans'])]}{q['word'].split('」')[-1]}"
    return q


def figs(lst, prefix, cls='figure'):
    return ''.join(f'<div class="{cls}"><img src="{prefix}{f["src"]}" alt="{e(f["alt"])}" loading="lazy"></div>' for f in lst or [])


def card(q, num, prefix, week, chapter_title=''):
    q = as_mcq(q)
    ctx = ''
    if q.get('ctx'):
        ctx = '<div class="context">' + ''.join(f'<p>{e(t)}</p>' for t in q['ctx']) + '</div>'
    opts = ''.join(
        f'<label class="option"><input type="radio" name="{q["id"]}" value="{L[i]}"><span class="letter">{L[i]}</span><span>{e(o)}</span></label>'
        for i, o in enumerate(q['opts']))
    mine = q.get('mine', '')
    guide = ''
    if q.get('guide'):
        guide = ('<details class="guide"><summary>🧭 引導解題：不會嗎？跟著提問一步一步想</summary>'
                 f'<div class="gsteps" data-steps="{e(json.dumps(q["guide"], ensure_ascii=False))}"></div></details>')
    steps = f'<p class="steps">{"<br>".join(e(x) for x in q["steps"])}</p>' if q.get('steps') else ''
    return (f'<article class="card" id="{q["id"]}" data-answer="{q["ans"]}" data-week="{week}"'
            + (f' data-chapter="{e(chapter_title)}"' if chapter_title else '') + '>\n'
            f'  <div class="q-head"><span class="num">{num:02d}</span><div><span class="source">{e(q["src"])}・📅 {week}</span><h2>{e(q.get("topic", ""))}</h2></div></div>\n'
            f'  {figs(q.get("qfig"), prefix, "figure q")}{ctx}<p class="stem">{e(q["stem"])}</p>{guide}\n'
            f'  <div class="options">{opts}</div>\n'
            f'  <div class="feedback" aria-live="polite"><p class="answer-line">正確答案：{q["ans"]}</p><p>{e(q["exp"])}</p>{steps}'
            f'<p class="key"><strong>解題關鍵：</strong>{e(q.get("key", ""))}</p>'
            + (f'<p class="adapted">考卷上原本選：{e(mine)}</p>' if mine else '')
            + f'{figs(q.get("efig"), prefix)}</div>\n</article>\n')


def chapter_head(cid, n, title, kw, summary, count):
    return (f'<section class="sec-head" id="{cid}"><h3>{n}. {e(title)}</h3><p>{count} 題</p>'
            + (f'<p class="kw">關鍵字：{e(kw)}</p>' if kw else '')
            + (f'<div class="summary">{summary}</div>' if summary else '') + '</section>\n')


# ---------- 週次區 ----------
def template():
    s = open(os.path.join(ROOT, 'geography/wrong-questions.html'), encoding='utf-8').read()
    head = s[:s.index('<header>')]
    tail = s[s.index('</main>'):]
    return head, tail


def build_week(w, chapters):
    week = w['week']
    head, tail = template()
    head = head.replace('<title>地理錯題互動測驗</title>', f'<title>{week} 錯題檢討</title>')
    head += ('<style>.subj{margin-top:26px;padding:12px 18px;border-radius:16px;background:#244b5a;color:#fff;scroll-margin-top:70px}'
             '.subj h2{margin:0;font-size:1.6rem;color:#fff}.subj p{margin:2px 0 0;color:#dbe7ea}</style>')
    G = os.path.join(ROOT, 'tools', 'guide_assets')
    head += '<style>' + open(os.path.join(G, 'guide.css'), encoding='utf-8').read() + '</style>'
    tail = tail.replace('</body>', open(os.path.join(G, 'guide.js'), encoding='utf-8').read() + '</body>', 1)
    tail = tail.replace("'地理錯題詳解'", f"'{week} 錯題詳解（{w['range']}）'").replace("a.download='地理錯題詳解.docx'", f"a.download='{week}錯題詳解.docx'")
    qs = w['questions']
    body, nav, num = [], [], 0
    for sub in ORDER:
        sq = [q for q in qs if q['subject'] == sub]
        if not sq:
            continue
        name = SUBJ[sub][0]
        nav.append(f'<a href="#s-{sub}">{name}（{len(sq)}）</a>')
        body.append(f'<section class="subj" id="s-{sub}"><h2>{name}</h2><p>{len(sq)} 題</p></section>\n')
        keys = []
        for q in sq:
            k = q.get('chapter') or q.get('group')
            if k not in keys:
                keys.append(k)
        if sub in ('geography', 'history', 'civics', 'biology', 'physics-chemistry', 'english', 'earth-science'):  # 社會科、生物、理化依章節順序（chapters.json 的順序）
            order = list(chapters.get(sub, {}))
            keys.sort(key=lambda k: order.index(k) if k in order else len(order))
        for i, k in enumerate(keys, 1):
            group = [q for q in sq if (q.get('chapter') or q.get('group')) == k]
            meta = chapters.get(sub, {}).get(k, {})
            title = meta.get('title', k)
            body.append(chapter_head(f'{sub}-{i}', i, title, meta.get('kw'), meta.get('summary'), len(group)))
            for q in group:
                num += 1
                body.append(card(q, num, '../', week, f'{name}・{title}'))
    hdr = (f'<header><h1>{week} 錯題檢討</h1><p>{w["range"]}，共 {num} 題（{"、".join(SUBJ[s][0] for s in ORDER if any(q["subject"]==s for q in qs))}）。'
           '本週上課只檢討這一頁；同樣的題目也已併入各科「錯題」累積區的對應章節。每題選擇答案後立即顯示正確答案與詳解，作答完可下載錯題詳解 DOCX（含圖）。</p>'
           f'<nav class="jump"><a href="./index.html">← 所有週次</a>{"".join(nav)}</nav></header>\n'
           f'<div class="bar"><button id="grade">結束作答並看整體成績</button><button class="download" id="downloadDocx" hidden>下載錯題詳解 DOCX</button>'
           f'<button class="secondary" id="reset">重新作答</button><span class="score" id="score">已作答 0 / {num}</span></div>\n<main>\n')
    out = head + hdr + ''.join(body) + '\n' + tail
    open(os.path.join(ROOT, 'weekly', f'{week}.html'), 'w', encoding='utf-8').write(out)
    return num


def build_index(weeks):
    rows = []
    for w in sorted(weeks, key=lambda x: x['week'], reverse=True):
        cnt = {}
        for q in w['questions']:
            cnt[q['subject']] = cnt.get(q['subject'], 0) + 1
        tags = ''.join(f'<span class="tag">{SUBJ[s][0]} {cnt[s]}</span>' for s in ORDER if s in cnt)
        rows.append(f'<a class="wk" href="./{w["week"]}.html"><b>{w["week"]}</b><span class="rng">{w["range"]}</span>'
                    f'<span class="tags">{tags}</span><span class="tot">共 {len(w["questions"])} 題 →</span></a>')
    page = f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>每週錯題檢討</title>
<style>body{{margin:0;font-family:"Microsoft JhengHei","Noto Sans TC",sans-serif;color:#1f3a2c;background:linear-gradient(135deg,#e4f0ee,#f6efe2);line-height:1.6}}
.dashboard-link{{position:fixed;left:16px;top:16px;padding:9px 14px;border:1px solid #d8e2df;border-radius:999px;background:#fffdf8;color:#1f3a2c;font-weight:800;text-decoration:none}}
header{{padding:56px 20px 20px;text-align:center}}h1{{margin:0;font-size:clamp(2rem,5vw,3.2rem)}}header p{{max-width:720px;margin:12px auto;color:#6f6455}}
main{{width:min(820px,calc(100% - 28px));margin:10px auto 80px;display:grid;gap:14px}}
.wk{{display:grid;grid-template-columns:auto 1fr auto;gap:6px 16px;align-items:center;padding:18px 22px;border-radius:18px;background:#fffdf8;border:1px solid #d8e2df;color:#1f3a2c;text-decoration:none;box-shadow:0 8px 24px rgba(22,49,58,.08)}}
.wk:hover{{border-color:#4a8465}}.wk b{{font-size:1.35rem}}.rng{{color:#6f6455}}.tot{{font-weight:800;color:#4a8465}}
.tags{{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:6px}}.tag{{padding:2px 10px;border-radius:999px;background:#e8f2ec;font-size:.9rem;font-weight:700}}</style></head><body>
<a class="dashboard-link" href="../index.html">← 返回總覽</a>
<header><h1>每週錯題檢討</h1><p>每週一頁，上課只針對當週的錯題檢討（最新的在最上面）。所有題目同時併入各科「錯題」累積區，依章節分類。</p></header>
<main>
{chr(10).join(rows)}
</main></body></html>
'''
    open(os.path.join(ROOT, 'weekly', 'index.html'), 'w', encoding='utf-8').write(page)


# ---------- 累積區 ----------
START, END = '<!-- WRONG-BANK:START（自動產生：改 wrong-bank/*.json 後執行 tools/build_wrong_bank.py） -->', '<!-- WRONG-BANK:END -->'
NS, NE = '<!--WB-NAV-->', '<!--/WB-NAV-->'


def strip(s, a, b):
    return re.sub(re.escape(a) + '.*?' + re.escape(b), '', s, flags=re.S)


def build_cumulative(sub, weeks, chapters):
    path = os.path.join(ROOT, SUBJ[sub][1])
    s = open(path, encoding='utf-8').read()
    s = strip(strip(s, START, END), NS, NE)
    s = re.sub(r'\n\n+</main>', '\n</main>', s, count=1)
    qs = [(w['week'], q) for w in weeks for q in w['questions'] if q['subject'] == sub]
    base = len(re.findall(r'<article class="card"', s))
    nch = len(re.findall(r'<section class="sec-head" id="ch\d+"', s))
    keys = []
    for _, q in qs:
        if q['chapter'] not in keys:
            keys.append(q['chapter'])
    if sub in ('geography', 'history', 'civics', 'biology', 'physics-chemistry', 'english', 'earth-science'):  # 社會科、生物、理化依章節順序（chapters.json 的順序）
        order = list(chapters[sub])
        keys.sort(key=lambda k: order.index(k) if k in order else len(order))
    block, nav, num = [START + '\n'], [], base
    for i, k in enumerate(keys, 1):
        group = [(wk, q) for wk, q in qs if q['chapter'] == k]
        meta = chapters[sub][k]
        block.append(chapter_head(k, nch + i, meta['title'], meta.get('kw'), meta.get('summary'), len(group)))
        nav.append(f'<a href="#{k}">{e(meta["title"].split("：")[0])}</a>')
        for wk, q in group:
            num += 1
            block.append(card(q, num, '../', wk, meta['title']))
    block.append(END + '\n')
    if qs:
        s = s.replace('</main>', ''.join(block) + '</main>', 1)
        s = re.sub(r'(<nav class="jump">.*?)(</nav>)', lambda m: m.group(1) + NS + ''.join(nav) + NE + m.group(2), s, count=1, flags=re.S)
    s = re.sub(r'(<header>.*?共 )\d+( 題)', lambda m: f'{m.group(1)}{num}{m.group(2)}', s, count=1, flags=re.S)
    s = re.sub(r'(id="score">已作答 0 / )\d+', lambda m: f'{m.group(1)}{num}', s, count=1)
    open(path, 'w', encoding='utf-8').write(s)
    return num


# 理化累積頁：手寫章節（ch1～ch5）和自動產生的章節交錯，依 108 課綱順序排列
PC_ORDER = ['wb-matter', 'ch5', 'ch4', 'ch1', 'ch2', 'ch3', 'wb-light', 'wb-heat', 'wb-elements', 'wb-water']
PC_MERGE = {'wb-sound': 'ch3'}  # 自動產生的章節併入手寫章節（不另開章節標題）


def reorder_pc(path):
    s = open(path, encoding='utf-8').read()
    a, b = s.index('<main>') + len('<main>'), s.index('</main>')
    body = s[a:b]
    gen = {}
    for m in re.finditer(re.escape(START) + r'(.*?)' + re.escape(END), body, re.S):
        for part in re.split(r'(?=<section class="sec-head")', m.group(1)):
            mm = re.match(r'\s*<section class="sec-head" id="([^"]+)"', part)
            if mm:
                gen[mm.group(1)] = part.strip('\n')
    static = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\n?', '', body, flags=re.S)
    chunks = {}
    for part in re.split(r'(?=<section class="sec-head")', static):
        mm = re.match(r'\s*<section class="sec-head" id="([^"]+)"', part)
        if mm:
            chunks[mm.group(1)] = part.strip('\n')
    wrap = lambda x: START + '\n' + x + '\n' + END
    out, nav = [], []
    for cid in PC_ORDER + [k for k in list(chunks) + list(gen) if k not in PC_ORDER and k not in PC_MERGE]:
        if cid in chunks:
            c = chunks[cid]
            extra = [k for k, v in PC_MERGE.items() if v == cid and k in gen]
            if extra:
                cards = ''.join(re.sub(r'^\s*<section class="sec-head".*?</section>\n?', '', gen[k], flags=re.S) for k in extra)
                n = len(re.findall(r'<article class="card"', c)) + len(re.findall(r'<article class="card"', cards))
                c = re.sub(r'(<section class="sec-head" id="' + re.escape(cid) + r'"><h3>[^<]*</h3><p>)\d+( 題</p>)', lambda m: f'{m.group(1)}{n}{m.group(2)}', c, count=1)
                c = c + '\n' + wrap(cards.strip('\n'))
            out.append(c); nav.append((cid, False))
        elif cid in gen:
            out.append(wrap(gen[cid])); nav.append((cid, True))
    body = '\n' + '\n'.join(out) + '\n'
    ch = iter(range(1, 999))
    body = re.sub(r'(<section class="sec-head" id="[^"]+"><h3>)\d+\. ', lambda m: f'{m.group(1)}{next(ch)}. ', body)
    no = iter(range(1, 9999))
    body = re.sub(r'(<span class="num">)\d+(</span>)', lambda m: f'{m.group(1)}{next(no):02d}{m.group(2)}', body)
    s = s[:a] + body + s[b:]
    titles = dict(re.findall(r'<a href="#([^"]+)">([^<]*)</a>', re.search(r'<nav class="jump">(.*?)</nav>', s, re.S).group(1)))
    links = ''.join((NS if g else '') + f'<a href="#{cid}">{titles.get(cid, cid)}</a>' + (NE if g else '') for cid, g in nav)
    s = re.sub(r'(<nav class="jump">).*?(</nav>)', lambda m: m.group(1) + links + m.group(2), s, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)


def build_chinese(weeks):
    path = os.path.join(ROOT, SUBJ['chinese'][1])
    s = open(path, encoding='utf-8').read()
    m = re.search(r'(<script type="application/json" id="bank">)(.*?)(</script>)', s, re.S)
    G = [g for g in json.loads(m.group(2)) if not g['id'].startswith('wb-')]
    s = re.sub(r'<section class="grp" id="g-wb-[^"]*".*?</section>', '', s, flags=re.S)
    groups = {}
    for w in weeks:
        for q in w['questions']:
            if q['subject'] != 'chinese':
                continue
            gid = 'wb-' + re.sub(r'\W+', '-', q['group']).strip('-')
            g = groups.setdefault(gid, {'id': gid, 'sec': q.get('sec', '二、字形'), 'title': q['group'], 'long': False, 'items': []})
            if q.get('kind') == 'mcq':
                i = L.index(q['ans']); mi = L.index(q['mine']) if q['mine'] and q['mine'] in L else None
                g['items'].append({'kind': 'mcq', 'stem': q['stem'], 'ctx': q.get('ctx', []), 'opts': q['opts'], 'ans': q['opts'][i],
                                   'letter': q['ans'], 'mine': f"({q['mine']}) {q['opts'][mi]}" if mi is not None else q['mine'],
                                   'exp': q['exp'] + '　解題關鍵：' + q.get('key', ''), 'src': f"{q['src']}・{w['week']}"})
            else:
                g['items'].append({'kind': 'row', 'word': q['word'], 'opts': q['opts'], 'ans': q['ans'], 'mine': q['mine'],
                                   'exp': q['exp'], 'src': f"{q['src']}・{w['week']}"})
    for g in groups.values():
        last = max(i for i, x in enumerate(G) if x['sec'] == g['sec'])
        G.insert(last + 1, g)
        prev = G[last]['id']
        skel = f'<section class="grp" id="g-{g["id"]}" data-gid="{g["id"]}"><h3>{e(g["title"])}<small>{len(g["items"])} 題</small></h3><div class="list"></div></section>'
        s = re.sub(r'(<section class="grp" id="g-' + re.escape(prev) + r'".*?</section>)', lambda mm: mm.group(1) + skel, s, count=1, flags=re.S)
    total = sum(len(g['items']) for g in G)
    for sec in dict.fromkeys(g['sec'] for g in G):
        n = sum(len(g['items']) for g in G if g['sec'] == sec)
        s = re.sub(r'(<h2>' + re.escape(sec) + r'<small>)\d+( 題</small>)', lambda mm: f'{mm.group(1)}{n}{mm.group(2)}', s, count=1)
    s = re.sub(r'(<header>.*?共 )\d+( 題)', lambda mm: f'{mm.group(1)}{total}{mm.group(2)}', s, count=1, flags=re.S)
    s = re.sub(r'(id="score">進度 0 / )\d+', lambda mm: f'{mm.group(1)}{total}', s, count=1)
    bank = json.dumps(G, ensure_ascii=False)
    s = re.sub(r'(<script type="application/json" id="bank">).*?(</script>)', lambda mm: mm.group(1) + bank + mm.group(2), s, count=1, flags=re.S)
    open(path, 'w', encoding='utf-8').write(s)
    return total


def main():
    chapters, weeks = load()
    os.makedirs(os.path.join(ROOT, 'weekly'), exist_ok=True)
    for w in weeks:
        print(w['week'], '週次頁', build_week(w, chapters), '題')
    build_index(weeks)
    print('國文累積', build_chinese(weeks), '題')
    for sub in SUBJ:
        if sub in ('chinese', 'physics-chemistry'):  # 理化頁改由 build_pc_junyi.py 依均一章節產生
            continue
        path = os.path.join(ROOT, SUBJ[sub][1])
        if any(q['subject'] == sub for w in weeks for q in w['questions']) or (os.path.exists(path) and START in open(path, encoding='utf-8').read()):
            print(SUBJ[sub][0], '累積', build_cumulative(sub, weeks, chapters), '題')


if __name__ == '__main__':
    main()
    import build_pc_junyi
    build_pc_junyi.main()
