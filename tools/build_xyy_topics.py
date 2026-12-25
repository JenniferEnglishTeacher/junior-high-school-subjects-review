#!/usr/bin/env python3
"""形音義「主題小單元」產生器

把書本 18 單元、國文錯題題庫、課堂提問新題重新依「字家族」和「意思」分組，產生：
  1. chinese/xing-yin-yi/topic-<代碼>.html
  2. index.html 裡 <!--TOPICS-START--> 到 <!--TOPICS-END--> 的小單元目錄
  3. 舊的 29 個小單元網址改成轉址頁，舊連結不會失效

資料都在 tools/xyy-topics/：
  units.txt           單元設定（標題、書本組別、一字多音、一字多義、認領的字）
  chars.txt           國字的意思；radicals.json 為部首
  new-questions.txt   課堂提問、同音字辨析等新題
  exam-questions.json 段考考古題
  old-units.json      舊 29 單元獨有的題目與轉址對照
  assign.txt          個別題目的指定歸類
書本題目讀 book-unit-XX.html，錯題讀 chinese/grade-7/first-midterm-wrong-questions.html，
所以錯題題庫更新後再執行一次，新錯題就會自動歸到對應的小單元：python3 tools/build_xyy_topics.py
"""
import collections, glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XYY = os.path.join(ROOT, 'chinese', 'xing-yin-yi')
SRC = os.path.join(ROOT, 'tools', 'xyy-topics')
BANK = os.path.join(ROOT, 'chinese', 'grade-7', 'first-midterm-wrong-questions.html')
VER = '20261225'
e = html.escape
HAN = re.compile(r'[\u3400-\u9fff]')


def read(*p):
    return open(os.path.join(*p), encoding='utf-8').read()


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def script_json(text, sid):
    return json.loads(re.search(r'<script[^>]*id="%s"[^>]*>(.*?)</script>' % sid, text, re.S).group(1))


def red(text, ch):
    return e(text).replace(ch, f'<span class="target-text">{ch}</span>')


# ---------- 讀設定 ----------
def load_units():
    units, shelf = [], None
    for ln in read(SRC, 'units.txt').split('\n'):
        if not ln or ln[0] == '#':
            continue
        if ln[0] == '@':
            sid, name = ln[1:].split('|')
            shelf = (sid, name)
            continue
        p = (ln.split('|') + [''] * 7)[:7]
        units.append(dict(id=p[0], title=p[1], sub=p[2], shape=p[3].split(), sound=p[4].split(),
                          mean=p[5].split(), extra=list(p[6]), shelf=shelf, parts=collections.OrderedDict(), week=set()))
    assert len({u['id'] for u in units}) == len(units), '單元代碼重複'
    return units


def load_chars():
    """回傳 書上字的意思 {字: 意思}，補充字 {字: (注音, 意思, 詞語)}"""
    book, extra = {}, {}
    for ln in read(SRC, 'chars.txt').split('\n'):
        if not ln or ln[0] == '#':
            continue
        p = ln.split('=')
        if len(p) == 4 and ' ' not in p[0] and re.match('[\u3105-\u3129]', p[1]):
            extra[p[0]] = tuple(p[1:])
            continue
        for item in ln.split():
            c, m = item.split('=')
            assert c not in book, c
            book[c] = m
    return book, extra


def load_new():
    """new-questions.txt → [(單元, 小標題, 出處, 題組種類, 本組字, 題目)]"""
    out, head, cur = [], None, None
    for ln in read(SRC, 'new-questions.txt').split('\n'):
        if not ln or ln[0] == '#':
            continue
        if ln[0] == '[':
            head = ln.strip('[]').split('|')
        elif re.fullmatch(r'm [\u3400-\u9fff]+', ln):
            cur = (*head, 'match', list(ln[2:]), [])
            out.append(cur)
        elif ln == 'q':
            cur = (*head, 'mcq', None, [])
            out.append(cur)
        else:
            stem, mid, note = ln.split('=')
            cur[5].append((stem, mid, note))
    return out


