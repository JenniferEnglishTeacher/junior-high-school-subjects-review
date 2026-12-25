#!/usr/bin/env python3
"""理化錯題頁（依均一教育平台 八上～九下 章節）

資料：wrong-bank/pc-junyi.json（章節重點表、每章錯題編號、每題 3 個類似題）
      wrong-bank/pc-static-cards.json（第 1～24 題的原始卡片 HTML）
      wrong-bank/2026-W50.json 等週次檔（第 57～69 題；第 70 題起見 pc-junyi.json 的 weekly）
產生：physics-chemistry/wrong-questions.html
題號和 Google Doc「國中理化錯題本」的 理化-NN 相同。
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_wrong_bank as B

ROOT = B.ROOT
PAGE = os.path.join(ROOT, 'physics-chemistry/wrong-questions.html')
DATA = os.path.join(B.BANK, 'pc-junyi.json')
STATIC = os.path.join(B.BANK, 'pc-static-cards.json')
e = B.e
CSS = ('<!--PCJ-CSS--><style>.grade{margin-top:30px;padding:12px 18px;border-radius:16px;background:#5a3d24;color:#fff;scroll-margin-top:70px}'
       '.grade h2{margin:0;color:#fff;font-size:1.6rem}.units{font-size:.95rem}.keyline{margin:8px 0 0;color:var(--ink,#222)}'
       '.card.sim{border-style:dashed}.card.sim .num{background:#7a5c2e}.nochq{color:var(--muted)}'
       '.jump .g{font-weight:800;margin-left:6px}</style><!--/PCJ-CSS-->')


def static_cards(s):
    if os.path.exists(STATIC):
        return json.load(open(STATIC, encoding='utf-8'))
    d = {}
    for m in re.finditer(r'<article class="card"[^>]*\bid="(q\d+)".*?</article>', s, re.S):
        d[m.group(1)] = m.group(0)
    json.dump(d, open(STATIC, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return d


def set_num(h, label):
    return re.sub(r'<span class="num">[^<]*</span>', f'<span class="num">{label}</span>', h, count=1)


def main():
    s = open(PAGE, encoding='utf-8').read()
    data = json.load(open(DATA, encoding='utf-8'))
    st = static_cards(s)
    weekq = {}
    for w in B.load()[1]:
        for q in w['questions']:
            if q['subject'] == 'physics-chemistry':
                weekq[q['id']] = (w['week'], q)
    extra = data.get('cards', {})  # 第 25～56 題（化學反應）

    def original(num):
        n = int(num)
        if 1 <= n <= 24:
            return st.get(f'q{n}')
        if 57 <= n <= 69:
            wk, q = weekq[f'w50-pc{n - 56}']
            return B.card(q, 0, '../', wk)
        if num in data.get('weekly', {}):  # 第 70 題起：週次檔的題目 id
            wk, q = weekq[data['weekly'][num]]
            return B.card(q, 0, '../', wk)
        if num in extra:
            q = dict(extra[num]); q.setdefault('id', f'pc{num}')
            return B.card(q, 0, '../', q.get('week', '2026-W49'))
        return None

    body, nav, total, ci = [], [], 0, 0
    grade = None
    for ch in data['chapters']:
        cards = []
        for num in ch['qs']:
            h = original(num)
            if not h:
                continue
            cards.append(set_num(h, num))
            for k, sq in enumerate(data['similar'].get(num, []), 1):
                q = dict(sq, id=f'pc{num}-s{k}', src=f'類似題（和第 {num} 題同一個觀念）')
                hh = B.card(q, 0, '../', '').replace('・📅 ', '').replace(' data-week=""', '')
                hh = hh.replace('<article class="card"', '<article class="card sim"', 1)
                cards.append(set_num(hh, f'{num}-{k}'))
        if not cards and not ch.get('table'):
            continue
        if ch['grade'] != grade:
            grade = ch['grade']
            gid = {'八上': 'g8a', '八下': 'g8b', '九上': 'g9a', '九下': 'g9b'}[grade]
            body.append(f'<section class="grade" id="{gid}"><h2>{grade}</h2></section>\n')
            nav.append(f'<span class="g">{grade}</span>')
        ci += 1
        n_orig = sum(1 for x in ch['qs'] if original(x))
        n_sim = len(cards) - n_orig
        cnt = f'錯題 {n_orig} 題＋類似題 {n_sim} 題' if n_orig else '目前沒有錯題，先熟讀重點'
        summ = ''
        if ch.get('key'):
            summ += f'<p class="keyline"><strong>重點：</strong>{e(ch["key"])}</p>'
        t = ch.get('table')
        if t:
            rows = ''.join('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in r) + '</tr>' for r in t['rows'])
            summ += (f'<h4>📊 {e(t["cap"])}</h4><div class="table-wrap"><table><tr>'
                     + ''.join(f'<th>{e(c)}</th>' for c in t['head']) + f'</tr>{rows}</table></div>')
            if t.get('note'):
                summ += f'<p>{e(t["note"])}</p>'
        body.append(f'<section class="sec-head" id="{ch["id"]}"><h3>{ch["grade"]} 第 {ch["no"]} 章　{e(ch["title"])}</h3>'
                    f'<p>{cnt}</p><p class="kw units">均一單元：{e("、".join(ch["units"]))}</p>'
                    + (f'<div class="summary">{summ}</div>' if summ else '') + '</section>\n')
        body += [c.rstrip('\n') + '\n' for c in cards]
        nav.append(f'<a href="#{ch["id"]}">{ch["no"]}. {e(ch["title"])}</a>')
        total += len(cards)
    head = s[:s.index('<header>')]
    head = re.sub(r'<!--PCJ-CSS-->.*?<!--/PCJ-CSS-->', '', head, flags=re.S)
    head = head.replace('</head>', CSS + '</head>', 1)
    tail = s[s.index('</main>'):]
    norig = sum(1 for ch in data['chapters'] for x in ch['qs'] if original(x))
    hdr = ('<header><h1>理化錯題</h1><p>依均一教育平台 八上 → 八下 → 九上 → 九下 的章節分類。每章先看「重點」和整理表，再做錯題；'
           f'每一題錯題後面都有 3 個類似題，練習同一個觀念。目前共 {norig} 題錯題＋{total - norig} 題類似題，合計 {total} 題。'
           '不會的題目先點「🧭 引導解題」，跟著提問一步一步想；選擇答案後立即顯示正確答案與詳解，作答完可下載錯題詳解 DOCX（含圖）。'
           '題號和 Google 文件「國中理化錯題本」的 理化-NN 相同。</p>'
           f'<nav class="jump">{"".join(nav)}</nav></header>\n'
           '<div class="bar"><button id="grade">結束作答並看整體成績</button><button class="download" id="downloadDocx" hidden>下載錯題詳解 DOCX</button>'
           f'<button class="secondary" id="reset">重新作答</button><span class="score" id="score">已作答 0 / {total}</span></div>\n<main>\n')
    open(PAGE, 'w', encoding='utf-8').write(head + hdr + ''.join(body) + tail)
    print('理化（均一章節）', norig, '錯題 +', total - norig, '類似題 =', total)


if __name__ == '__main__':
    main()
