#!/usr/bin/env python3
"""把 <科>/huikao-past/bank.json 的圖片題拼成大圖，方便人工（或 Claude）看圖判斷每題屬於哪一章。

用法：python3 tools/past_contact_sheet.py science 生物 /tmp/sheets
      參數＝題庫資料夾 分類(cat，可用逗號多個) 輸出資料夾。需要 pillow。
"""
import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
folder, cats, out = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
os.makedirs(out, exist_ok=True)
base = os.path.join(ROOT, folder, 'huikao-past')
qs = [q for q in json.load(open(os.path.join(base, 'bank.json'), encoding='utf-8'))['questions'] if q['cat'] in cats and q.get('imgs')]
W, H, COLS = 620, 1500, 3
cells = []
for q in qs:
    ims = [Image.open(os.path.join(base, p)).convert('RGB') for p in q['imgs']]
    ims = [i.resize((W - 10, max(1, round(i.height * (W - 10) / i.width)))) if i.width > W - 10 else i for i in ims]
    c = Image.new('RGB', (W, sum(i.height for i in ims) + 26), 'white')
    ImageDraw.Draw(c).text((4, 4), f'## {q["id"]}', fill='red', font_size=18)
    y = 24
    for i in ims:
        c.paste(i, (4, y)); y += i.height
    cells.append(c)
page = Image.new('RGB', (W * COLS, H), 'white'); col = y = n = 0
def flush():
    global page, col, y, n
    n += 1; page.save(os.path.join(out, f'{n:02d}.jpg'), quality=80); page = Image.new('RGB', (W * COLS, H), 'white'); col = y = 0
for c in cells:
    if y and y + c.height > H:
        col += 1; y = 0
        if col == COLS:
            flush()
    page.paste(c, (col * W, y)); y += c.height + 6
flush()
print(len(cells), '題 →', n, '張')
