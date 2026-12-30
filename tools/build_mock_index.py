#!/usr/bin/env python3
"""Build mock-exams/index.html from mock-exams/catalog.json (年度 → 冊數 → 科目)."""
import json, os
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mock-exams')
cat = json.load(open(os.path.join(root, 'catalog.json'), encoding='utf-8'))
ORDER = ['國文', '英文', '英文寫作', '寫作', '數學', '自然', '社會']
parts, nav = [], []
for y in cat['years']:
    yr = y['year']; nav.append(f'<a href="#y{yr}">{yr} 年</a>')
    parts.append(f'<h2 id="y{yr}">{yr} 年</h2>')
    rs = [r for r in y['ranges'] if r['items']]
    if not rs:
        parts.append('<p class="hint">準備中。</p>'); continue
    for r in rs:
        parts.append(f'<h3 id="y{yr}-{r["range"]}">{r["label"]}<span class="chip">{r["exam"]}</span></h3><div class="cards">')
        for it in sorted(r['items'], key=lambda i: ORDER.index(i['subject']) if i['subject'] in ORDER else 99):
            parts.append(f'<a class="card" href="./{it["href"]}"><span class="n">{it["n"]}</span><h3>{it["subject"]}</h3><p>{it["desc"]}</p><span class="go">開始作答 →</span></a>')
        parts.append('</div>')
# 英聽專區：歷屆會考與聽力模擬題（頁面在 GSATlevel456vocabulary 網站）
L = cat.get('listening')
if L:
    nav += ['<a href="#cap-listening">歷屆會考英聽</a>', '<a href="#cap-mock-listening">聽力模擬題</a>']
    for hid, title, key in (('cap-listening', '歷屆會考英聽', 'past'), ('cap-mock-listening', '會考聽力模擬題', 'mock')):
        parts.append(f'<h2 id="{hid}">{title}</h2><div class="cards">')
        parts += [f'<a class="card" href="{it["href"]}"><span class="n">{it["n"]}</span><h3>{it["title"]}</h3><p>{it["desc"]}</p><span class="go">開始作答 →</span></a>' for it in L[key]]
        parts.append('</div>')
html = f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="國中教育會考各科模擬考 115～110 年，依年度、冊數與科目線上作答"><title>各科模擬考（115～110 年）</title><link rel="stylesheet" href="./mock.css?v=20261219"></head><body>
<div class="shell topbar"><a class="back" href="../index.html">← 返回全科總覽</a><div class="crumbs"><a href="../index.html">全科總覽</a><span>／</span><span>各科模擬考</span></div></div>
<header class="shell hero"><p class="eyebrow">國中教育會考模擬測驗 · 年度 → 冊數 → 科目</p><h1>各科模擬考</h1><p>依年度與考試範圍（冊數）整理，每科一頁：題目文字化、圖表附原卷裁切圖，點選答案立即批改並看解析。依年度陸續上線。</p>
<nav class="jump">{"".join(nav)}</nav></header>
<main class="shell years">
{chr(10).join(parts)}
<p class="hint">各卷試題經授權整理上網，著作權屬原出版者，每頁標示來源。原卷未附答案者，答案與解析為本站自行整理，若與官方答案不同請以官方為準。</p>
</main></body></html>
'''
open(os.path.join(root, 'index.html'), 'w', encoding='utf-8').write(html)
print('mock index built')
