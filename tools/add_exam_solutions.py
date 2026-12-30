#!/usr/bin/env python3
"""python3 tools/add_exam_solutions.py [exam-solutions/<科>/<grade>/<page>.json ...]
把 exam-solutions/ 裡的逐步解題（引導提問 + 詳解步驟 + 解題關鍵）加進對應段考頁。不給參數就全部套用。可重跑。
原說明 addsol.py <page.html> <sol.json> : 把逐步解題（引導提問 + 詳解步驟 + 解題關鍵）加進段考頁每題卡片。可重跑。
sol.json: {"題號": {"g": [[提問, [選項...], 正解索引, 提示, 小結], ...], "s": ["步驟1", ...], "k": "解題關鍵"}}"""
import sys, re, json, html
e = html.escape
import glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def apply(page, solf):
    s = open(page, encoding='utf-8').read()
    sol = json.load(open(solf, encoding='utf-8'))
    n_done = 0
    for n, d in sol.items():
        m = re.search(r'<article class="card"[^>]*id="q%s"[^>]*>.*?</article>' % n, s, re.S)
        if not m:
            print('missing card', n); continue
        card = m.group(0)
        card = re.sub(r'\s*<details class="guide">.*?</details>', '', card, flags=re.S)
        steps = []
        for i, st in enumerate(d['g']):
            q, opts, k = st[0], list(st[1]), st[2]
            r = (int(n) + i) % len(opts)  # 固定輪轉，正解不會永遠排第一
            opts = opts[r:] + opts[:r]
            steps.append([q, opts, (k - r) % len(opts)] + list(st[3:]))
        g = json.dumps(steps, ensure_ascii=False)
        guide = f'\n  <details class="guide"><summary>🧭 引導解題：不會嗎？跟著提問一步一步想</summary><div class="gsteps" data-steps="{e(g)}"></div></details>'
        card = card.replace('\n  <div class="options">', guide + '\n  <div class="options">', 1)
        steps = '<br>'.join(e(x) for x in d['s'])
        fb = f'<p class="steps">{steps}</p><p class="key"><strong>解題關鍵：</strong>{e(d["k"])}</p>'
        card = re.sub(r'(<p class="answer-line">[^<]*</p>).*?(</div>\s*</article>)', lambda mm: mm.group(1) + fb + mm.group(2), card, flags=re.S)
        s = s[:m.start()] + card + s[m.end():]
        n_done += 1
    if '.gsteps' in s and '<details class="guide">' in s and 'guide-css' not in s and '.guide' not in s[:s.index('</head>')]:
        s = s.replace('</head>', '<style id="guide-css">.guide{margin:8px 0;border:1px dashed #9ab;border-radius:8px;padding:6px 10px;background:#f7fbff}.guide summary{cursor:pointer;font-weight:600}.steps{line-height:1.8}</style>\n</head>', 1)
    open(page, 'w', encoding='utf-8').write(s)
    print(page, 'solutions', n_done)


files = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, 'exam-solutions/*/*/*.json')))
for f in files:
    rel = os.path.relpath(os.path.abspath(f), os.path.join(ROOT, 'exam-solutions'))
    apply(os.path.join(ROOT, rel[:-5] + '.html'), f)
