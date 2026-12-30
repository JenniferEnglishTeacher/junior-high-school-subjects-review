#!/usr/bin/env python3
"""各科章節頁產生器：影片（依觀看次數）→ 重點整理 → 會考歷屆試題＋錯題

    python3 tools/build_chapters.py biology            產生 chapters/biology/*.html
    python3 tools/build_chapters.py biology --verify   先向 YouTube oEmbed 確認影片存在、頻道正確，再產生
    python3 tools/build_chapters.py --all

每科只動自己的 chapter-data/<科>/ 和 chapters/<科>/。資料格式與步驟見 chapter-data/README.md。
需要：pip install beautifulsoup4 lxml
"""
import concurrent.futures as cf, glob, html, json, math, os, re, sys, time, urllib.parse, urllib.request
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapter-data')
e = lambda s: html.escape(str(s), quote=True)
L = 'ABCDEFGH'
VER = '20261226b'
SUBJECTS = ['chinese', 'english', 'math', 'geography', 'history', 'civics', 'biology', 'physics-chemistry', 'earth-science']


def load(*p, default=None):
    f = os.path.join(*p)
    if not os.path.exists(f):
        return default
    with open(f, encoding='utf-8') as fh:
        return json.load(fh)


# ───────────── 重點整理：簡易標記 → HTML（語法見 chapter-data/README.md） ─────────────
def inline(s):
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    return re.sub(r'==(.+?)==', r'<mark>\1</mark>', s)


def w_flow(arg):
    parts = re.split(r'\s*→\s*', arg)
    return '<div class="flow">' + '<i>→</i>'.join(f'<span>{inline(p)}</span>' for p in parts) + '</div>'


