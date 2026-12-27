#!/usr/bin/env python3
"""《會考形音義完勝計畫》專區產生器

資料：tools/huikao-xyy/week-XX.txt（每週一檔，人工整理自原書掃描檔）
輸出：chinese/huikao-xyy/week-XX.html、chinese/huikao-xyy/index.html，
      並更新首頁 index.html 裡 <!--HKXYY-CARD-START--> 到 <!--HKXYY-CARD-END--> 的入口卡片。
頁面沿用 chinese/xing-yin-yi/ 的 styles.css、book.css、book.js（題目化＋計分＋錯題 DOCX）。

資料格式（以 | 分欄，# 開頭為註解）：
  W 週次|原書頁碼
  D 天次|頁碼
  形|注音（可加 @組名，同組名放同一組）|語詞或句子，答案字用〔〕括起來|釋義|出處|額外干擾字（可空）
  音|語詞或句子，考的字用〔〕括起來|各字正確注音（空白分隔）|釋義|出處|各字干擾注音（逗號分隔，各字之間用 ; ）
  義|字|出處
  項|代號|注音|釋義
  例|代號|例詞
  測|題幹|選項A|選項B|選項C|選項D|答案代號|詳解
"""
import hashlib, html, json, os, random, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'chinese', 'huikao-xyy')
SRC = os.path.join(ROOT, 'tools', 'huikao-xyy')
VER = '20261227'
TOTAL_WEEKS = 20
CN = '零一二三四五六七八九十'
e = html.escape


