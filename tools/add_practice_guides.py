#!/usr/bin/env python3
"""把「引導解題」放進題庫練習卷的頁面。

    python3 tools/add_practice_guides.py math
    python3 tools/add_practice_guides.py physics-chemistry

讀 chapter-data/<科>/guides.json 裡編號是「卷名#q題號」的引導（格式和會考題的引導相同：
[[提問, [選項…], 正解索引, 提示, 這一步的算式], …]），放進 <科>/practice/<卷名>.html 的題目下面。
可以重複執行，舊的引導會換成新的。章節頁由 build_chapters.py 讀同一份 guides.json。
"""
import json, os, re, sys
from build_chapters import ROOT, guide_html

ASSETS = ('<link rel="stylesheet" href="../../shared/practice-guide.css?v=20261227">'
          '<script src="../../shared/practice-guide.js?v=20261227" defer></script>')


def main(sub):
    guides = json.load(open(os.path.join(ROOT, 'chapter-data', sub, 'guides.json'), encoding='utf-8'))
    pages = {}
    for ref, steps in guides.items():
        page, sep, qid = ref.partition('#')
        if sep:
            pages.setdefault(page, {})[qid] = steps
    total = 0
    for page, qs in pages.items():
        path = os.path.join(ROOT, sub, 'practice', page + '.html')
        if not os.path.exists(path):
            print(f'  • 找不到 {sub}/practice/{page}.html')
            continue
        html = open(path, encoding='utf-8').read()
        html = re.sub(r'<details class="guide">.*?</details>', '', html, flags=re.S).replace(ASSETS, '')
        parts = re.split(r'(?=<div class="q")', html)
        found = set()
        for i, part in enumerate(parts):
            m = re.match(r'<div class="q"[^>]*\bid="(q\d+)"', part)
            if not m or m[1] not in qs:
                continue
            at = min((x for x in (part.find('<div class="opts'), part.find('<details class="sol"')) if x > 0), default=-1)
            if at < 0:
                continue
            parts[i] = part[:at] + guide_html(qs[m[1]]) + part[at:]
            found.add(m[1])
        for q in sorted(set(qs) - found):
            print(f'  • {page} 找不到 {q}')
        html = ''.join(parts).replace('</head>', ASSETS + '</head>', 1)
        open(path, 'w', encoding='utf-8').write(html)
        total += len(found)
    print(f'{sub}：{len(pages)} 份卷、{total} 題加上引導解題')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