# ---------- 書本字表（直接取書本單元頁的表格列） ----------
def table_rows(page, section):
    m = re.search(r'<section class="panel" id="%s">.*?<tbody>(.*?)</tbody>' % section, page, re.S)
    rows = {}
    if not m:
        return rows
    for block in re.split(r'(?=<tr class="grp-start">)', m.group(1)):
        c = re.search(r'class="ch"[^>]*><span class="target-text">(.)</span>', block)
        if c:
            rows[c.group(1)] = block
    return rows


TIP_UNIT = {'螢': 'ying', '巠': 'jin', '歷': 'li', '辵': 'qu', '縷': 'lu', '豦': 'ju', '夾': 'xia'}
SHELF_SEC = {'shape': '形近、同音字填空', 'sound': '一字多音', 'mean': '一字多義', 'new': '課堂提問與補充題',
             'wrong': '錯題與考卷題', 'note': '詞語解釋', 'practice': '牛刀小試'}
SEC_DESC = {'shape': '每列一題：直接點詞語旁邊正確的字。', 'sound': '每個詞語都要選對「注音」和「字義」兩項才算答對。',
            'mean': '選出詞語中這個字的正確意思。', 'new': '整理自課堂提問和同音字辨析。', 'wrong': '來自錯題本和考卷，看看現在會不會了。',
            'note': '選出詞語的正確意思。', 'practice': '混合練習，檢查整個單元。'}