def cnum(n):
    if n <= 10:
        return CN[n]
    if n < 20:
        return '十' + CN[n - 10]
    return CN[n // 10] + '十' + (CN[n % 10] if n % 10 else '')


def shuf(opts, key):
    r = random.Random(int(hashlib.md5(key.encode()).hexdigest()[:8], 16))
    o = list(dict.fromkeys(opts))
    r.shuffle(o)
    return o


def plain(t):
    return t.replace('〔', '').replace('〕', '')


def red(t):
    return re.sub(r'〔([^〕]*)〕', r'<span class="target-text">\1</span>', e(t))


def parse(path):
    wk = dict(days=[], test=[])
    day = None
    mean = None
    for ln in open(path, encoding='utf-8').read().split('\n'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        if ln.startswith('W '):
            n, pg = ln[2:].split('|')
            wk.update(n=int(n), pages=pg)
            continue
        if ln.startswith('D '):
            n, pg = ln[2:].split('|')
            day = dict(n=int(n), pages=pg, shape=[], sound=[], mean=[])
            wk['days'].append(day)
            continue
        p = ln.split('|')
        tag = p[0]
        if tag == '形':
            p += [''] * (6 - len(p))
            zy, _, grp = p[1].partition('@')
            day['shape'].append(dict(zy=zy, grp=grp or zy, text=p[2], ans=re.findall('〔([^〕]*)〕', p[2])[0], df=p[3], src=p[4], x=list(p[5])))
        elif tag == '音':
            p += [''] * (6 - len(p))
            targets = re.findall('〔([^〕]*)〕', p[1])
            ans = p[2].split()
            assert len(targets) == len(ans), ln
            ds = [d.split(',') if d else [] for d in p[5].split(';')] if p[5] else [[] for _ in targets]
            assert len(ds) == len(targets), ln
            day['sound'].append(dict(text=p[1], targets=targets, ans=ans, df=p[3], src=p[4], ds=ds))
        elif tag == '義':
            mean = dict(ch=p[1], src=p[2] if len(p) > 2 else '', senses=[], items=[])
            day['mean'].append(mean)
        elif tag == '項':
            mean['senses'].append(dict(k=p[1], zy=p[2], df=p[3]))
        elif tag == '例':
            mean['items'].append(dict(k=p[1], words=p[2]))
        elif tag == '測':
            assert len(p) == 8, ln
            wk['test'].append(dict(stem=p[1], opts=p[2:6], ans=p[6], exp=p[7]))
        else:
            raise ValueError(ln)
    return wk


def src_txt(s):
    return f'【{s}】' if s else ''


def build_questions(wk):
    groups = []
    stat = dict(shape=0, sound=0, mean=0, test=len(wk['test']))
    for d in wk['days']:
        dn = d['n']
        # 字形：同注音的放同一組
        order = []
        byzy = {}
        for it in d['shape']:
            if it['grp'] not in byzy:
                byzy[it['grp']] = []
                order.append(it['grp'])
            byzy[it['grp']].append(it)
        for gi, zy in enumerate(order):
            items = byzy[zy]
            chars = []
            for it in items:
                chars.append(it['ans'])
            for it in items:
                chars += it['x']
            chars = list(dict.fromkeys(chars))
            qs = []
            for it in items:
                word = re.sub('〔[^〕]*〕', '□', it['text'])
                full = plain(it['text'])
                exp = f'「{it["ans"]}」讀 {it["zy"]}；{it["df"]}' + (f'<br>出處：{it["src"]}' if it['src'] else '')
                qs.append(dict(word=word, full=full, answer=it['ans'], explanation=exp))
            stat['shape'] += len(qs)
            groups.append(dict(id=f'd{dn}-s{gi}', type='match', section=f'第{cnum(dn)}天・字形', title=(zy if (items[0]['zy'] == zy or '\u3105' <= zy[0] <= '\u3129') else f'形近字（{zy}）'), chars=chars, questions=qs))
        # 字音
        qs = []
        for ii, it in enumerate(d['sound']):
            parts = re.split('〔([^〕]*)〕', it['text'])
            for ti, ch in enumerate(it['targets']):
                shown = ''
                for k, seg in enumerate(parts):
                    if k % 2 == 0:
                        shown += seg
                    else:
                        shown += f'「{seg}」' if (k - 1) // 2 == ti else seg
                ans = it['ans'][ti]
                opts = shuf([ans] + it['ds'][ti], f'{wk["n"]}-{dn}-{ii}-{ti}')
                assert len(opts) >= 2, it
                exp = f'「{ch}」在這裡讀 {ans}。{it["df"]}' + (f'<br>出處：{it["src"]}' if it['src'] else '')
                qs.append(dict(prompt=f'選出「{ch}」的正確讀音：{shown}', options=opts, answer=ans, explanation=exp, source=f'第{cnum(dn)}天・字音'))
        stat['sound'] += len(qs)
        groups.append(dict(id=f'd{dn}-y', type='mcq', section=f'第{cnum(dn)}天・字音', title='選注音', questions=qs))
        # 字義
        qs = []
        for mi, m in enumerate(d['mean']):
            opts = [s['df'] for s in m['senses']]
            sense = {s['k']: s for s in m['senses']}
            summary = '；'.join(f'（{s["zy"]}）{s["df"]}' if s['zy'] else s['df'] for s in m['senses'])
            for ii, it in enumerate(m['items']):
                s = sense[it['k']]
                ws = it['words']
                qs.append(dict(prompt=f'「{ws}」中的「{m["ch"]}」是什麼意思？', options=shuf(opts, f'{wk["n"]}-{dn}-m{mi}-{ii}'), answer=s['df'],
                               explanation=f'「{ws}」的「{m["ch"]}」{("讀 " + s["zy"] + "，") if s["zy"] else ""}意思是「{s["df"]}」。<br>「{m["ch"]}」的字義：{summary}',
                               source=f'第{cnum(dn)}天・字義'))
        stat['mean'] += len(qs)
        groups.append(dict(id=f'd{dn}-m', type='mcq', section=f'第{cnum(dn)}天・字義', title='選字義', questions=qs))
    qs = []
    for i, t in enumerate(wk['test']):
        opts = [f'({k}){o}' for k, o in zip('ABCD', t['opts'])]
        qs.append(dict(stem=t['stem'], options=opts, answer=opts['ABCD'.index(t['ans'])], explanation=t['exp'], source=f'統整練習 第 {i + 1} 題'))
    groups.append(dict(id='test', type='mcq', section='統整練習', title='統整練習', questions=qs))
    return groups, stat


def day_tables(d):
    rows = []
    for i, it in enumerate(d['shape'], 1):
        q = red(it['text'].replace('〔' + it['ans'] + '〕', '〔' + it['ans'] + '〕'))
        rows.append(f'<tr><td class="grp">{i}</td><td class="zy">{e(it["zy"])}</td><td class="ch"><span class="target-text">{e(it["ans"])}</span></td><td>{q}{("<br><small>" + e(src_txt(it["src"])) + "</small>") if it["src"] else ""}</td><td>{e(it["df"])}</td></tr>')
    shape = f'<div class="table-wrap"><table class="learn-table book-table"><thead><tr><th>題</th><th>注音</th><th>國字</th><th>語詞／句子</th><th>釋義</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    rows = []
    for i, it in enumerate(d['sound'], 1):
        zy = '、'.join(f'{c} {a}' for c, a in zip(it['targets'], it['ans']))
        rows.append(f'<tr><td class="grp">{i}</td><td>{red(it["text"])}{("<br><small>" + e(src_txt(it["src"])) + "</small>") if it["src"] else ""}</td><td class="zy"><span class="target-text">{e(zy)}</span></td><td>{e(it["df"])}</td></tr>')
    sound = f'<div class="table-wrap"><table class="learn-table book-table"><thead><tr><th>題</th><th>語詞／句子</th><th>讀音</th><th>釋義</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    rows = []
    for m in d['mean']:
        n = len(m['senses'])
        for j, s in enumerate(m['senses']):
            words = '、'.join(it['words'] for it in m['items'] if it['k'] == s['k'])
            wh = e(words).replace(e(m['ch']), f'<span class="target-text">{e(m["ch"])}</span>')
            first = f'<td rowspan="{n}" class="ch"><span class="target-text">{e(m["ch"])}</span>{("<br><small>" + e(src_txt(m["src"])) + "</small>") if m["src"] else ""}</td>' if j == 0 else ''
            rows.append(f'<tr class="{"grp-start" if j == 0 else ""}">{first}<td class="zy">{e(s["zy"])}</td><td>{e(s["df"])}</td><td>{wh}</td></tr>')
    mean = f'<div class="table-wrap"><table class="learn-table book-table"><thead><tr><th>國字</th><th>注音</th><th>釋義</th><th>例詞</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    return shape, sound, mean


def week_page(wk, groups, stat, prev_n, next_n):
    n = wk['n']
    name = f'第{cnum(n)}週'
    total = sum(len(g['questions']) for g in groups)
    gmap = {}
    for g in groups:
        gmap.setdefault(g['section'], []).append(g)
    secs = []
    for d in wk['days']:
        dn = d['n']
        shape, sound, mean = day_tables(d)
        sg = [g for g in groups if g['id'].startswith(f'd{dn}-s')]
        yg = [g for g in groups if g['id'] == f'd{dn}-y'][0]
        mg = [g for g in groups if g['id'] == f'd{dn}-m'][0]
        nshape = sum(len(g['questions']) for g in sg)
        body = f'<details class="notes ref"><summary>先看本日字表複習（作答時建議收起）</summary><h3 class="group-title">字形</h3>{shape}<h3 class="group-title">字音</h3>{sound}<h3 class="group-title">字義</h3>{mean}</details>'
        body += f'<h3 class="group-title">字形練習（{nshape} 題）</h3><p class="tip">每列直接點正確的字；同一組的字讀音相同或相近。</p>'
        for g in sg:
            body += f'<h3 class="group-title">{e(g["title"])}（{len(g["questions"])} 題）</h3><div class="question-list" data-group="{g["id"]}"></div>'
        body += f'<h3 class="group-title">字音練習（{len(yg["questions"])} 題）</h3><div class="question-list" data-group="{yg["id"]}"></div>'
        body += f'<h3 class="group-title">字義練習（{len(mg["questions"])} 題）</h3><div class="question-list" data-group="{mg["id"]}"></div>'
        secs.append(f'<section class="panel" id="day{dn}"><div class="section-head"><div><p class="eyebrow">DAY {dn} · 基本練習（{cnum(dn)}） · 原書 {e(d["pages"])}</p><h2>第{cnum(dn)}天</h2></div><p>字形、字音、字義三部分，全部計分。</p></div>{body}</section>')
    secs.append(f'<section class="panel" id="test"><div class="section-head"><div><p class="eyebrow">WEEKLY TEST</p><h2>{name}統整練習</h2></div><p>{stat["test"]} 題選擇題，作答後立即顯示答案與詳解。</p></div><div class="question-list" data-group="test"></div><p class="source-note">題目依《會考形音義完勝計畫》原書整理；原書無附解答，答案與詳解由整理者依書中字表與教育部辭典判定，若與學校解答不同請以老師說明為準。</p></section>')
    jump = ''.join(f'<a href="#day{d["n"]}">第{cnum(d["n"])}天</a>' for d in wk['days']) + '<a href="#test">統整練習</a>'
    prev = f'<a class="pager" href="./week-{prev_n:02d}.html">← 第{cnum(prev_n)}週</a>' if prev_n else '<span></span>'
    nxt = f'<a class="pager" href="./week-{next_n:02d}.html">第{cnum(next_n)}週 →</a>' if next_n else '<span></span>'
    data = json.dumps(dict(groups=groups), ensure_ascii=False).replace('</', '<\\/')
    return f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="會考形音義完勝計畫｜{name}：字形、字音、字義練習與統整練習"><title>{name}｜會考形音義完勝計畫</title><link rel="stylesheet" href="../xing-yin-yi/styles.css"><link rel="stylesheet" href="../xing-yin-yi/book.css?v={VER}"></head><body>
<div class="shell topbar"><a class="back" href="./index.html">← 返回會考形音義完勝計畫</a><div class="crumbs"><a href="../../index.html">全科總覽</a><span>／</span><a href="./index.html">會考形音義完勝計畫</a><span>／</span><span>{name}</span></div></div>
<header class="shell hero"><p class="eyebrow">會考形音義完勝計畫 · 20 週進度</p><h1>{name}<br><span class="hero-sub">五天基本練習＋統整練習</span></h1><p>每天三部分：字形練習（點選正確的字）、字音練習（選注音）、字義練習（選字義），最後是 20 題統整練習。完成一回會自動下載成績與錯題 DOCX。</p><div class="student"><label for="studentName">學生姓名</label><input id="studentName" type="text" autocomplete="name" placeholder="請先輸入姓名才能作答"><span class="student-hint">輸入姓名後開始作答</span></div><div class="stats"><span class="pill">全部 {total} 題</span><span class="pill">字形 {stat["shape"]} 題</span><span class="pill">字音 {stat["sound"]} 題</span><span class="pill">字義 {stat["mean"]} 題</span><span class="pill">統整練習 {stat["test"]} 題</span><span class="pill">原書 {e(wk["pages"])}</span></div><nav class="jump">{jump}</nav></header>
<main class="shell">{"".join(secs)}
<div id="score" class="score"><span></span><button id="resetQuiz" class="reset" type="button">重新作答</button></div>
<nav class="pager-row">{prev}<a class="pager" href="./index.html">全部 20 週</a>{nxt}</nav></main>
<footer class="shell">國中國文 · 會考形音義完勝計畫 · {name}</footer><script id="unit-data" type="application/json">{data}</script><script src="../../shared/mistake-docx.js?v=20261111d"></script><script src="../xing-yin-yi/book.js?v={VER}"></script><script src="../../shared/moe-dict.js?v=20261116" defer></script>
</body></html>
'''


def week_chars(wk):
    cs = []
    for d in wk['days']:
        cs += [it['ans'] for it in d['shape']]
        for it in d['sound']:
            cs += it['targets']
        cs += [m['ch'] for m in d['mean']]
    return list(dict.fromkeys(cs))


def main():
    os.makedirs(OUT, exist_ok=True)
    weeks = {}
    for f in sorted(glob.glob(os.path.join(SRC, 'week-*.txt'))):
        wk = parse(f)
        weeks[wk['n']] = wk
    done = sorted(weeks)
    cards = []
    total_q = 0
    for i, n in enumerate(done):
        wk = weeks[n]
        groups, stat = build_questions(wk)
        tq = sum(len(g['questions']) for g in groups)
        total_q += tq
        prev_n = done[i - 1] if i else 0
        next_n = done[i + 1] if i + 1 < len(done) else 0
        open(os.path.join(OUT, f'week-{n:02d}.html'), 'w', encoding='utf-8').write(week_page(wk, groups, stat, prev_n, next_n))
        chars = week_chars(wk)
        wk['_card'] = (tq, stat, chars)
    for n in range(1, TOTAL_WEEKS + 1):
        if n in weeks:
            tq, stat, chars = weeks[n]['_card']
            cards.append(f'<a class="unit-card book-card" href="./week-{n:02d}.html" data-search="第{cnum(n)}週 第{n}週 {" ".join(chars)}"><span class="type">20 週進度 · 原書 {e(weeks[n]["pages"])}</span><h3>第{cnum(n)}週</h3><p class="heads">{"、".join(chars[:48])}{"…" if len(chars) > 48 else ""}</p><p>字形 {stat["shape"]}・字音 {stat["sound"]}・字義 {stat["mean"]}・統整 {stat["test"]} 題</p><span class="go">開始練習 →</span></a>')
        else:
            cards.append(f'<div class="unit-card book-card pending" data-search="第{cnum(n)}週 第{n}週" style="opacity:.55"><span class="type">20 週進度</span><h3>第{cnum(n)}週</h3><p>整理中，即將上線。</p></div>')
    index = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="會考形音義完勝計畫：20 週字形、字音、字義練習與統整練習"><title>會考形音義完勝計畫｜國中國文</title><link rel="stylesheet" href="../xing-yin-yi/styles.css"><link rel="stylesheet" href="../xing-yin-yi/book.css?v={VER}"></head><body>
<div class="shell topbar"><a class="back" href="../../index.html">← 返回全科總覽</a><div class="crumbs"><span>國文</span><span>／</span><span>會考形音義完勝計畫</span></div></div>
<header class="shell hero"><p class="eyebrow">國文 · 會考形音義</p><h1>會考形音義完勝計畫</h1><p>照書本 20 週進度練習：每週五天基本練習（字形、字音、字義），加上一回 20 題統整練習。每題即時回饋並附釋義與詳解，完成一回自動下載成績與錯題 DOCX。想把容易混淆的字放在一起比，也可以到<a href="../xing-yin-yi/index.html">形音義比較</a>專區。</p><div class="stats"><span class="pill">已上線 {len(done)} / {TOTAL_WEEKS} 週</span><span class="pill">共 {total_q} 題</span></div></header>
<main class="shell"><section class="panel" id="weeks"><div class="section-head"><div><p class="eyebrow">20 WEEKS</p><h2>20 週進度</h2></div><p id="bookResult">目前顯示 {TOTAL_WEEKS} 週</p></div><div class="tools"><input id="bookSearch" class="search" type="search" placeholder="搜尋國字，例如：及 急 疾" aria-label="搜尋各週國字"></div><div id="bookGrid" class="unit-grid book-grid">{"".join(cards)}</div><div id="bookEmpty" class="empty">找不到符合條件的週次。</div></section>
<script>(()=>{{const cards=[...document.querySelectorAll(".book-card")],q=document.querySelector("#bookSearch"),empty=document.querySelector("#bookEmpty"),res=document.querySelector("#bookResult");function apply(){{const t=q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);let n=0;cards.forEach(c=>{{const s=(c.dataset.search+" "+c.textContent).toLowerCase();const ok=t.every(x=>s.includes(x));c.classList.toggle("hidden",!ok);if(ok)n++}});empty.classList.toggle("show",n===0);res.textContent=`目前顯示 ${{n}} 週`}}q.addEventListener("input",apply)}})();</script></main>
<footer class="shell">資料整理自《會考形音義完勝計畫》；答案與詳解由整理者判定</footer><script src="../../shared/moe-dict.js?v=20261116" defer></script>
</body></html>
'''
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(index)
    # 首頁入口卡片
    allchars = []
    for n in done:
        allchars += weeks[n]['_card'][2]
    allchars = list(dict.fromkeys(allchars))
    card = f'''<!--HKXYY-CARD-START--><article class="resource" data-subject="國文" data-grade="跨年級" data-search="國文 跨年級 九年級 會考 會考形音義完勝計畫 形音義 字形 字音 字義 統整練習 20週 {" ".join(allchars)}">
          <div class="book" style="background:linear-gradient(135deg,#a8324a,#4b2a5c)" aria-hidden="true">文</div>
          <div>
            <div class="meta"><span class="tag">國文</span><span class="tag">會考</span><span class="tag">{len(done)} / {TOTAL_WEEKS} 週</span><span class="tag">{total_q} 題</span></div>
            <h3>會考形音義完勝計畫</h3>
            <p>照書本 20 週進度：每週五天基本練習（字形點選正確的字、字音選注音、字義選字義）加 20 題統整練習，每題即時回饋並附釋義與詳解，完成後下載錯題 DOCX。</p>
          </div>
          <a class="open" href="./chinese/huikao-xyy/index.html">進入專區 <span aria-hidden="true">→</span></a>
        </article><!--HKXYY-CARD-END-->'''
    rp = os.path.join(ROOT, 'index.html')
    t = open(rp, encoding='utf-8').read()
    if '<!--HKXYY-CARD-START-->' in t:
        t = re.sub(r'<!--HKXYY-CARD-START-->.*?<!--HKXYY-CARD-END-->', lambda m: card, t, flags=re.S)
    else:
        anchor = '<a class="open" href="./chinese/xing-yin-yi/index.html">進入專區 <span aria-hidden="true">→</span></a>\n        </article>'
        assert anchor in t
        t = t.replace(anchor, anchor + '\n        ' + card, 1)
    open(rp, 'w', encoding='utf-8').write(t)
    print('weeks', done, 'questions', total_q)


if __name__ == '__main__':
    main()