def w_cycle(arg):
    title, _, rest = arg.rpartition('::')
    it = [x.strip() for x in rest.split('→') if x.strip()]
    n, R, cx, cy = len(it), 118, 320, 165
    out = []
    pos = [(cx + 1.75 * R * math.sin(2 * math.pi * i / n), cy - R * math.cos(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        a0 = 2 * math.pi * (i + .34) / n; a1 = 2 * math.pi * (i + .66) / n
        p = lambda a: (cx + 1.75 * R * math.sin(a), cy - R * math.cos(a))
        (x0, y0), (x1, y1) = p(a0), p(a1); a2 = a1 - .06; (x2, y2) = p(a2)
        ang = math.degrees(math.atan2(y1 - y2, x1 - x2))
        out.append(f'<path d="M{x0:.0f},{y0:.0f} A{1.75*R:.0f},{R} 0 0 1 {x1:.0f},{y1:.0f}" fill="none" stroke="var(--c2)" stroke-width="3"/>'
                   f'<path d="M-9,-6 L4,0 L-9,6z" fill="var(--c2)" transform="translate({x1:.0f},{y1:.0f}) rotate({ang:.0f})"/>')
    for (x, y), t in zip(pos, it):
        ls = t.split('／'); w = max(len(re.sub(r'[ -~]', '', l)) * 16 + len(re.findall(r'[ -~]', l)) * 9 for l in ls) + 24; h = 22 * len(ls) + 14
        out.append(f'<rect x="{x-w/2:.0f}" y="{y-h/2:.0f}" width="{w}" height="{h}" rx="12" fill="var(--c0)" stroke="var(--c1)" stroke-width="2"/>')
        out += [f'<text x="{x:.0f}" y="{y-h/2+7+22*k+15:.0f}" text-anchor="middle" font-size="16" font-weight="700" fill="var(--c2)">{e(l)}</text>' for k, l in enumerate(ls)]
    if title:
        out.append(f'<text x="{cx}" y="{cy+6}" text-anchor="middle" font-size="18" font-weight="900" fill="var(--ink)">{e(title.strip())}</text>')
    return f'<figure class="fig"><svg viewBox="0 0 640 330" role="img" aria-label="{e(title or "循環圖")}">{"".join(out)}</svg></figure>'


def w_bars(arg):
    title, _, rest = arg.rpartition('::')
    rows = [r.rsplit(':', 1) for r in rest.split(',')]
    num = lambda v: float(re.sub(r'[^\d.]', '', v) or 0)
    top = max(num(v) for _, v in rows) or 1
    return ('<figure class="bars">' + (f'<figcaption>{inline(title.strip())}</figcaption>' if title else '') +
            ''.join(f'<div><span>{inline(k.strip())}</span><b style="--w:{num(v)/top*100:.1f}%"></b><em>{e(v.strip())}</em></div>' for k, v in rows) + '</figure>')


def w_pyramid(arg):
    title, _, rest = arg.rpartition('::')
    it = [x.strip() for x in rest.split('|')]; n = len(it); H = 52
    out = []
    for i, t in enumerate(it):
        w0, w1 = 60 + 480 * i / n, 60 + 480 * (i + 1) / n; y = 8 + i * H
        out.append(f'<path d="M{320-w0/2:.0f},{y} L{320+w0/2:.0f},{y} L{320+w1/2:.0f},{y+H-4} L{320-w1/2:.0f},{y+H-4}z" fill="var(--c0)" stroke="var(--c1)" stroke-width="2"/>'
                   f'<text x="320" y="{y+30}" text-anchor="middle" font-size="16" font-weight="700" fill="var(--c2)">{e(t)}</text>')
    cap = f'<figcaption>{inline(title.strip())}</figcaption>' if title else ''
    return f'<figure class="fig"><svg viewBox="0 0 640 {n*H+14}" role="img" aria-label="{e(title or "金字塔圖")}">{"".join(out)}</svg>{cap}</figure>'


def include(path, sid):
    s = BeautifulSoup(open(os.path.join(ROOT, path), encoding='utf-8').read(), 'html.parser')
    sec = s.find(id=sid)
    if not sec:
        raise SystemExit(f'include 找不到 {path}#{sid}')
    if sec.h2:
        sec.h2.decompose()
    base = os.path.dirname(path)
    for im in sec.find_all('img'):
        if not re.match(r'https?:|data:', im['src']):
            im['src'] = '../../' + os.path.normpath(os.path.join(base, im['src']))
    return sec.decode_contents().strip()


WIDGET = {'flow': w_flow, 'cycle': w_cycle, 'bars': w_bars, 'pyramid': w_pyramid}


def notes(path):
    """回傳 (html, [小節標題])"""
    if not os.path.exists(path):
        return '', []
    lines = open(path, encoding='utf-8').read().split('\n') + ['']
    out, heads, i, opened = [], [], 0, False
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1; continue
        if ln.startswith('# '):
            if opened:
                out.append('</section>')
            heads.append(ln[2:]); opened = True
            out.append(f'<section class="note" id="s{len(heads)}"><h2><span class="no">{len(heads)}</span>{inline(ln[2:])}</h2>')
        elif ln.startswith('## '):
            out.append(f'<h3>{inline(ln[3:])}</h3>')
        elif ln.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i += 1
            n = len(rows[0])
            bad = [r for r in rows if len(r) != n]
            if bad:
                raise SystemExit(f'{path}：表格欄數不一致 {bad[0]}')
            out.append('<div class="tbl"><table><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in rows[0]) + '</tr>' +
                       ''.join('<tr>' + ''.join(f'<td{" class=k" if k == 0 else ""}>{inline(c)}</td>' for k, c in enumerate(r)) + '</tr>' for r in rows[1:]) + '</table></div>')
            continue
        elif re.match(r'- |\d+\. ', ln):
            tag = 'ul' if ln.startswith('- ') else 'ol'; items = []
            while i < len(lines) and re.match(r'- |\d+\. ', lines[i]):
                items.append(re.sub(r'^(- |\d+\. )', '', lines[i])); i += 1
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
            continue
        elif ln.startswith('! '):
            out.append(f'<div class="trap"><strong>易錯：</strong>{inline(ln[2:])}</div>')
        elif ln.startswith('? '):
            out.append(f'<div class="tip"><strong>記法／例子：</strong>{inline(ln[2:])}</div>')
        elif ln.startswith('= '):
            out.append(f'<div class="formula">{inline(ln[2:])}</div>')
        elif ln.startswith('~ '):
            tl = []
            while i < len(lines) and lines[i].startswith('~ '):
                a, _, b = lines[i][2:].partition('|'); tl.append(f'<li><b>{inline(a.strip())}</b>　{inline(b.strip())}</li>'); i += 1
            out.append('<ul class="tl">' + ''.join(tl) + '</ul>')
            continue
        elif ln.startswith('@include '):
            p, _, sid = ln[9:].strip().partition('#'); out.append(include(p, sid))
        elif ln.startswith('@'):
            k, _, arg = ln[1:].partition(' ')
            out.append(WIDGET[k](arg.strip()))
        elif ln.startswith('<'):
            buf = []
            while i < len(lines) and lines[i].strip():
                buf.append(lines[i]); i += 1
                if buf[-1].rstrip().endswith('</figure>'):
                    break  # 圖後面緊接的表格或條列仍照標記處理
            out.append('\n'.join(buf)); continue
        else:
            out.append(f'<p>{inline(ln)}</p>')
        i += 1
    if opened:
        out.append('</section>')
    return '\n'.join(out), heads


# ───────────── 影片 ─────────────
def catalog():
    chans = {k: v for k, v in load(DATA, 'youtube', 'channels.json').items() if not k.startswith('_')}
    vids = {}
    for k in chans:
        d = load(DATA, 'youtube', k + '.json')
        for v in (d or {}).get('videos', []):
            old = vids.get(v['id'])
            if not old or (old['v'] is None and v['v'] is not None):
                vids[v['id']] = {**v, 'channel': d['channel'], 'key': k, 'read_at': d['read_at']}
    return chans, vids


def verify(sub, ids):
    path = os.path.join(DATA, sub, 'verified.json')
    ok = load(path, default={})
    def one(vid):
        u = 'https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(f'https://www.youtube.com/watch?v={vid}', safe='')
        try:
            d = json.load(urllib.request.urlopen(u, timeout=20))
            return vid, {'title': d['title'], 'author': d['author_name'], 'checked': time.strftime('%Y-%m-%d')}
        except Exception as ex:
            print('  ✗ 影片無法確認，請換掉：', vid, ex)
            return vid, None
    with cf.ThreadPoolExecutor(4) as ex:
        ok.update({v: r for v, r in ex.map(one, [v for v in ids if v not in ok]) if r})
    json.dump(ok, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    return ok


def views(v):
    if v is None:
        return ''
    if v >= 10000:
        return f'約 {v/10000:.1f}'.rstrip('0').rstrip('.') + ' 萬次觀看'
    return f'約 {v:,} 次觀看'


def dur(s):
    if not s:
        return ''
    s = int(s); h, m, x = s // 3600, s % 3600 // 60, s % 60
    return f'{h}:{m:02d}:{x:02d}' if h else f'{m}:{x:02d}'


def video_cards(ids, pinned, cat, ok, warn, top=None):
    rows = []
    for vid in dict.fromkeys(ids):
        c, o = cat.get(vid), ok.get(vid)
        if not o:
            warn(f'影片 {vid} 沒有通過 --verify，已略過'); continue
        if not c:
            warn(f'影片 {vid} 不在指定頻道的清單裡，已略過'); continue
        rows.append({'id': vid, 'title': o['title'], 'ch': o['author'], 'v': c['v'], 's': c['s']})
    rows.sort(key=lambda r: -(r['v'] if r['v'] is not None else -1))
    if top:
        rows = rows[:top]
    pins = [{'id': p['id'], 'title': ok[p['id']]['title'], 'ch': ok[p['id']]['author'], 'v': None, 's': None, 'note': p.get('note', '老師指定')}
            for p in pinned if p['id'] in ok]
    out = []
    for i, r in enumerate(pins + rows):
        rank = r.get('note') or f'第 {i - len(pins) + 1} 名'
        meta = '・'.join(x for x in (r['ch'], views(r['v']), dur(r['s'])) if x)
        out.append(f'<article class="vid"><button class="play" data-v="{r["id"]}" aria-label="播放：{e(r["title"])}">'
                   f'<img src="https://i.ytimg.com/vi/{r["id"]}/hqdefault.jpg" alt="" loading="lazy"><span class="rank">{e(rank)}</span><span class="tri">▶</span></button>'
                   f'<h3>{e(r["title"])}</h3><p>{e(meta)}　<a href="https://www.youtube.com/watch?v={r["id"]}" target="_blank" rel="noopener">在 YouTube 開啟</a></p></article>')
    return ''.join(out), len(out)


# ───────────── 題目 ─────────────
def guide_html(steps):
    return ('<details class="guide"><summary>🧭 引導解題：不會嗎？跟著提問一步一步想</summary>'
            f'<div class="gsteps" data-steps="{e(json.dumps(steps, ensure_ascii=False))}"></div></details>') if steps else ''


def qcard(kind, src, ans, opts, body, fb, guide='', topic=''):
    """opts：選項 HTML 清單；空字串表示看圖作答"""
    letters = all(not o for o in opts)
    btn = ''.join(f'<button class="opt" data-k="{L[i]}"><span class="L">({L[i]})</span>' + (f'<span>{o}</span>' if o else '') + '</button>' for i, o in enumerate(opts))
    return (f'<article class="q {kind}" data-ans="{ans}"><div class="src">{e(src)}</div>' + (f'<h3>{e(topic)}</h3>' if topic else '') + body + guide +
            f'<div class="opts{" row" if letters else ""}">{btn}</div><div class="fb"><p class="ans"></p>{fb}</div></article>')


class Past:
    def __init__(self, folder):
        self.f = folder
        b = load(ROOT, folder, 'bank.json')
        self.q = {q['id']: q for q in b['questions']}
        self.g = {g['id']: g for g in b.get('groups', [])}

    def figs(self, imgs, cls='fig'):
        return ''.join(f'<img class="{cls}" src="../../{self.f}/{s}" alt="試題圖" loading="lazy">' for s in imgs or [])

    def card(self, qid, guides, seen):
        q = self.q[qid]; pre = ''
        if q.get('group') and q['group'] not in seen and q['group'] in self.g:
            seen.add(q['group']); g = self.g[q['group']]
            txt = self.figs(g['imgs']) if g.get('imgs') else ''.join(f'<p>{e(t)}</p>' for t in g.get('text', '').split('\n'))
            pre = f'<div class="passage"><b>{g["year"]} 年會考題組（第 {g["rng"][0]}～{g["rng"][1]} 題）閱讀材料</b>{txt}</div>'
        fig = q.get('fig', not q.get('stem'))
        body = (self.figs(q['imgs']) + '<p class="hint">請看圖作答，點選下方答案代號</p>') if fig else f'<p class="stem">{e(q["stem"])}</p>'
        opts = [''] * 4 if fig else [e(o) for o in q['opts']]
        fb = (f'<p class="exp">{e(q["exp"])}</p>' if q.get('exp') else '') + self.figs(q.get('eimgs'))
        return pre + qcard('past', f'{q["year"]} 年會考 第 {q["n"]} 題', L[q['ans']], opts, body, fb, guide_html(guides.get(qid)))


def fix_src(node, base):
    for im in node.find_all('img'):
        s = im['src']
        if not re.match(r'https?:|data:', s):
            im['src'] = '../../' + os.path.normpath(os.path.join(base, s)).lstrip('./')
        im['loading'] = 'lazy'


class Wrong:
    """既有的 <科>/wrong-questions.html（手寫＋wrong-bank 自動產生的都在裡面）"""
    def __init__(self, path):
        self.path = path
        s = BeautifulSoup(open(os.path.join(ROOT, path), encoding='utf-8').read(), 'lxml')
        self.q = {a['id']: a for a in s.select('article.card')}

    kind = 'wrong'

    def src(self, a):
        return '錯題｜' + a.select_one('.source').get_text(strip=True)

    def card(self, qid, guides, seen):
        a = BeautifulSoup(str(self.q[qid]), 'html.parser').article
        fix_src(a, os.path.dirname(self.path))
        src = self.src(a)
        opts = [o.find_all('span')[-1].decode_contents() for o in a.select('.options .option')]
        body = ''
        for c in a.find_all(recursive=False):
            cl = c.get('class', [])
            if 'q-head' in cl or 'options' in cl or 'feedback' in cl or 'guide' in cl:
                continue
            body += str(c)
        g = a.select_one('details.guide')
        fb = a.select_one('.feedback')
        for x in fb.select('.answer-line'):
            x.decompose()
        return qcard(self.kind, src, a['data-answer'], opts, body, fb.decode_contents(),
                     str(g) if g else guide_html(guides.get(qid)), a.h2.get_text(strip=True) if a.h2 else '')


class WrongMulti(Wrong):
    """錯題來自好幾個檔案（地科：自己的錯題頁＋理化、地理錯題中屬於地科的題目）"""
    def __init__(self, paths):
        self.parts = [Wrong(p) for p in paths]
        self.q = {}
        for x in self.parts:
            assert not set(self.q) & set(x.q), '錯題編號重複'
            self.q.update(x.q)

    def card(self, qid, guides, seen):
        return next(x for x in self.parts if qid in x.q).card(qid, guides, seen)


class ExamPaper(Wrong):
    """整份段考卷、總複習卷的網頁（題目格式和錯題頁相同）。編號：civics/grade-9/second-midterm-renai113.html#q3"""
    kind = 'exam'

    def __init__(self, path, title):
        super().__init__(path)
        self.title = title

    def src(self, a):
        return f'{self.title} 第 {int(re.sub(r"[^0-9]", "", a["id"]))} 題'


def stem_key(card):
    return re.sub(r'\W', '', card.select_one('.stem').get_text()) if card.select_one('.stem') else ''


class WrongChinese:
    """國文錯題題庫 JSON。編號：<群組 id>#<從 0 起算的序號>；只寫 <群組 id> 代表整組"""
    def __init__(self, path):
        s = open(os.path.join(ROOT, path), encoding='utf-8').read()
        self.q = {}
        self.groups = {}
        for g in json.loads(re.search(r'id="bank">(.*?)</script>', s, re.S).group(1)):
            self.groups[g['id']] = [f'{g["id"]}#{i}' for i in range(len(g['items']))]
            for i, it in enumerate(g['items']):
                self.q[f'{g["id"]}#{i}'] = {**it, 'gt': g['title']}

    def card(self, qid, guides, seen):
        q = self.q[qid]
        body = ('<div class="context">' + ''.join(f'<p>{e(t)}</p>' for t in q.get('ctx') or []) + '</div>') if q.get('ctx') else ''
        body += f'<p class="stem">{e(q["stem"]) if q["kind"] == "mcq" else "選出正確答案：" + e(q["word"])}</p>'
        return qcard('wrong', f'錯題｜{q.get("src") or q["gt"]}', L[q['opts'].index(q['ans'])], [e(o) for o in q['opts']], body,
                     f'<p class="exp">{e(q["exp"])}</p>', guide_html(guides.get(qid)))


class Mock:
    """模擬考頁。編號：113/1-4/science#q12"""
    def __init__(self):
        self.pages = {}
        self.names = {it['href'][:-5]: (y['year'], r['exam']) for y in load(ROOT, 'mock-exams', 'catalog.json')['years'] for r in y['ranges'] for it in r['items'] if it.get('href')}

    @staticmethod
    def group(q):
        """題組的選文、圖、表：往前跳過同組題目，取第一題前面那一段。回傳（元素, 第一題 id）"""
        def tag_before(x):
            x = x.previous_sibling
            while x is not None and not getattr(x, 'name', None):
                x = x.previous_sibling
            return x
        is_q = lambda x: 'q' in x.get('class', [])
        first, x = q, tag_before(q)
        while x is not None and is_q(x):
            first, x = x, tag_before(x)
        run = []
        while x is not None and not is_q(x) and x.name in ('p', 'div', 'figure', 'table', 'ul', 'ol', 'img', 'blockquote') and 'section-head' not in x.get('class', []):
            run.insert(0, x); x = tag_before(x)
        if all('hint' in x.get('class', []) for x in run):
            run = []  # 只有聽力之類的作答說明
        return run, first.get('id')

    def card(self, ref, guides, seen):
        page, _, qid = ref.partition('#')
        if page not in self.pages:
            self.pages[page] = BeautifulSoup(open(os.path.join(ROOT, 'mock-exams', page + '.html'), encoding='utf-8').read(), 'lxml')
        q = self.pages[page].find(id=qid)
        base = os.path.join('mock-exams', os.path.dirname(page)); pre = ''
        run, first = self.group(q); n = int(re.sub(r'\D', '', qid))
        if run and (page, first) not in seen:
            m = re.search(r'(?<!\d)(\d{1,2})\s*(?:[～~\-－–—至到]|、)\s*第?\s*(\d{1,2})(?!\d)\s*題?', ''.join(x.get_text() for x in run)[:80])
            # 開頭寫的題號範圍要從第一題開始才算數（避免把時間、日期當成題號）
            if not m or int(m.group(1)) != int(re.sub(r'\D', '', first)) or n <= int(m.group(2)):
                seen.add((page, first)); p = BeautifulSoup('<div class="passage">' + ''.join(x.decode_contents() if 'passage' in x.get('class', []) else str(x) for x in run) + '</div>', 'html.parser')
                fix_src(p, base); pre = str(p)
        q = BeautifulSoup(str(q), 'html.parser').div; fix_src(q, base)
        for im in q.find_all('img'):
            im['class'] = 'fig'
        stem = q.select_one('.q-top'); num = stem.select_one('.num'); num and num.decompose()
        y, ex = self.names.get(page, (page.split('/')[0], ''))
        fb = q.select_one('.fb'); [x.decompose() for x in fb.select('.ans')]
        opts = [o.find_all('span', recursive=False)[-1].decode_contents() if len(o.find_all('span', recursive=False)) > 1 else '' for o in q.select('.opts .opt')]
        return pre + qcard('mock', f'模擬考｜{y} 年 {ex} 第 {re.sub(chr(92)+"D", "", qid)} 題', q['data-ans'], opts, stem.decode_contents(), fb.decode_contents(), guide_html(guides.get(ref)))


class Practice:
    """題庫練習卷（math/practice、physics-chemistry/practice 等）。編號：g7a-2-2#q3。選擇題可以批改；非選擇題和題組只附答案與解析。"""
    def __init__(self, folder):
        self.f, self.pages = folder, {}
        self.t = {s['slug']: s['title'] for s in load(ROOT, folder, 'sets.json')}

    def key(self, ref):
        """同一題出現在不同卷：用題幹文字去重"""
        return re.sub(r'\s+', '', self.q(ref).select_one('.stem').get_text())

    def q(self, ref):
        page, _, qid = ref.partition('#')
        if page not in self.pages:
            self.pages[page] = BeautifulSoup(open(os.path.join(ROOT, self.f, page + '.html'), encoding='utf-8').read(), 'lxml')
        return self.pages[page].find(id=qid)

    def card(self, ref, guides, seen):
        page, _, qid = ref.partition('#')
        q = BeautifulSoup(str(self.q(ref)), 'html.parser').div; fix_src(q, self.f)
        src = f'練習卷｜{self.t.get(page, page)} 第 {re.sub(chr(92)+"D", "", qid)} 題'
        stem = q.select_one('.stem'); exp = q.select_one('.sol .exp')
        expl = exp.decode_contents() if exp else ''
        opts = q.select('.opts')
        if q.get('data-ans') and len(opts) == 1:
            n = len(opts[0].select('.opt'))
            return qcard('practice', src, q['data-ans'], [''] * n, stem.decode_contents(), f'<div class="pexp">{expl}</div>', guide_html(guides.get(ref)))
        return (f'<article class="pq"><div class="src">{e(src)}</div>{stem.decode_contents()}{guide_html(guides.get(ref))}'
                f'<details class="psol"><summary>看答案與解析</summary>{expl}</details></article>')


# ───────────── 頁面 ─────────────
PQCSS = ('<style>article.pq{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:clamp(14px,3vw,24px)}'
         'article.pq img{display:block;max-width:100%;height:auto;margin:10px 0;border-radius:8px;background:#fff}'
         '.psol{margin-top:12px;border-top:1px dashed var(--line);padding-top:10px}.psol summary{cursor:pointer;font-weight:800;color:var(--c2)}'
         'article.q.practice .stem img,.pexp img{max-width:100%;height:auto}'
         'article.pq img.eq,article.q.practice img.eq{display:inline-block;vertical-align:middle;margin:.18em .08em;border-radius:0;object-fit:contain}</style>')
HEAD = '''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{desc}"><link rel="stylesheet" href="../../shared/chapter.css?v={ver}">
<style>:root{{--c1:{c1};--c2:{c2};--c0:color-mix(in srgb,{c1} 14%,white)}}</style></head>
<body>'''


def build(sub, do_verify=False):
    D = os.path.join(DATA, sub)
    M = load(D, 'chapters.json')
    if not M:
        raise SystemExit(f'找不到 chapter-data/{sub}/chapters.json')
    chans, cat = catalog()
    V = {k: v for k, v in (load(D, 'videos.json', default={})).items() if not k.startswith('_')}
    G = load(D, 'guides.json', default={})
    pinned = M.get('pinned', {})
    C = M['chapters']
    msgs = []
    warn = msgs.append
    ids = [i for l in V.values() for i in l] + [p['id'] for l in pinned.values() for p in l]
    ok = verify(sub, dict.fromkeys(ids)) if do_verify else load(D, 'verified.json', default={})
    names = {v['name'].replace(' ', '') for v in chans.values()}
    for i in dict.fromkeys(ids):
        if i in ok and ok[i]['author'].replace(' ', '') not in names:
            warn(f'影片 {i} 的頻道「{ok[i]["author"]}」和 channels.json 的名稱不同，請確認')
    past = Past(M['past']) if M.get('past') else None
    wrong = (WrongChinese if M.get('wrong_type') == 'chinese' else WrongMulti if isinstance(M['wrong'], list) else Wrong)(M['wrong']) if M.get('wrong') else None
    mock = Mock()
    six = M.get('layout') == 'math6'
    prac = Practice(M['practice']) if M.get('practice') else None
    used_r, used_x = set(), set()
    exams = {p: ExamPaper(p, t) for p, t in M.get('exams', {}).items()}
    out = os.path.join(ROOT, 'chapters', sub)
    os.makedirs(out, exist_ok=True)
    order = [c for g in M['groups'] for c in g['chapters']]
    assert len(order) == len(set(order)), '章節重複'
    for k in list(V) + list(C):
        if k not in C or k not in order:
            warn(f'章節代號 {k} 沒有同時出現在 chapters 和 groups')
    used_p, used_w, summary = set(), set(), {}
    chlist = '、'.join(M['channels'])
    for n, cid in enumerate(order):
        c = C[cid]; seen = set()
        full = f'{c["no"]} {c["title"]}'
        vhtml, nv = video_cards(V.get(cid, []), pinned.get(cid, []), cat, ok, warn, M.get('video_top'))
        nhtml, heads = notes(os.path.join(D, 'notes', cid + '.md'))
        if not nhtml:
            warn(f'{cid} {c["title"]}：還沒有重點整理')
        if not nv:
            warn(f'{cid} {c["title"]}：沒有影片')
        P, W, K = list(dict.fromkeys(c.get('past', []))), list(dict.fromkeys(c.get('wrong', []))), list(dict.fromkeys(c.get('mock', [])))
        if hasattr(wrong, 'groups'):
            W = [x for w in W for x in wrong.groups.get(w, [w])]
        P.sort(key=lambda x: (-past.q[x]['year'], past.q[x]['n']))
        used_p |= set(P); used_w |= set(W)
        sec = lambda i, t, sub_, cards: f'<section class="qs" id="{i}"><h2 class="part">{t}<small>{sub_}</small></h2>{cards}</section>'
        quiz = ''
        if P:
            quiz += sec('past', '會考歷屆試題', f'{len(P)} 題，由新到舊', ''.join(past.card(x, G, seen) for x in P))
        if W:
            quiz += sec('wrong', '錯題', f'{len(W)} 題', ''.join(wrong.card(x, G, seen) for x in W))
        R, rk = [], set()
        for x in c.get('practice', []) if prac else []:
            k = prac.key(x)
            if k not in rk:
                rk.add(k); R.append(x)
        used_r |= set(c.get('practice', []))
        X = [x.partition('#')[::2] for x in dict.fromkeys(c.get('exam', []))]
        used_x |= set(X)
        have = {stem_key(wrong.q[w]) for w in W} if X and isinstance(wrong, Wrong) else set()
        X = [(p, q) for p, q in X if stem_key(exams[p].q[q]) not in have]  # 同一頁的錯題已經有的不重複放
        if six:
            quiz = ''
            if P:
                quiz += sec('past', '④ 會考歷屆試題', f'{len(P)} 題，由新到舊，每題標出年份與題號', ''.join(past.card(x, G, seen) for x in P))
            if K:
                quiz += sec('mock', '⑤ 模擬考試題', f'{len(K)} 題，每題標出年度、場次與題號', ''.join(mock.card(x, G, seen) for x in K))
            if R:
                quiz += sec('practice', '⑥ 題庫練習卷', f'{len(R)} 題，每題標出練習卷名稱與題號', ''.join(prac.card(x, G, seen) for x in R))
            if W:
                quiz += sec('wrong', '錯題', f'{len(W)} 題', ''.join(wrong.card(x, G, seen) for x in W))
        elif K:
            quiz += sec('mock', '模擬考補充題', f'{len(K)} 題', ''.join(mock.card(x, G, seen) for x in K))
        if R and not six:
            quiz += sec('practice', '練習卷題目', f'{len(R)} 題，每題標出練習卷名稱與題號', ''.join(prac.card(x, G, seen) for x in R))
        if X:
            quiz += sec('exam', '段考與總複習題', f'{len(X)} 題，每題標出考卷名稱與題號', ''.join(exams[p].card(q, G, seen) for p, q in X))
        tot = len(P) + len(W) + len(K) + len(X) + sum(1 for x in R if prac.q(x).get('data-ans') and len(prac.q(x).select('.opts')) == 1)
        none = [t for t, l in (('會考歷屆試題（單題）', P), ('錯題', W)) if not l] if (past or wrong) and not c.get('review') else []
        if none:
            quiz += f'<p class="none">目前題庫裡沒有對應這一節的{"和".join(none)}。</p>'
        links = ''.join(f'<li><a href="{e(x["u"])}"{"" if x["u"].startswith(".") else " target=_blank rel=noopener"}>{e(x["t"])}</a>{"　" + e(x["d"]) if x.get("d") else ""}</li>' for x in c.get('links', []))
        ppts = ''.join(f'<li><a href="{e(x["u"])}" target=_blank rel=noopener>{e(x["t"])}</a>{"　" + e(x["d"]) if x.get("d") else ""}</li>' for x in c.get('ppt', []))
        related = ''.join(f'<a href="./{r}.html">{e(C[r]["no"])} {e(C[r]["title"])}</a>' for r in c.get('chapters', []))
        toc = (f'<a href="#videos">▶ 影片 {nv}</a>' if nv else '') + ''.join(f'<a href="#s{i+1}">{e(re.sub("[*=]{2}", "", h))}</a>' for i, h in enumerate(heads)) + \
              (f'<a href="#past">會考題 {len(P)}</a>' if P else '') + (f'<a href="#wrong">錯題 {len(W)}</a>' if W else '') + (f'<a href="#mock">模擬考 {len(K)}</a>' if K else '') + \
              (f'<a href="#practice">練習卷 {len(R)}</a>' if R else '') + (f'<a href="#exam">段考題 {len(X)}</a>' if X else '')
        if six:
            toc = ((f'<a href="#videos">① 影片 {nv}</a>' if nv else '') + ('<a href="#notes">② 概念講解</a>' if nhtml else '') + ('<a href="#ppt">③ PPT</a>' if c.get('ppt') else '') +
                   (f'<a href="#past">④ 會考題 {len(P)}</a>' if P else '') + (f'<a href="#mock">⑤ 模擬考 {len(K)}</a>' if K else '') + (f'<a href="#practice">⑥ 練習卷 {len(R)}</a>' if R else '') + (f'<a href="#wrong">錯題 {len(W)}</a>' if W else ''))
        gname = next(g['title'] for g in M['groups'] if cid in g['chapters'])
        read = max([v['read_at'] for v in cat.values()] or [''])
        nav = lambda j, t: f'<a href="./{order[j]}.html">{t}</a>' if 0 <= j < len(order) else '<span></span>'
        page = HEAD.format(title=f'{e(full)}｜{M["name"]}章節影片與重點', desc=e(c.get('kw', c['title'])), ver=VER, c1=M['color'], c2=M['color2']) + f'''
<div class="topbar"><a href="./index.html">← {M["name"]}所有章節</a><a href="../index.html">各科章節</a><a href="../../index.html">全科總覽</a></div>
<header class="hero"><p class="eyebrow">{M["name"]}・{e(gname)}</p><h1>{e(full)}</h1>{f'<p class="lead">{inline(c["lead"])}</p>' if c.get("lead") else ''}<nav class="toc">{toc}</nav></header>
<main>{PQCSS if six or R else ''}
{f'<section class="videos" id="videos"><h2 class="part">{"① 影片講解<small>觀看次數最多的 " + str(M["video_top"]) + " 部，點縮圖直接播放</small>" if six else "影片講解<small>依觀看次數由高到低，點縮圖直接播放</small>"}</h2><div class="vids">{vhtml}</div><p class="readat">觀看次數為 YouTube 顯示的約略值，讀取日期：{read}</p></section>' if nv else f'<p class="none" id="videos">指定的頻道（{e(chlist)}）目前找不到專講這一節的影片。</p>'}
{'' if six else (f'<section class="note links"><h2>講義與連結</h2><ul>{links}</ul></section>' if links else '')}
{f'<h2 class="part" id="notes">{"② 概念講解：公式與圖表" if six else "重點整理"}</h2>{nhtml}' if nhtml else ''}{(chr(10) + f'<section class="note links" id="ppt"><h2>③ PPT 互動複習</h2><p>點下面的連結開啟老師的總複習互動網頁，再從網頁上的「目錄」選這一節的單元。</p><ul>{ppts}</ul></section>' if ppts else '') + (f'<section class="note links"><h2>講義與連結</h2><ul>{links}</ul></section>' if links else '') if six else ''}
{f'<section class="note"><h2>範圍內的章節</h2><nav class="toc">{related}</nav></section>' if related else ''}
{f'<div class="bar"><span id="score" data-n="{tot}">已作答 0 / {tot}</span><button id="docx" hidden>下載錯題詳解 DOCX</button><button id="reset" class="sec">重新作答</button></div>' if tot else ''}
{quiz}
<nav class="pager">{nav(n-1, "← 上一節")}<a href="./index.html">章節目錄</a>{nav(n+1, "下一節 →")}</nav>
</main>
<footer>影片版權屬原頻道，本頁以 YouTube 官方播放器嵌入。會考試題與詳解圖取自本站「會考歷屆試題」。</footer>
<script src="../../shared/mistake-docx.js?v={VER}"></script><script src="../../shared/chapter.js?v={VER}"></script></body></html>
'''
        open(os.path.join(out, cid + '.html'), 'w', encoding='utf-8').write(page)
        summary[cid] = {'id': cid, 'no': c['no'], 'title': c['title'], 'kw': c.get('kw', ''), 'v': nv, 'p': len(P), 'w': len(W), 'k': len(K), **({'r': len(R)} if R else {})}
    for f in glob.glob(os.path.join(out, '*.html')):
        if os.path.basename(f)[:-5] not in order + ['index']:
            os.remove(f); warn('刪除已不用的頁面 ' + os.path.basename(f))
    S = {'subject': sub, 'name': M['name'], 'color': M['color'], 'color2': M['color2'],
         'groups': [{'title': g['title'], 'items': [summary[c] for c in g['chapters']]} for g in M['groups']]}
    json.dump(S, open(os.path.join(out, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    item = lambda s: (f'<a class="ch" href="./{s["id"]}.html" data-s="{e(s["title"] + " " + s["kw"])}"><span class="n">{e(s["no"])}</span><span><b>{e(s["title"])}</b>'
                      f'<small>影片 {s["v"]}' + (f'・會考 {s["p"]}' if s['p'] else '') + (f'・錯題 {s["w"]}' if s['w'] else '') + (f'・模擬考 {s["k"]}' if s['k'] else '') + (f'・練習卷 {s["r"]}' if s.get('r') else '') + '</small></span></a>')
    idx = HEAD.format(title=f'{M["name"]}章節影片與重點', desc=f'{M["name"]}各章節 YouTube 影片、重點整理、會考歷屆試題與錯題', ver=VER, c1=M['color'], c2=M['color2']) + f'''
<div class="topbar"><a href="../index.html">← 各科章節</a><a href="../../index.html">全科總覽</a></div>
<header class="hero"><p class="eyebrow">章節影片與重點</p><h1>{M["name"]}</h1><p class="lead">共 {len(order)} 頁。{e(M["lead"]) if M.get("lead") else "每一頁依序是：老師講解影片（依觀看次數排列）、重點整理、會考歷屆試題和錯題。"}{e(M.get("intro", ""))}</p>
<input id="find" type="search" placeholder="找章節或關鍵字" aria-label="找章節或關鍵字"></header>
<main>{"".join(f'<section class="grp"><h2 class="part">{e(g["title"])}</h2><div class="chs">{"".join(item(s) for s in g["items"])}</div></section>' for g in S["groups"])}</main>
<footer>影片來源頻道：{e(chlist)}</footer><script src="../../shared/chapter.js?v={VER}"></script></body></html>
'''
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(idx)
    if past and M.get('past_cats'):
        left = [q['id'] for q in past.q.values() if q['cat'] in M['past_cats'] and q['id'] not in used_p and q['id'] not in M.get('past_skip', [])]
        if left:
            warn(f'還沒分到章節的會考題 {len(left)} 題：' + ' '.join(left))
    if prac:
        left = [f"{s['slug']}#{q['id']}" for s in load(ROOT, M['practice'], 'sets.json') for q in BeautifulSoup(open(os.path.join(ROOT, M['practice'], s['slug'] + '.html'), encoding='utf-8').read(), 'lxml').select('main div.q') if f"{s['slug']}#{q['id']}" not in used_r]
        if left:
            warn(f'還沒分到章節的練習卷題目 {len(left)} 題：' + ' '.join(left))
    left = [f'{p}#{q}' for p, x in exams.items() for q in x.q if (p, q) not in used_x]
    if left:
        warn(f'還沒分到章節的段考題 {len(left)} 題：' + ' '.join(left))
    if wrong:
        left = [k for k in wrong.q if k not in used_w and k not in M.get('wrong_skip', [])]
        if left:
            warn(f'還沒分到章節的錯題 {len(left)} 題：' + ' '.join(left[:80]))
    print(f'【{M["name"]}】{len(order)} 頁、影片 {sum(s["v"] for s in summary.values())}、會考題 {len(used_p)}、錯題 {len(used_w)}')
    for m in dict.fromkeys(msgs):
        print('  •', m)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--all' in sys.argv:
        a = [s for s in SUBJECTS if os.path.exists(os.path.join(DATA, s, 'chapters.json'))]
    if not a:
        raise SystemExit(__doc__)
    for s in a:
        build(s, '--verify' in sys.argv)