def main():
    units = load_units()
    U = {u['id']: u for u in units}
    meaning, extra = load_chars()
    radical = json.loads(read(SRC, 'radicals.json'))
    old = json.loads(read(SRC, 'old-units.json'))

    def add(uid, part, title, qs, typ='mcq', **kw):
        qs = list(qs)
        if qs:
            U[uid]['parts'].setdefault(part, []).append(dict(type=typ, title=title, questions=qs, **kw))

    # 指定歸類
    assign = []
    for ln in read(SRC, 'assign.txt').split('\n'):
        if ln and ln[0] != '#':
            uid, frag = ln.split('=')
            assert uid in U, uid
            assign += [(uid, f) for f in frag.split('|')]
    used = set()

    def forced(*texts):
        for uid, f in assign:
            if any(f in t for t in texts):
                used.add(f)
                return uid

    # 字 → 單元
    shape_home, poly_home, group_home = {}, {}, {}
    for u in units:
        for g in u['shape']:
            assert g not in group_home, g
            group_home[g] = u['id']
        for c in u['extra']:
            shape_home[c] = u['id']
        for c in u['sound'] + u['mean']:
            assert c not in poly_home, c
            poly_home[c] = u['id']

    pages = {n: read(XYY, f'book-unit-{n:02d}.html') for n in range(1, 18)}
    books = {n: {g['id']: g for g in script_json(p, 'unit-data')['groups']} for n, p in pages.items()}
    zy, words, srows, mrows, tips = {}, {}, {}, {}, collections.defaultdict(list)
    n_book = n_dup = 0

    # 1. 形近字
    where = []  # (完整詞語, 單元)
    for n, G in books.items():
        srows.update(table_rows(pages[n], 'sound'))
        mrows.update(table_rows(pages[n], 'meaning'))
        for tip in re.findall(r'<p class="tip">.*?</p>', pages[n], re.S):
            uid = next(v for k, v in TIP_UNIT.items() if f'「{k}」' in tip)
            tips[uid].append(tip)
        for gid, g in G.items():
            if g['type'] != 'match':
                continue
            uid = group_home[f'{n}-{int(gid[4:]) + 1}']
            for c in g['chars']:
                assert shape_home.setdefault(c, uid) == uid, c
                z = re.search(c + r'（([^）]+)）', g['questions'][0]['explanation'].split('同組字')[1])
                zy[c] = z.group(1)
            for q in g['questions']:
                words.setdefault(q['answer'], []).append(q['full'])
                where.append((q['full'], uid))
            add(uid, 'shape', '、'.join(g['chars']), g['questions'], 'match', chars=g['chars'])
    # 2. 多音、多義、注釋、牛刀小試
    notes, fills = collections.defaultdict(list), collections.defaultdict(list)
    for n, G in books.items():
        by = collections.OrderedDict()
        for q in G.get('s1-d', {'questions': []})['questions']:
            by.setdefault(q['ch'], []).append(q)
            where.append((q['word'], poly_home[q['ch']]))
        for c, qs in by.items():
            add(poly_home[c], 'sound', f'「{c}」的讀音和意思', qs, 'dual')
        by = collections.OrderedDict()
        for q in G['s2-q']['questions']:
            by.setdefault(q['source'].split('・')[1], []).append(q)
        for c, qs in by.items():
            add(poly_home[c], 'mean', f'「{c}」的意思', qs)
        for gid in ('s0-n', 's1-n', 's2-n'):
            for q in G.get(gid, {'questions': []})['questions']:
                w = re.search('「(.+?)」', q['prompt']).group(1)
                uid = forced(q['prompt']) or next((v for f, v in where if w in f or f in w), None)
                if not uid:
                    uid = next((poly_home[x['source'].split('・')[1]] for x in G['s2-q']['questions']
                                if w in (x['prompt'].split('的「')[0] + x['explanation']).replace('「', '').replace('」', '')), None)
                assert uid, w
                notes[uid].append(q)
        for gid in ('fill-0', 'fill-1', 'fill-2'):
            for q in G[gid]['questions']:
                c = q['answer'][0] if gid == 'fill-0' else re.search('「(.)\\1?」', q['prompt']).group(1)
                uid = shape_home[c] if gid == 'fill-0' else poly_home[c]
                fills[uid].append(q)
        n_book += sum(len(g['questions']) for k, g in G.items() if k != 'test')
    for q in old['questions']:
        fills[q['unit']].append({k: v for k, v in q.items() if k != 'unit'} | {'source': '小單元練習'})

    # 3. 新題
    n_new = 0
    for uid, title, src, typ, chars, qs in load_new():
        out = []
        for i, (stem, mid, note) in enumerate(qs):
            if typ == 'match':
                assert mid in chars and '□' in stem, stem
                full = stem.replace('□', mid)
                z = zy.get(mid) or extra[mid][0]
                sound = '' if '／' in z else f'的「{mid}」讀 {z}；'
                full_show = full.split('（')[0]
                out.append(dict(word=stem, full=full, answer=mid,
                                explanation=f'「{full_show}」{sound or "："}{note}<br>本組字：{"、".join(chars)}'))
            else:
                opts = mid.split('/')
                ans = [o[1:] for o in opts if o[0] == '*']
                opts = [o.lstrip('*') for o in opts]
                assert len(ans) == 1 and len(set(opts)) == 4, stem
                k = i % 4  # 正確答案平均分散在四個位置
                opts.remove(ans[0])
                opts.insert(k, ans[0])
                out.append(dict(prompt=stem, options=opts, answer=ans[0], explanation=note, source=src))
        n_new += len(out)
        name = title + ('（填字）' if typ == 'match' else '')
        add(uid, 'new', f'{src}｜{name}', out, typ, **({'chars': chars} if typ == 'match' else {}))
        if '12/25' in src:
            U[uid]['week'].add('12/25')
    exam = json.loads(read(SRC, 'exam-questions.json'))
    for y in ('113', '114'):
        add('dk', 'exam', f'{y} 學年 九上第二次段考', [q for q in exam if f'{y}學年' in q['source']])

    # 4. 錯題題庫
    n_bank = 0
    SEC_UNIT = {'一': 'yin', '二': 'xing', '三': 'yiz', '四': 'cy', '五': 'wf', '六': 'kw', '七': 'yd'}
    wrong = collections.defaultdict(collections.OrderedDict)
    for g in script_json(read(BANK), 'bank'):
        s = g['sec'][0]
        for it in g['items']:
            n_bank += 1
            text = it.get('word') or it['stem']
            uid = SEC_UNIT[s] if s in '四五六七' else None
            if '唐代詩人' in g['title']:
                uid = 'poet'
            if s in '一二三':
                uid = forced(text, text + it['ans'])
                if not uid:
                    marks = [m for m in re.findall('「([^」]+)」', text) if re.fullmatch(HAN, m)]
                    if s == '二':
                        c = it['ans'][0] if len(set(it['ans'])) == 1 else ''
                        uid = shape_home.get(c) or poly_home.get(c)
                    else:
                        c = marks[0] if marks else ''
                        uid = poly_home.get(c) or shape_home.get(c)
                uid = uid or SEC_UNIT[s]
            exp = e(it['exp'], quote=False).replace('　解題關鍵：', '<br>解題關鍵：')
            if it['kind'] == 'row':
                assert it['ans'] in it['opts'], text
                target = (re.findall('「([^」]+)」', text) or [''])[0]
                if s == '一':
                    p = f'選出「{target}」的正確讀音：{text}'
                elif s == '二':
                    p = f'哪一個字才對？{text}'
                elif target and len(target) == 1:
                    p = f'「{target}」在這裡是什麼意思？{text}'
                else:
                    p = f'「{text}」的意思是？'
                q = dict(prompt=p, options=it['opts'], answer=it['ans'], explanation=exp, source=it['src'])
            else:
                L = 'ABCDEFGH'
                assert it['ans'] in it['opts'], text
                assert not it.get('qfig') and not it.get('efig'), '有附圖的題目需要另外處理：' + text
                opts = [f'({L[i]}) {o}' for i, o in enumerate(it['opts'])]
                q = dict(stem=it['stem'], box=it['ctx'], table=[], after=[], options=opts,
                         answer=opts[it['opts'].index(it['ans'])], explanation=exp, source=it['src'])
            split = g['title'] if uid in ('cy', 'wf', 'poet', 'kw', 'yd') else ''
            wrong[uid].setdefault(split, []).append(q)
            if '12/18 課堂提問' in g['title']:
                U[uid]['week'].add('12/18')
    for uid, m in wrong.items():
        for t, qs in m.items():
            add(uid, 'wrong', re.sub(r'（2026-W\d+）', '', t) or '錯題本裡的題目', qs)
    miss = [f for _, f in assign if f not in used]
    if miss:
        print('提醒：assign.txt 這些片段沒有對到題目：', miss)
    for uid, qs in notes.items():
        seen, uniq = set(), []
        for q in qs:
            if q['prompt'] not in seen:
                seen.add(q['prompt'])
                uniq.append(q)
        n_dup += len(qs) - len(uniq)
        add(uid, 'note', '詞語解釋', uniq)
    for uid, qs in fills.items():
        add(uid, 'practice', '牛刀小試', qs)

    total = sum(len(g['questions']) for u in units for p in u['parts'].values() for g in p)
    assert total == n_book - n_dup + len(old['questions']) + n_new + len(exam) + n_bank, '有題目遺漏或重複'

    # ---------- 產生頁面 ----------
    cards = collections.OrderedDict()
    order = ['shape', 'sound', 'mean', 'new', 'exam', 'wrong', 'note', 'practice']
    for u in units:
        table, rows, chars = '', '', []
        groups = [list(books[int(a)][f's0-m{int(b) - 1}']['chars']) for a, b in (g.split('-') for g in u['shape'])]
        done = {c for g in groups for c in g}
        groups += [[c for c in extra if shape_home.get(c) == u['id'] and c not in done]]
        for g in groups:
            for i, c in enumerate(g):
                z, m = (zy[c], meaning[c]) if c in zy else extra[c][:2]
                w = words[c][:4] if c in words else extra[c][2].split('、')
                chars.append(c)
                rows += (f'<tr class="{"grp-start" if i == 0 else ""}"><td class="ch"><span class="target-text">{c}</span></td>'
                         f'<td class="zy">{z}</td><td>{radical[c]}部</td><td>{e(m)}</td><td>{"、".join(red(x, c) for x in w)}</td></tr>')
        if rows:
            table += ('<h3 class="group-title">相關的字放一起比</h3><div class="table-wrap"><table class="learn-table book-table"><thead><tr><th>國字</th><th>注音</th>'
                      f'<th>部首</th><th>意思</th><th>詞語</th></tr></thead><tbody>{rows}</tbody></table></div>')
        table += ''.join(tips[u['id']])
        for key, src, head in (('sound', srows, '<th>國字</th><th>注音</th><th>意思</th><th>詞語</th>'), ('mean', mrows, '<th>國字</th><th>意思</th><th>詞語</th>')):
            if u[key]:
                table += (f'<h3 class="group-title">{SHELF_SEC[key]}</h3><div class="table-wrap"><table class="learn-table book-table"><thead><tr>{head}</tr></thead>'
                          f'<tbody>{"".join(src[c] for c in u[key])}</tbody></table></div>')
                chars += u[key]
        chars = list(dict.fromkeys(chars))
        data, secs, jump, n = [], '', '', 0
        for part in order:
            gs = u['parts'].get(part)
            if not gs:
                continue
            name = '段考考古題' if part == 'exam' else SHELF_SEC[part]
            cnt = sum(len(g['questions']) for g in gs)
            n += cnt
            body = ''
            for i, g in enumerate(gs):
                gid = f'{part}-{i}'
                item = {'id': gid, 'type': g['type'], 'section': name, 'title': g['title']}
                if g['type'] == 'match':
                    item['chars'] = g['chars']
                item['questions'] = g['questions']
                data.append(item)
                body += f'<h3 class="group-title">{e(g["title"])}（{len(g["questions"])} 題）</h3><div class="question-list" data-group="{gid}"></div>'
            desc = '選出最適當的答案。' if part == 'exam' or u['shelf'][0] == 'mix' else SEC_DESC[part]
            secs += (f'<section class="panel" id="{part}"><div class="section-head"><div><h2>{name}</h2></div><p>{desc}本區 {cnt} 題。</p></div>{body}</section>')
            jump += f'<a href="#{part}">{name} {cnt} 題</a>'
        assert n, u['id']
        u['n'] = n
        if table:
            table = f'<section class="panel" id="table"><details class="notes ref" open><summary>先看比較表（作答時建議收起）</summary>{table}</details></section>'
        payload = json.dumps({'groups': data}, ensure_ascii=False).replace('</', '<\\/')
        write(os.path.join(XYY, f'topic-{u["id"]}.html'),
              '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
              f'<meta name="description" content="國中國文形音義：{e(u["title"])}"><title>{e(u["title"])}｜形音義比較</title>'
              f'<link rel="stylesheet" href="./styles.css"><link rel="stylesheet" href="./book.css?v={VER}"></head><body>\n'
              '<div class="shell topbar"><a class="back" href="./index.html#topics">← 返回主題小單元</a><div class="crumbs"><a href="../../index.html">全科總覽</a><span>／</span>'
              f'<a href="./index.html">形音義</a><span>／</span><span>{e(u["shelf"][1])}</span></div></div>\n'
              f'<header class="shell hero topic-hero"><p class="eyebrow">主題小單元</p><h1>{e(u["title"])}</h1><p>{e(u["sub"])}。每一區做完就可以下載錯題詳解，不必一次做完全部。</p>'
              '<div class="student"><label for="studentName">學生姓名</label><input id="studentName" type="text" autocomplete="name" placeholder="請先輸入姓名才能作答"><span class="student-hint">輸入姓名後開始作答</span></div>'
              f'<div class="stats"><span class="pill">全部 {n} 題</span></div><nav class="jump">{jump}</nav></header>\n'
              f'<main class="shell">{table}{secs}\n<div id="score" class="score"><span></span><button id="resetQuiz" class="reset" type="button">重新作答</button></div></main>\n'
              f'<footer class="shell">國中國文 · 形音義比較 · 主題小單元</footer><script id="unit-data" type="application/json">{payload}</script>'
              '<script src="../../shared/mistake-docx.js?v=20261111e"></script><script src="./book.js?v=20261111e"></script><script src="../../shared/moe-dict.js?v=20261116" defer></script>\n</body></html>\n')
        blob = [u['title'], u['sub'], *chars, *sorted({z for c in chars for z in [zy.get(c) or extra.get(c, [''])[0]] if z})]
        for p in u['parts'].values():
            for g in p:
                for q in g['questions']:
                    blob.append(q.get('full') or (q.get('word', '') + q.get('zy', '')) or q.get('prompt') or '')
        search = ' '.join(dict.fromkeys(re.sub(r'[「」]|^請?選出.*?[：:]|^哪一個字才對？|的意思是？|是什麼意思？', '', b) for b in blob if len(b) < 60))
        tag = ''.join(f'<span class="week">{w} 內容</span>' for w in sorted(u['week']))
        cards.setdefault(u['shelf'], []).append(
            f'<a class="unit-card topic-card" href="./topic-{u["id"]}.html" data-week="{" ".join(sorted(u["week"]))}" data-search="{e(search)}">'
            f'<h4>{e(u["title"])}</h4><p>{e(u["sub"])}</p>{tag}<span class="go">{n} 題 →</span></a>')

    # ---------- 目錄 ----------
    buttons = '<button class="filter tfilter active" data-f="all">全部</button><button class="filter tfilter" data-f="week">12/18、12/25 內容</button>'
    shelves = ''
    for (sid, name), cs in cards.items():
        short = re.sub(r'^.、', '', name).replace(' 開頭的字家族', '').replace('（依意思分組）', '')
        buttons += f'<button class="filter tfilter" data-f="{sid}">{e(short)}</button>'
        shelves += f'<section class="shelf" data-shelf="{sid}"><h3>{e(name)}</h3><div class="unit-grid">{"".join(cs)}</div></section>'
    idx_path = os.path.join(XYY, 'index.html')
    idx = read(idx_path)
    block = (f'<!--TOPICS-START--><section class="panel" id="topics"><div class="section-head"><div><p class="eyebrow">TOPICS</p><h2>主題小單元</h2></div><p id="resultText">目前顯示 {len(units)} 個小單元</p></div>'
             '<div class="tools topic-tools"><input id="search" class="search" type="search" placeholder="輸入國字、注音或詞語，例如：幡然悔悟、覆、ㄐㄧˊ" aria-label="搜尋主題小單元">'
             f'<div class="filters">{buttons}</div></div>{shelves}<div id="empty" class="empty">找不到符合條件的小單元，請改用其他國字、注音或詞語搜尋。</div></section><!--TOPICS-END-->')
    if '<!--TOPICS-START-->' in idx:
        idx = re.sub(r'<!--TOPICS-START-->.*?<!--TOPICS-END-->', lambda _: block, idx, flags=re.S)
    else:
        a = idx.index('<!--BOOK-START-->')
        b = idx.index('<!--BOOK-END-->') + len('<!--BOOK-END-->')
        end = idx.index('</main>')
        idx = idx[:a] + block + idx[a:b] + idx[end:]
    write(idx_path, re.sub(r'<span class="tcount">\d+</span>', f'<span class="tcount">{len(units)}</span>', idx))

    # ---------- 舊網址轉址 ----------
    for name, uid in old['redirects'].items():
        write(os.path.join(XYY, name + '.html'),
              f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="0;url=./topic-{uid}.html">'
              f'<title>{e(U[uid]["title"])}｜形音義比較</title><link rel="canonical" href="./topic-{uid}.html"></head><body><p>這個小單元已經併入 <a href="./topic-{uid}.html">{e(U[uid]["title"])}</a>。</p></body></html>\n')
    for f in glob.glob(os.path.join(XYY, 'topic-*.html')):
        if os.path.basename(f)[6:-5] not in U:
            os.remove(f)
    print(f'{len(units)} 個小單元，{total} 題（新題 {n_new}、段考 {len(exam)}、錯題 {n_bank}）')
    print(' '.join(f'{u["id"]}:{u["n"]}' for u in units))


if __name__ == '__main__':
    main()
