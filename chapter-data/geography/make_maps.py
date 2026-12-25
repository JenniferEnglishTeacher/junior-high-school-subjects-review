#!/usr/bin/env python3
"""產生地理章節用的地圖與氣候圖 → chapter-data/geography/maps.html

    python3 chapter-data/geography/make_maps.py <Natural Earth geojson 資料夾>

重點整理用 `@include chapter-data/geography/maps.html#<圖代號>` 放入。
底圖：Natural Earth（公有領域），從 https://github.com/nvkelso/natural-earth-vector 的 geojson/ 下載
ne_50m_admin_0_countries、ne_50m_rivers_lake_centerlines、ne_50m_lakes、ne_10m_admin_1_states_provinces。
氣候圖數值為長期平均的約略值，用來看型態，不是單一年份的實測資料。需要 shapely。
"""
import html, json, math, os, sys
from shapely.geometry import shape, box
from shapely.affinity import translate
from shapely.ops import unary_union

NE = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'maps.html')
e = lambda s: html.escape(str(s), quote=True)
load = lambda n: json.load(open(os.path.join(NE, n + '.geojson'), encoding='utf-8'))['features']
C = {f['properties']['ADM0_A3']: shape(f['geometry']).buffer(0) for f in load('ne_50m_admin_0_countries')}
R = [(f['properties'].get('name') or '', shape(f['geometry'])) for f in load('ne_50m_rivers_lake_centerlines') if f['geometry']]
LAKES = [shape(f['geometry']).buffer(0) for f in load('ne_50m_lakes') if f['geometry'] and (f['properties'].get('scalerank') or 9) <= 2]
ADM = {f['properties']['name']: shape(f['geometry']).buffer(0) for f in load('ne_10m_admin_1_states_provinces') if f['properties']['adm0_a3'] == 'CHN'}
PAL = ['#cfe3c1', '#f3dfb0', '#e9c6a8', '#d6cfe8', '#bfdcd8', '#f0cfd3']
FONT = 'font-family="Microsoft JhengHei,Noto Sans TC,sans-serif"'


class Map:
    def __init__(self, title, lon0, lat0, lon1, lat1, w=760, tol=None, wrap=False):
        self.t, self.b, self.w = title, (lon0, lat0, lon1, lat1), w
        self.k = math.cos(math.radians((lat0 + lat1) / 2)) if abs(lat0 + lat1) < 130 else .42
        self.s = w / ((lon1 - lon0) * self.k)
        self.h = round((lat1 - lat0) * self.s)
        self.box = box(lon0, lat0, lon1, lat1)
        self.tol = tol or .9 / self.s
        self.wrap = wrap
        self.o = [f'<rect width="{w}" height="{self.h}" fill="#dcebf6"/>']

    def xy(self, lon, lat):
        if self.wrap and lon < self.b[0]:
            lon += 360
        return (lon - self.b[0]) * self.k * self.s, (self.b[3] - lat) * self.s

    def geom(self, g):
        if self.wrap:
            g = unary_union([g, translate(g, 360)])
        return g.intersection(self.box).simplify(self.tol)

    def d(self, g):
        out = []
        for p in getattr(g, 'geoms', [g]):
            if p.is_empty:
                continue
            if p.geom_type == 'Polygon':
                if p.area * self.s ** 2 < 1.2:
                    continue
                rings = [p.exterior] + [r for r in p.interiors if abs(r.envelope.area) * self.s ** 2 > 30]
                out += ['M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in (self.xy(*c[:2]) for c in r.coords)) + 'Z' for r in rings]
            elif p.geom_type == 'LineString':
                out.append('M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in (self.xy(*c[:2]) for c in p.coords)))
        return ''.join(out)

    def land(self, hi={}, others='#eceae2'):
        for a, g in C.items():
            g = self.geom(g)
            if not g.is_empty:
                p = self.d(g)
                if p:
                    self.o.append(f'<path d="{p}" fill="{hi.get(a, others)}" stroke="#8b8f86" stroke-width=".7"/>')
        for g in LAKES:
            g = self.geom(g)
            if not g.is_empty:
                self.o.append(f'<path d="{self.d(g)}" fill="#dcebf6" stroke="#7fa9c9" stroke-width=".5"/>')
        return self

    def rivers(self, *names, w=1.8):
        for n, g in R:
            if n in names:
                g = self.geom(g)
                if not g.is_empty:
                    self.o.append(f'<path d="{self.d(g)}" fill="none" stroke="#3f83b5" stroke-width="{w}"/>')
        return self

    def lat(self, *ls):
        for v, t in ls:
            y = self.xy(self.b[0], v)[1]
            self.o.append(f'<path d="M0 {y:.0f}H{self.w}" stroke="#b5533c" stroke-width="1.3" stroke-dasharray="7 5"/>' + self._tx(6, y - 5, t, 13, '#b5533c', 'start'))
        return self

    def line(self, pts, color='#8a5a2b', w=5, dash='', arrow=False, op=.75):
        p = [self.xy(*q) for q in pts]
        if len(p) > 2:
            d = f'M{p[0][0]:.0f} {p[0][1]:.0f}' + ''.join(f'Q{p[i][0]:.0f} {p[i][1]:.0f} {(p[i][0]+p[i+1][0])/2 if i < len(p)-2 else p[i+1][0]:.0f} {(p[i][1]+p[i+1][1])/2 if i < len(p)-2 else p[i+1][1]:.0f}' for i in range(1, len(p) - 1))
        else:
            d = f'M{p[0][0]:.0f} {p[0][1]:.0f}L{p[1][0]:.0f} {p[1][1]:.0f}'
        self.o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
        if arrow:
            (x0, y0), (x1, y1) = p[-2], p[-1]
            a = math.degrees(math.atan2(y1 - y0, x1 - x0)); k = 1 + w / 5
            self.o.append(f'<path d="M-5 -6L7 0L-5 6z" fill="{color}" transform="translate({x1:.0f},{y1:.0f}) rotate({a:.0f}) scale({k:.1f})"/>')
        return self

    def blob(self, lon, lat, rx, ry, color, rot=0, op=.45):
        x, y = self.xy(lon, lat)
        self.o.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rx}" ry="{ry}" fill="{color}" opacity="{op}" transform="rotate({rot} {x:.0f} {y:.0f})"/>')
        return self

    def _tx(self, x, y, t, sz, c, anchor='middle', bold=700):
        return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{sz}" font-weight="{bold}" fill="{c}" text-anchor="{anchor}" stroke="#fff" stroke-width="3" paint-order="stroke">{e(t)}</text>'

    def text(self, items, c='#26343a', sz=15):
        for it in items:
            lon, lat, t = it[:3]
            x, y = self.xy(lon, lat); z = it[3] if len(it) > 3 else sz
            for i, l in enumerate(t.split('／')):
                self.o.append(self._tx(x, y + z * .35 + i * (z + 2), l, z, c))
        return self

    def sea(self, items, sz=15):
        return self.text(items, '#2d6d9e', sz)

    def mt(self, items, sz=14):
        return self.text(items, '#7a4a1c', sz)

    def city(self, items, sz=13, c='#b3261e'):
        for it in items:
            lon, lat, t = it[:3]; side = it[3] if len(it) > 3 else 'r'
            x, y = self.xy(lon, lat)
            dx, dy, an = {'r': (7, 5, 'start'), 'l': (-7, 5, 'end'), 't': (0, -8, 'middle'), 'b': (0, 18, 'middle')}[side]
            self.o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="{c}" stroke="#fff"/>' + self._tx(x + dx, y + dy, t, sz, c, an))
        return self

    def svg(self, note=''):
        cap = f'{self.t}。{note}' if note else self.t + '。'
        return (f'<figure class="fig"><svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{e(self.t)}" {FONT}>{"".join(self.o)}</svg>'
                f'<figcaption>{e(cap)}底圖：Natural Earth（公有領域），標示為自製。</figcaption></figure>')


def fill(codes, pal=PAL):
    """依序上色"""
    return {c: pal[i % len(pal)] for i, c in enumerate(codes.split())}


M = {}
NOTE_CL = '長期平均約略值，看「形狀」就好。折線＝氣溫，長條＝降水量。'


# ───────────── 氣候圖 ─────────────
CL = {
 '基隆': ([16.5,16.8,18.4,21.8,25.2,28,29.9,29.4,27.5,24.5,21.8,18.3], [336,365,283,213,262,282,117,200,376,396,402,353]),
 '臺北': ([16.6,17.2,19,22.5,25.8,28.3,30.1,29.7,27.8,24.7,22,18.2], [94,129,158,151,245,355,214,337,337,163,89,97]),
 '高雄': ([19.7,20.8,23,25.8,28,29.2,29.5,29.1,28.6,26.9,24.3,21], [16,20,31,72,192,418,376,513,244,41,25,21]),
 '北京': ([-2.7,.6,7.5,15.1,21.3,25.3,27.2,26.1,21.2,13.8,5.2,-1], [2,5,8,22,36,82,169,114,58,28,10,3]),
 '上海': ([4.9,6.6,10.7,15.9,21,24.6,29,28.6,24.8,19.9,13.9,7.5], [68,65,100,84,91,221,149,197,129,66,57,45]),
 '廣州': ([13.8,15.3,18.1,22.3,25.9,27.9,28.9,28.7,27.3,24.5,20,15.3], [52,64,98,189,332,401,241,245,186,60,43,37]),
 '烏魯木齊': ([-12.3,-8,.8,11.8,18.5,23.5,25.2,23.7,17.5,8.7,-1.1,-9], [11,12,20,33,36,32,32,23,24,23,23,17]),
 '拉薩': ([-.3,2.3,5.9,9,13,16.7,16.5,15.9,14.3,9.7,3.9,.1], [1,1,4,8,28,84,136,126,63,7,1,1]),
 '東京': ([5.4,6.1,9.4,14.3,18.8,21.9,25.7,26.9,23.3,18,12.5,7.7], [60,57,116,134,140,168,156,155,225,235,96,58]),
 '金澤': ([4,4.2,7.3,12.6,17.7,21.6,25.8,27.3,23.2,17.6,11.9,6.8], [256,163,157,144,138,170,233,179,232,177,251,301]),
 '首爾': ([-2,.7,6.1,12.6,18.2,22.7,25.3,26.1,21.6,15,7.5,.2], [17,28,37,73,104,130,414,348,141,52,51,23]),
 '新加坡': ([26.8,27.3,27.9,28.2,28.6,28.5,28.2,28.1,28,27.9,27.2,26.8], [222,105,151,164,164,136,145,147,124,168,253,331]),
 '曼谷': ([27.6,28.7,29.8,30.8,30.5,29.7,29.3,29.1,28.7,28.5,28.1,26.9], [25,19,54,93,215,210,183,212,344,304,46,14]),
 '孟買': ([24.4,25.1,27.2,28.8,30.3,29.1,27.7,27.3,27.7,28.9,28,25.9], [1,0,0,0,11,537,920,560,383,91,11,2]),
 '開羅': ([14,15,17.6,21.5,24.9,27.4,28,28,26.6,24,19.2,15], [5,4,4,1,0,0,0,0,0,1,3,6]),
 '倫敦': ([5.7,6,8,10.5,13.7,16.8,19,18.7,15.9,12.3,8.4,5.9], [59,45,39,42,46,47,46,53,50,65,67,57]),
 '羅馬': ([7.5,8.2,10.2,12.6,17.2,21.1,24.1,24.5,20.8,16.4,11.4,8.4], [67,73,58,81,53,34,19,37,73,113,115,81]),
 '莫斯科': ([-6.2,-5.9,-.7,6.9,13.6,17.3,19.7,17.6,11.9,5.8,-.5,-4.4], [53,44,39,37,61,78,84,78,66,70,52,51]),
 '雅庫次克': ([-37,-33,-19,-4,8,16.5,19.5,15.5,6.5,-7.5,-27,-37], [9,8,6,8,20,35,39,40,30,17,16,10]),
 '基桑加尼（剛果盆地）': ([26,26,26.3,26,25.8,25,24.3,24.3,24.8,25,25.1,25.2], [95,115,152,181,167,115,100,186,174,228,177,114]),
 '巴馬科（馬利）': ([25,28,31,33,33,30,27.5,26.6,27,28,27,25], [1,0,3,20,54,128,224,290,196,66,5,0]),
 '洛杉磯': ([14.7,14.8,15.8,17,18.6,20.7,22.8,23.4,22.8,20.5,17.3,14.4], [84,92,62,18,9,2,1,0,3,15,20,63]),
 '紐約': ([1,2.3,6,12,17.3,22.4,25.3,24.5,20.7,14.5,8.7,3.7], [92,81,109,104,101,115,117,116,109,111,91,111]),
 '瑪瑙斯（亞馬孫）': ([26.5,26.4,26.5,26.5,26.7,26.8,27,27.9,28.4,28.3,27.8,27.1], [264,290,335,311,279,115,85,47,74,113,174,220]),
 '聖地牙哥（智利）': ([21,20,18.3,15,11.4,9,8.2,9.5,11.4,14.2,17,19.6], [1,1,4,14,48,73,69,47,24,13,7,3]),
 '伯斯': ([24.5,24.9,23.1,19.9,16.5,14.1,13.1,13.6,14.9,17.4,20.4,22.7], [17,13,20,36,90,128,146,122,90,40,24,10]),
 '愛麗絲泉': ([29,27.8,25.3,20.4,15.4,12,11.6,14.4,19.3,23.1,26,27.8], [40,43,31,17,18,13,15,9,8,20,28,38]),
 '奧克蘭': ([19.6,20.2,18.8,16.5,14.1,11.9,11.1,11.7,13.1,14.6,16.1,18.2], [72,66,84,88,114,121,139,116,98,86,73,94]),
}


def climate(names, title):
    n = len(names); cw, ch = 300, 236; cols = min(n, 2) if n != 3 else 3
    if n == 3:
        cw = 250
    rows = math.ceil(n / cols); out = []
    lo = -40 if any(min(CL[x][0]) < -15 for x in names) else (-20 if any(min(CL[x][0]) < 0 for x in names) else 0)
    top = max(max(CL[x][1]) for x in names); rmax = 1000 if top > 600 else 600 if top > 450 else 450
    for i, x in enumerate(names):
        T, P = CL[x]; X, Y = (i % cols) * cw, (i // cols) * ch
        L, Rr, t0, b0 = X + 34, X + cw - 38, Y + 42, Y + ch - 28
        bw = (Rr - L) / 12; ty = lambda v: b0 - (v - lo) / (40 - lo) * (b0 - t0)
        out.append(f'<rect x="{L}" y="{t0}" width="{Rr-L}" height="{b0-t0}" fill="#fff" stroke="#b9c6c2"/>')
        for v in range(lo, 41, 10 if lo > -40 else 20):
            out.append(f'<path d="M{L} {ty(v):.0f}H{Rr}" stroke="{"#9aa" if v == 0 and lo < 0 else "#e3e9e7"}"/><text x="{L-5}" y="{ty(v)+4:.0f}" font-size="11" text-anchor="end" fill="#b3261e">{v}</text>')
        for v in range(0, rmax + 1, rmax // 2 if rmax == 450 else 200):
            out.append(f'<text x="{Rr+4}" y="{b0 - v/rmax*(b0-t0)+4:.0f}" font-size="11" fill="#2d6d9e">{v}</text>')
        for m in range(12):
            hh = P[m] / rmax * (b0 - t0)
            out.append(f'<rect x="{L+m*bw+2:.1f}" y="{b0-hh:.1f}" width="{bw-4:.1f}" height="{hh:.1f}" fill="#7fb2d8"/>')
            if m % 3 == 0 or m == 11:
                out.append(f'<text x="{L+(m+.5)*bw:.0f}" y="{b0+14}" font-size="11" text-anchor="middle" fill="#5f7178">{m+1}</text>')
        out.append('<path d="M' + 'L'.join(f'{L+(m+.5)*bw:.1f} {ty(T[m]):.1f}' for m in range(12)) + '" fill="none" stroke="#c8372d" stroke-width="2.5"/>')
        out.append(f'<text x="{(L+Rr)/2:.0f}" y="{Y+18}" font-size="16" font-weight="900" text-anchor="middle" fill="var(--c2)">{e(x)}</text>'
                   f'<text x="{L-22}" y="{Y+34}" font-size="11" fill="#b3261e">℃</text><text x="{Rr+30}" y="{Y+34}" font-size="11" text-anchor="end" fill="#2d6d9e">mm</text>'
                   f'<text x="{(L+Rr)/2:.0f}" y="{Y+35}" font-size="12" text-anchor="middle" fill="#5f7178">年溫差約 {max(T)-min(T):.0f}℃・年雨量約 {round(sum(P),-1)} mm</text>')
    return (f'<figure class="fig"><svg viewBox="0 0 {cols*cw} {rows*ch}" role="img" aria-label="{e(title)}" {FONT}>{"".join(out)}</svg><figcaption>{e(title)}。{NOTE_CL}</figcaption></figure>')


M['cl-taiwan'] = climate(['基隆', '高雄'], '臺灣北部與南部的氣候圖')
M['cl-read'] = climate(['臺北', '高雄'], '練習判讀：先看氣溫，再看雨下在哪個季節')
M['cl-china'] = climate(['北京', '上海', '廣州', '烏魯木齊'], '中國四地的氣候圖')
M['cl-lhasa'] = climate(['上海', '拉薩'], '緯度相近、高度不同：上海與拉薩')
M['cl-nea'] = climate(['東京', '金澤', '首爾'], '太平洋側（東京）、日本海側（金澤）與韓國首爾')
M['cl-sea'] = climate(['新加坡', '曼谷'], '熱帶雨林與熱帶季風（乾溼季分明）')
M['cl-sa'] = climate(['孟買', '新加坡'], '孟買夏雨集中、新加坡全年多雨')
M['cl-wa'] = climate(['開羅', '羅馬'], '熱帶沙漠（開羅）與溫帶地中海型（羅馬）')
M['cl-af'] = climate(['基桑加尼（剛果盆地）', '巴馬科（馬利）'], '熱帶雨林與熱帶莽原')
M['cl-eu'] = climate(['倫敦', '羅馬', '莫斯科'], '歐洲三種典型氣候')
M['cl-ru'] = climate(['莫斯科', '雅庫次克'], '越往東越冷：歐俄與西伯利亞')
M['cl-na'] = climate(['洛杉磯', '紐約'], '美國西岸與東岸')
M['cl-la'] = climate(['瑪瑙斯（亞馬孫）', '聖地牙哥（智利）'], '南美洲的雨林與地中海型氣候')
M['cl-oc'] = climate(['伯斯', '愛麗絲泉', '奧克蘭'], '大洋洲三地：地中海型、沙漠、溫帶海洋性（1 月最熱＝南半球）')

# ───────────── 地圖 ─────────────
prov_c = {'coast': '#f0cfd3', 'mid': '#f3dfb0', 'west': '#cfe3c1', 'ne': '#d6cfe8'}
ZONE = {**{p: 'coast' for p in 'Hebei Beijing Tianjin Shandong Jiangsu Shanghai Zhejiang Fujian Guangdong Hainan'.split()}, **{p: 'mid' for p in 'Shanxi Henan Hubei Hunan Anhui Jiangxi'.split()},
        **{p: 'ne' for p in 'Liaoning Jilin Heilongjiang'.split()}}
AUT = {'Xinjiang', 'Xizang', 'Inner Mongol', 'Guangxi', 'Ningxia'}
PN = {'Xinjiang': (85, 41.5, '新疆'), 'Xizang': (88, 31.5, '西藏'), 'Inner Mongol': (111, 41.8, '內蒙古'), 'Gansu': (103.6, 35.6, '甘肅'), 'Qinghai': (96, 35.6, '青海'), 'Sichuan': (102.6, 30.6, '四川'),
      'Yunnan': (101.5, 24.8, '雲南'), 'Guizhou': (106.8, 26.8, '貴州'), 'Guangxi': (108.5, 23.8, '廣西'), 'Guangdong': (113.6, 23.6, '廣東'), 'Hainan': (109.8, 19.2, '海南'), 'Fujian': (118, 26, '福建'),
      'Zhejiang': (120, 29.2, '浙江'), 'Jiangxi': (115.7, 27.6, '江西'), 'Hunan': (111.6, 27.6, '湖南'), 'Hubei': (112.4, 31, '湖北'), 'Henan': (113.6, 33.8, '河南'), 'Anhui': (117.2, 31.6, '安徽'),
      'Jiangsu': (119.8, 33.2, '江蘇'), 'Shandong': (118.2, 36.3, '山東'), 'Shanxi': (112.3, 37.4, '山西'), 'Shaanxi': (108.8, 34.6, '陝西'), 'Ningxia': (106, 37.4, '寧夏'), 'Hebei': (115.2, 38.2, '河北'),
      'Liaoning': (122.8, 41.3, '遼寧'), 'Jilin': (126.5, 43.5, '吉林'), 'Heilongjiang': (128, 47, '黑龍江'), 'Chongqing': (107.6, 29.7, '重慶'), 'Beijing': (116.4, 40.3, '北京'), 'Tianjin': (118.6, 39, '天津'), 'Shanghai': (122.6, 31.2, '上海')}


def china(title, colour, stroke='#8b8f86'):
    m = Map(title, 72, 16, 137, 54.5)
    m.land({}, '#eceae2')
    for n, g in ADM.items():
        if n in PN:
            m.o.append(f'<path d="{m.d(m.geom(g))}" fill="{colour(n)}" stroke="{stroke}" stroke-width=".8"/>')
    return m


m = china('中國省級行政區', lambda n: '#f3dfb0' if n in AUT else '#f0b9b0' if n in ('Beijing', 'Tianjin', 'Shanghai', 'Chongqing') else '#dcead3')
m.text([(a, b, t, 13) for a, b, t in PN.values()]).city([(114.17, 22.3, '香港', 'r'), (113.5, 22.1, '澳門', 'l')], 12)
m.text([(121, 23.7, '臺灣', 13), (104, 46.5, '蒙古', 15), (95, 52.5, '俄羅斯', 15), (76, 48, '哈薩克', 14), (78, 24, '印度', 15), (96.5, 21, '緬甸', 13), (106, 21.8, '越南', 12), (127, 40.3, '北韓', 12)], '#6b747a')
m.sea([(124.5, 28.5, '東海'), (123.3, 35.6, '黃海', 13), (119.9, 38.6, '', 12), (115, 18.5, '南海')])
M['cn-prov'] = m.svg('黃色＝5 個自治區，紅色＝4 個直轄市。')

m = china('中國主要地形區與大河', lambda n: '#f1ede0', '#d9d5c6')
m.blob(90, 33, 150, 52, '#b98a56').blob(83, 39.3, 74, 20, '#e8cf7a').blob(86, 45, 44, 22, '#e8cf7a').blob(110, 43, 112, 20, '#d3b878', -18).blob(109, 37, 38, 30, '#e2b45e').blob(105, 30.3, 30, 20, '#9cc58a').blob(105, 25.6, 46, 22, '#c9a877')
m.blob(125, 45.5, 34, 46, '#9cc58a', 25).blob(116.2, 36, 26, 40, '#9cc58a', 15).blob(116, 30.6, 66, 11, '#9cc58a').blob(116, 26.6, 46, 24, '#cdd9a0', 25)
m.rivers('Huang', 'Yangtze', 'Chang Jiang', 'Jinsha', 'Tongtian', 'Tuotuo', 'Maquan', 'Xi', 'Xun', 'Heilong Jiang', 'Amur', 'Yarlung', 'Tarim')
m.line([(73.5, 36.5), (80, 30.2), (88, 27.6), (96, 28.5)]).line([(76, 36.6), (87, 36.3), (98, 35.5)]).line([(76, 41.6), (84, 43), (93, 43.2)]).line([(119.5, 47.5), (121.5, 50.5), (123.5, 52.3)]).line([(105, 34.2), (109, 33.9), (112, 33.8)]).line([(99, 30.5), (99.3, 27), (99.2, 25)]).line([(113.3, 35.4), (113.8, 38), (115.3, 40)])
m.mt([(82, 27.7, '喜馬拉雅山'), (84, 37.4, '崑崙山'), (85, 42.6, '天山'), (118.5, 49.4, '大興安嶺'), (108.6, 33.2, '秦嶺'), (98.3, 28, '橫斷／山脈', 12), (112.4, 38.6, '太行山', 12)])
m.text([(90, 33, '青藏高原', 18), (83, 39.6, '塔里木盆地'), (86.5, 45.6, '準噶爾盆地', 13), (109, 42.8, '內蒙古高原'), (108.4, 36.6, '黃土高原'), (105, 30.2, '四川／盆地', 13), (105, 25.6, '雲貴高原'), (125.6, 44.8, '東北／平原'), (116.8, 35.8, '華北／平原', 14), (115.6, 30.6, '長江中下游平原', 13), (116, 26.6, '東南丘陵')])
m.text([(121, 23.7, '臺灣', 13)], '#6b747a').sea([(102.6, 37.2, '黃河', 13), (111, 29.2, '長江', 13), (110.2, 22.7, '珠江', 13), (131, 49, '黑龍江', 13), (124.5, 28.5, '東海'), (115, 18.5, '南海')])
M['cn-terrain'] = m.svg('棕＝高原、黃＝乾燥盆地與黃土、綠＝平原與盆地。')

m = china('中國四大經濟區', lambda n: prov_c[ZONE.get(n, 'west')])
m.line([(127.5, 50.2), (98.5, 25)], '#b3261e', 3, '8 6')
m.text([(92, 36, '西部地區', 20), (113, 30.6, '中部', 18), (118.6, 35, '東部', 18), (126.8, 45.3, '東北', 18)]).text([(123, 51.6, '黑河', 13), (96, 24, '騰衝', 13)], '#b3261e')
m.city([(114.06, 22.55, '深圳', 'b'), (113.55, 22.3, '珠海', 'l'), (116.7, 23.35, '汕頭', 'r'), (118.1, 24.5, '廈門', 'r'), (121.5, 31.2, '上海浦東', 'r'), (110.3, 19.8, '海南', 'l'), (80.3, 44.2, '霍爾果斯', 'r')], 12)
m.text([(121, 23.7, '臺灣', 12)], '#6b747a')
M['cn-zone'] = m.svg('紅虛線＝黑河－騰衝線；紅點＝經濟特區與重點開發區。')

jp = {'JPN': '#f0cfd3', 'KOR': '#cfe3c1', 'PRK': '#f3dfb0'}
m = Map('東北亞的位置與地形', 122, 29.5, 150, 46.5).land(jp)
m.line([(128.4, 41.5), (128.3, 38.5), (129.2, 36.5)]).line([(136.2, 35), (137.5, 36), (139, 37.3), (140.5, 39.6)]).line([(142.6, 42.4), (142.9, 43.4), (142.8, 44.6)])
m.mt([(129.6, 38.6, '太白山脈', 13), (137.4, 36.9, '日本阿爾卑斯山', 12)])
m.text([(127.2, 40.3, '北韓', 17), (127.6, 36.2, '南韓', 17), (143.6, 43.9, '北海道'), (141.6, 38.1, '本州'), (133.6, 33.1, '四國', 13), (130.4, 32.1, '九州', 14), (125, 43.5, '中國', 15), (134, 45.3, '俄羅斯', 15)])
m.sea([(135, 40, '日本海', 19), (124.2, 36.2, '黃海', 14), (145.4, 34, '太平洋', 19), (146.5, 45.3, '鄂霍次克海', 13), (124.6, 31, '東海', 15), (134, 34.6, '', 11)])
m.city([(126.98, 37.55, '首爾', 'l'), (125.75, 39.02, '平壤', 'l'), (129.04, 35.15, '釜山', 'r'), (139.7, 35.7, '東京', 'r'), (135.5, 34.7, '大阪', 'b'), (141.35, 43.06, '札幌', 'l'), (138.73, 35.36, '富士山', 'b')], 12)
m.line([(129.5, 30.2), (133, 31.4), (138, 33), (143, 35.6)], '#d1493b', 5, arrow=True).line([(149, 44), (146, 41.8), (143.6, 39)], '#2f78c4', 5, arrow=True).text([(136, 31.6, '黑潮（暖流）', 13)], '#c0392b').text([(147.3, 41.4, '親潮（寒流）', 13)], '#1f5f9f')
M['nea'] = m.svg('棕線為主要山脈，粗箭頭為洋流。')

m = Map('日本的工業帶與韓國的工業都市', 125, 30.5, 143, 41.5).land(jp)
m.line([(139.9, 35.5), (138.4, 34.95), (136.9, 35.05), (135.4, 34.6), (133, 34.4), (130.8, 33.8)], '#c0392b', 20, op=.35)
m.city([(139.75, 35.6, '京濱（東京、橫濱）', 'r'), (136.9, 35.1, '中京（名古屋：汽車）', 't'), (135.4, 34.65, '阪神（大阪、神戶）', 'b'), (132.8, 34.35, '瀨戶內', 't'), (130.8, 33.8, '北九州', 'l'), (138.5, 34.9, '東海', 'b')], 13)
m.city([(126.9, 37.5, '首爾', 'l'), (129.3, 35.5, '蔚山（汽車、造船）', 't'), (129.4, 36.0, '浦項（鋼鐵）', 't')], 12, '#2f5f47')
m.text([(141, 39.3, '日本', 18), (127.9, 36.4, '南韓', 16)]).sea([(134, 38, '日本海', 18), (140, 32.6, '太平洋', 18)])
M['jp-ind'] = m.svg('紅帶＝太平洋岸工業帶，沿海便於進口原料、出口產品。')

sea = fill('MMR THA LAO VNM KHM MYS SGP IDN PHL BRN TLS')
m = Map('東南亞國家與重要水域', 91, -11.5, 142, 28).land(sea).lat((0, '赤道 0°'), (23.5, '北回歸線'))
m.rivers('Mekong', 'Lancang', 'Ayeyarwady', 'Irrawaddy Delta', 'Hong', 'Salween', 'Nu')
m.text([(96.3, 21.5, '緬甸'), (101.3, 16, '泰國'), (103.6, 19.3, '寮國', 13), (108.2, 14, '越南', 13), (104.9, 12.8, '柬埔寨', 12), (102.4, 4.3, '馬來西亞', 13), (113.6, 3, '馬來西亞', 13), (113.8, -1.2, '印尼（婆羅洲）', 13), (121.6, 16.8, '菲律賓'), (110.4, -7.4, '爪哇', 12), (102, -1, '蘇門答臘', 12), (125.8, -9.6, '東帝汶', 12), (138, -4.6, '巴布亞', 13), (114.7, 5.9, '汶萊', 11), (121, 23.7, '臺灣', 12), (108, 25.5, '中國', 16)])
m.sea([(114, 13, '南海', 20), (94.5, 4, '印度洋', 16), (131, 11.5, '太平洋', 18), (94, 14, '孟加拉灣', 12), (101.6, 10.3, '泰國灣', 11)])
m.city([(103.85, 1.3, '新加坡', 'r'), (106.85, -6.2, '雅加達', 't'), (100.5, 13.75, '曼谷', 'l'), (121, 14.6, '馬尼拉', 'l'), (106.7, 10.8, '胡志明市', 'b')], 12)
m.line([(95.5, 6.6), (100, 3.6), (103.4, 1.3)], '#b3261e', 3, '6 4').text([(97.4, 7.6, '麻六甲海峽', 13)], '#b3261e')
M['sea'] = m.svg('11 國全部是東協（ASEAN）會員，東帝汶 2025 年 10 月加入。')

m = Map('南亞國家與地形', 60, 4, 98, 38).land(fill('IND PAK BGD NPL BTN LKA MDV')).lat((23.5, '北回歸線'))
m.rivers('Indus', 'Ganges', 'Brahmaputra', 'Yarlung', 'Sutlej', 'Chenab', 'Yamuna', 'Godävari', 'Krishna')
m.line([(73.5, 35.6), (79.5, 30.8), (87, 28), (95.5, 28.6)], w=8)
m.mt([(86.5, 29.9, '喜馬拉雅山脈', 16), (77.6, 17.6, '德干高原', 16), (73.6, 14.2, '西高止山', 12), (71.8, 27.3, '塔爾沙漠', 12)])
m.text([(78.3, 22.3, '印度', 19), (68, 29.2, '巴基斯坦', 15), (90, 24.2, '孟加拉', 13), (83.6, 28.4, '尼泊爾', 12), (90.6, 27.4, '不丹', 11), (80.8, 7.4, '斯里蘭卡', 13), (65, 34, '阿富汗', 13), (85, 34, '中國', 16), (96, 21, '緬甸', 13), (75.6, 34.6, '喀什米爾', 12)])
m.sea([(66, 17, '阿拉伯海', 17), (88.5, 15, '孟加拉灣', 17), (75, 6, '印度洋', 16), (83, 25.6, '恆河', 13), (69.2, 25.6, '印度河', 12), (93.4, 26.2, '布拉馬普特拉河', 10)])
m.city([(77.2, 28.6, '新德里', 'l'), (72.85, 19.05, '孟買', 'l'), (88.35, 22.55, '加爾各答', 'b'), (77.6, 12.95, '班加羅爾', 'r'), (90.4, 23.75, '', 'r')], 12)
m.line([(62, 8), (67, 12), (71.5, 17)], '#2f78c4', 6, arrow=True).line([(81, 8.6), (86, 13), (88.5, 19)], '#2f78c4', 6, arrow=True).text([(64, 11.5, '夏季西南季風', 13)], '#1f5f9f')
M['sa'] = m.svg('')

wa = fill('TUR SYR IRQ IRN SAU YEM OMN ARE QAT KWT BHR JOR ISR PSX LBN CYP EGY LBY TUN DZA MAR SDN')
m = Map('西亞與北非', -18, 10, 64, 44).land(wa).lat((23.5, '北回歸線'))
m.rivers('Nile', 'Albert Nile', 'El Bahr el Abyad', 'El Bahr el Azraq', 'Bahr el Jebel', 'Abay', 'Damietta Branch', 'Rosetta Branch', 'Tigris', 'Euphrates', 'Firat', 'Al Furat', 'Dicle', 'Shatt al Arab')
m.line([(-8.5, 31), (-3, 33.5), (6, 36), (9, 36.4)])
m.mt([(-1, 36.3, '', 12), (-2.5, 31.7, '亞特拉斯山', 12), (10, 23.8, '撒哈拉沙漠', 18), (45, 25, '阿拉伯高原', 14), (55, 34, '伊朗高原', 13), (33, 39.4, '安納托力亞高原', 12)])
m.text([(-7, 29.2, '摩洛哥', 11), (3, 27.5, '阿爾及利亞', 13), (17.5, 27.3, '利比亞', 13), (29.5, 27, '埃及', 14), (30, 15.5, '蘇丹', 14), (45, 21.6, '沙烏地／阿拉伯', 13), (47.5, 15.6, '葉門', 12), (56.4, 20.6, '阿曼', 11), (56, 30.8, '伊朗', 15), (43, 33.4, '伊拉克', 12), (38.6, 35.2, '敘利亞', 11), (36, 37.8, '土耳其', 13), (9.6, 34.3, '突尼西亞', 10), (54, 23.4, '阿聯', 11)])
m.sea([(18, 34.6, '地中海', 17), (36.6, 23.6, '紅海', 12), (51.2, 27.3, '波斯灣', 12), (61, 16, '阿拉伯海', 14), (34, 43, '黑海', 14), (51, 41.5, '裏海', 13), (-14, 38, '大西洋', 14)])
m.city([(32.5, 30.4, '蘇伊士運河', 't'), (56.4, 26.5, '荷莫茲海峽', 'r'), (43.3, 12.6, '曼德海峽', 'b'), (39.8, 21.4, '麥加', 'l'), (-5.6, 35.95, '直布羅陀海峽', 't'), (29, 41.1, '土耳其海峽', 't')], 12)
M['wa'] = m.svg('紅點為常考的交通咽喉與聖地。')

af = Map('漠南非洲的自然環境', -20, -36, 54, 24)
af.land({k: '#f4efdf' for k in C if k not in ('EGY', 'LBY', 'TUN', 'DZA', 'MAR', 'SAU', 'YEM', 'OMN')}).lat((0, '赤道'), (-23.5, '南回歸線'))
af.blob(20, -.5, 92, 52, '#5f9f5a').blob(-6, 6.3, 62, 13, '#5f9f5a').blob(4, 12, 170, 22, '#d8c25a').blob(33, -3, 40, 66, '#d8c25a').blob(24, -13, 100, 34, '#d8c25a').blob(20.5, -23.5, 34, 26, '#e6b770').blob(45.5, 5, 26, 50, '#e6b770', 40)
af.rivers('Congo', 'Lualaba', 'Niger', 'Nile', 'Albert Nile', 'Victoria Nile', 'Bahr el Jebel', 'El Bahr el Abyad', 'El Bahr el Azraq', 'Abay', 'Zambezi', 'Orange', 'Benue', 'Limpopo')
af.line([(41, 12), (38.5, 7.5), (36, 1), (35, -5), (34.6, -14)], '#a33a35', 5, '9 6')
af.mt([(42.6, 3.4, '東非／大裂谷', 14), (20, -25, '喀拉哈里沙漠', 12), (13.4, -21.6, '納米比／沙漠', 11), (39.4, 9.6, '衣索比亞高原', 12)])
af.text([(20.5, 1.6, '剛果盆地', 17), (5, 14.4, '薩赫爾（沙漠邊緣）', 14), (33.4, -7, '莽原', 15), (25, -14, '莽原', 15), (-5, 7.4, '幾內亞灣沿岸雨林', 12), (47.5, -20, '馬達加斯加', 12), (24.5, -30.5, '南非', 15)])
af.sea([(-8, -12, '大西洋', 18), (46, -8, '印度洋', 17), (0, 1.6, '幾內亞灣', 13), (14, -2.9, '剛果河', 11), (-1.8, 16.4, '尼日河', 11), (30, 19, '尼羅河', 11)])
af.city([(37.35, -3.07, '吉力馬札羅山', 'r'), (33, -1, '維多利亞湖', 'l'), (18.5, -34, '開普敦（好望角）', 'r')], 12)
M['af-nat'] = af.svg('深綠＝熱帶雨林、黃＝莽原、橘＝沙漠與半乾燥（範圍為示意）。')

m = Map('漠南非洲常考國家與物產', -20, -36, 54, 24).land({'NGA': '#e9c6a8', 'CIV': '#c9b0dd', 'GHA': '#c9b0dd', 'ETH': '#cfe3c1', 'KEN': '#cfe3c1', 'ZAF': '#f3dfb0', 'COD': '#bfdcd8', 'ZMB': '#bfdcd8', 'AGO': '#e9c6a8', 'BWA': '#f0cfd3', 'RWA': '#f0a0a0', 'SOM': '#f0a0a0', 'SDS': '#f0a0a0', 'SWZ': '#9fc2e8', 'TZA': '#cfe3c1', 'UGA': '#cfe3c1'}).lat((0, '赤道'))
m.text([(8, 9.6, '奈及利亞／石油', 13), (-5.6, 8, '象牙／海岸', 11), (-1, 5.4, '迦納', 11), (-6, 1.6, '↑ 可可豆', 13), (39.6, 8.6, '衣索比亞／咖啡', 13), (38, 1, '肯亞／茶、花卉、觀光', 12), (24, -29, '南非／黃金、鑽石、葡萄', 13), (23.6, -2.6, '剛果民主共和國／鈷、銅', 12), (27, -14.4, '尚比亞／銅', 11), (17.6, -11.6, '安哥拉／石油', 12), (24, -21.6, '波札那／鑽石', 11), (47.5, 5, '索馬利亞／海盜', 11), (30.4, 7.8, '南蘇丹', 11), (31.6, -27.6, '史瓦帝尼', 11)])
m.sea([(-8, -12, '大西洋', 18), (46, -8, '印度洋', 17)])
M['af-econ'] = m.svg('史瓦帝尼是臺灣在非洲的邦交國。')

m = Map('中亞五國', 45, 33, 90, 56).land(fill('KAZ UZB TKM KGZ TJK')).rivers('Amu  Darya', 'Syr Darya', 'Naryn', 'Panj', 'Ertis', 'Irtysh', 'Ural')
m.text([(67, 48.5, '哈薩克', 20), (63.5, 42.3, '烏茲別克', 14), (59, 39.4, '土庫曼', 14), (74.6, 41.6, '吉爾吉斯', 13), (71, 38.8, '塔吉克', 13), (54, 34.6, '伊朗', 14), (66, 34.6, '阿富汗', 14), (85, 41, '中國／（新疆）', 15), (63, 54.8, '俄羅斯', 16)]).sea([(50.6, 42, '裏海', 15), (59, 45.3, '鹹海', 13), (62.6, 40.5, '阿姆河', 11), (66.6, 44.4, '錫爾河', 11)])
M['ca'] = m.svg('')

EU = 'ISL IRL GBR PRT ESP FRA BEL NLD LUX DEU CHE AUT ITA DNK NOR SWE FIN EST LVA LTU POL CZE SVK HUN SVN HRV BIH SRB MNE ALB MKD GRC BGR ROU MDA UKR BLR KOS AND'.split()
reg = {**{k: '#bfdcd8' for k in 'ISL NOR SWE FIN DNK EST LVA LTU'.split()}, **{k: '#cfe3c1' for k in 'IRL GBR FRA BEL NLD LUX DEU CHE AUT'.split()}, **{k: '#f0cfd3' for k in 'PRT ESP ITA GRC MLT AND SMR VAT'.split()},
       **{k: '#f3dfb0' for k in 'POL CZE SVK HUN SVN HRV BIH SRB MNE ALB MKD BGR ROU MDA UKR BLR KOS'.split()}}
m = Map('歐洲的國家與分區', -25, 34, 45, 71.5).land({**reg, 'RUS': '#d6cfe8'}).lat((66.5, '北極圈'))
nm = [(-18.6, 64.9, '冰島'), (-8, 53.2, '愛爾蘭', 11), (-1.8, 53.2, '英國'), (9, 61.3, '挪威'), (15.6, 62.5, '瑞典'), (26.5, 63, '芬蘭'), (9.2, 56.2, '丹麥', 11), (2.4, 46.8, '法國'), (-3.8, 40, '西班牙'), (-8.2, 39.6, '葡萄牙', 10), (10.3, 51, '德國'), (5.4, 52.7, '荷蘭', 11), (4.5, 50.5, '比利時', 10), (8.2, 46.7, '瑞士', 11), (14.4, 47.5, '奧地利', 11), (12.6, 43, '義大利', 13), (22, 39.4, '希臘', 12), (19.4, 52, '波蘭'), (15.4, 49.8, '捷克', 11), (19.4, 47, '匈牙利', 11), (25, 45.8, '羅馬尼亞', 12), (25.4, 42.6, '保加利亞', 11), (31.5, 49, '烏克蘭'), (28, 53.4, '白俄羅斯', 12), (38, 56, '俄羅斯', 16), (35, 39.2, '土耳其', 13), (24.5, 57.2, '波羅的海／三小國', 11)]
m.text(nm, sz=14).sea([(3, 57, '北海', 15), (19.5, 57.4, '波羅的海', 11), (-17, 48, '大西洋', 18), (6, 38.6, '地中海', 15), (33.6, 43.3, '黑海', 14)])
M['eu-c'] = m.svg('藍綠＝北歐、綠＝西歐與中歐、紅＝南歐、黃＝東歐與巴爾幹（分區各版本略有不同）。')

m = Map('歐洲的地形與河川', -25, 34, 62, 71.5).land({k: '#f1ede0' for k in EU + ['RUS']})
m.blob(26, 53, 215, 40, '#a9cf98', 3)
m.rivers('Rhine', 'Rhein', 'Rhin', 'Danube', 'Donau', 'Volga', 'Seine', 'Loire', 'Rhône', 'Po', 'Elbe', 'Vistula', 'Dnipro', 'Dnepre', 'Thames', 'Lek', 'Waal', 'Nederrijn')
m.line([(6.6, 44.5), (7.5, 46), (11, 46.8), (14.5, 47)], w=8).line([(-1.5, 43), (.5, 42.7), (2.6, 42.5)], w=6).line([(9, 44.4), (12.5, 43), (15.8, 39.8)]).line([(18.5, 49.3), (24, 48), (25.5, 45.6), (22.6, 45.2)]).line([(7, 59.5), (11, 62.5), (16, 66.5), (20, 69)], '#9b8263', 7).line([(59, 51.5), (58.8, 58), (60, 64), (62, 67)], '#9b8263', 7).line([(38, 44.2), (43, 43.2), (48, 41.5)])
m.mt([(11, 48, '阿爾卑斯山', 14), (-2, 41.6, '庇里牛斯山', 12), (13.6, 41.4, '亞平寧山', 11), (26.6, 47.4, '喀爾巴阡山', 12), (9, 64.8, '斯堪地／那維亞山', 12), (56, 60, '烏拉山', 14), (42, 44.6, '高加索山', 12)])
m.text([(24, 53, '歐 洲 大 平 原', 18), (-6.5, 60.2, '', 12)]).sea([(3, 57, '北海', 14), (-17, 48, '大西洋', 18), (6, 38.6, '地中海', 15), (33.6, 43.3, '黑海', 13), (5.4, 50.1, '萊茵河', 12), (20.6, 44.2, '多瑙河', 12), (46, 50.4, '窩瓦河', 12), (19.5, 57.4, '波羅的海', 11)])
m.city([(4.5, 51.9, '鹿特丹', 't'), (.1, 51.5, '倫敦', 'l'), (2.35, 48.85, '巴黎', 'l')], 12)
m.line([(-24, 44), (-16, 50), (-8, 56), (1, 63)], '#d1493b', 6, arrow=True).text([(-14.5, 55, '北大西洋暖流', 14)], '#c0392b').line([(-22, 54), (-13, 53.5)], '#6b8f3a', 5, arrow=True).text([(-20, 52.5, '西風', 13)], '#55752c')
M['eu-t'] = m.svg('深棕＝新褶曲山脈、淺棕＝古褶曲山脈、綠＝平原。')

m = Map('俄羅斯的地形分區', 20, 40, 190, 78, wrap=True).land({'RUS': '#e6e0f0'}).lat((66.5, '北極圈'))
m.rivers('Volga', 'Ob', 'Irtysh', 'Yenisey', 'Verkhniy Yenisey', 'Angara', 'Lena', 'Amur', 'Heilong Jiang', 'Kolyma')
m.line([(59, 51.5), (58.8, 58), (60, 64), (66, 68)], '#8a5a2b', 7)
m.text([(47, 60.5, '東歐平原', 15), (74, 61, '西西伯利亞／平原', 13), (104, 65, '中西伯利亞／高原', 13), (145, 65.5, '東西伯利亞山地', 14), (68, 48, '哈薩克', 13), (104, 46.5, '蒙古', 13), (112, 42.5, '中國', 14)]).mt([(59, 55.6, '烏拉山', 14)]).sea([(105, 77, '北極海', 16), (77, 66.5, '鄂畢河', 11), (88.5, 69.3, '葉尼塞河', 11), (124.5, 67.5, '勒拿河', 11), (47, 50, '窩瓦河', 11), (148, 55.5, '鄂霍次克海', 12)])
m.city([(37.6, 55.75, '莫斯科', 'l'), (30.3, 59.9, '聖彼得堡', 't'), (131.9, 43.1, '海參崴', 'r')], 12)
m.line([(38, 55.7), (56, 57.2), (74, 55), (92, 56), (105, 52), (118, 52), (135, 48.5), (131.9, 43.6)], '#b3261e', 2.5, '7 4').text([(97, 53.2, '西伯利亞鐵路', 12)], '#b3261e')
M['ru'] = m.svg('烏拉山以西＝歐俄（人口、工業集中），以東＝西伯利亞。')

m = Map('北美洲的地形', -170, 14, -50, 73).land({k: '#f1ede0' for k in ('USA', 'CAN', 'MEX', 'GRL')}).lat((66.5, '北極圈'), (23.5, '北回歸線'))
m.blob(-99, 42, 40, 92, '#a9cf98', 5).blob(-84, 53, 100, 42, '#d9c3a0', 15)
m.rivers('Mississippi', 'Missouri', 'Ohio', 'Colorado', 'St. Lawrence', 'Rio Grande', 'Mackenzie', 'Columbia', 'Yukon')
m.line([(-150, 62.5), (-135, 60), (-122, 53), (-114, 46), (-107, 39), (-105, 34)], w=9).line([(-86, 34), (-80, 38.5), (-74, 42.5), (-68, 47)], '#9b8263', 8)
m.mt([(-121, 49, '洛磯山', 16), (-74.6, 37, '阿帕拉契山', 13)]).text([(-99, 43, '中央／大平原', 15), (-83, 54.6, '加拿大地盾', 15), (-108, 59.5, '加拿大', 19), (-88, 34.6, '美國', 18), (-103, 23, '墨西哥', 14), (-152, 66, '阿拉斯加', 13)])
m.sea([(-150, 40, '太平洋', 19), (-58, 38, '大西洋', 18), (-90, 25.4, '墨西哥灣', 13), (-86, 60.5, '哈得孫灣', 12), (-85.5, 45.4, '五大湖', 13), (-90.6, 31.4, '密西西比河', 11), (-61, 47.8, '聖羅倫斯河', 11)])
m.line([(-80, 28), (-74, 35.5), (-60, 41)], '#d1493b', 6, arrow=True).text([(-66.5, 34, '墨西哥灣流', 12)], '#c0392b').line([(-57, 56), (-54, 50), (-53.5, 46)], '#2f78c4', 6, arrow=True).text([(-57, 58, '拉布拉多寒流', 11)], '#1f5f9f')
M['na-t'] = m.svg('深棕＝新褶曲、淺棕＝古褶曲、綠＝平原、米＝古老陸塊。')

m = Map('美國的農業帶與工業區（示意）', -126, 24, -66, 50).land({'USA': '#f4efe0'})
m.blob(-101, 47, 66, 24, '#e7c45a').blob(-99, 38, 40, 34, '#e7c45a').blob(-90, 41.4, 84, 28, '#8fbf6a').blob(-81, 44.6, 122, 17, '#9cc7e0', -6).blob(-90, 33.4, 118, 24, '#e6c3d8').blob(-110, 40, 74, 92, '#d9c9a8').blob(-120.4, 37, 16, 44, '#f0a860', -25)
m.text([(-101, 47, '春麥帶', 14), (-99, 38, '冬麥帶', 14), (-90, 41, '玉米帶（養豬、牛）', 14), (-79, 44.8, '酪農帶', 14), (-92, 33.2, '舊棉花帶（今多元化）', 13), (-111, 41, '放牧與灌溉', 14), (-118.8, 38.6, '蔬果', 13)])
m.city([(-83, 42.3, '底特律（汽車）', 'r'), (-122, 37.4, '矽谷', 'l'), (-95.4, 29.8, '休士頓（石化、太空）', 'b'), (-74, 40.7, '紐約（金融）', 'b'), (-122.3, 47.6, '西雅圖（航太）', 'r'), (-118.2, 34, '洛杉磯（影視）', 'b')], 12)
M['us-econ'] = m.svg('')

m = Map('中南美洲的地形與國家', -118, -56, -33, 33).land(fill('MEX GTM HND NIC CRI PAN CUB DOM HTI COL VEN GUY SUR ECU PER BOL BRA CHL ARG URY PRY')).lat((0, '赤道'), (23.5, '北回歸線'), (-23.5, '南回歸線'))
m.rivers('Amazonas', 'Marañón', 'Ucayali', 'Negro', 'Madeira', 'Paraná', 'Orinoco', 'Uruguay')
m.line([(-73, 8), (-77.5, 0), (-76, -10), (-68.5, -17), (-69, -28), (-71, -40), (-73, -50)], w=9)
m.mt([(-64.6, -25.6, '安地斯山', 14), (-46, -13.5, '巴西高原', 14)]).text([(-62, -4.4, '亞馬孫盆地', 15), (-54, -9.5, '巴西', 19), (-65.5, -35, '阿根廷／彭巴草原', 13), (-75.4, -12.4, '秘魯', 13), (-64.6, -17, '玻利維亞', 11), (-73.6, 4, '哥倫比亞', 12), (-65.5, 7, '委內瑞拉', 12), (-79.6, -1.6, '厄瓜多', 11), (-76.2, -44, '智利', 13), (-102, 24.5, '墨西哥', 15), (-58.4, -23, '巴拉圭', 11)])
m.sea([(-100, -10, '太平洋', 20), (-42, 12, '大西洋', 18), (-73, 15, '加勒比海', 14), (-92, 25, '墨西哥灣', 11), (-52, -1.2, '亞馬孫河', 11)])
m.city([(-79.7, 9.1, '巴拿馬運河', 'l'), (-72.5, -13.2, '馬丘比丘', 'r'), (-43.2, -22.9, '里約熱內盧', 'b'), (-58.4, -34.6, '布宜諾斯艾利斯', 'r')], 12)
m.line([(-76, -40), (-77.5, -28), (-79, -16)], '#2f78c4', 6, arrow=True).text([(-86, -30, '秘魯涼流', 13)], '#1f5f9f').city([(-69.3, -23.8, '阿他加馬沙漠', 'r')], 11, '#a3701e')
M['la'] = m.svg('')

m = Map('大洋洲與三大島群', 110, -48, 230, 26, wrap=True).land(fill('AUS NZL PNG FJI SLB VUT NCL')).lat((0, '赤道'), (-23.5, '南回歸線'))
x = m.xy(180, 0)[0]
m.o.append(f'<path d="M{x:.0f} 0V{m.h}" stroke="#7b4fa0" stroke-width="1.6" stroke-dasharray="7 5"/>' + m._tx(x + 4, m.h - 8, '180° 經線', 13, '#7b4fa0', 'start'))
m.blob(152, 10, 122, 40, '#7db36f', op=.35).blob(162, -11, 88, 42, '#d9885a', 25, .35).blob(207, -8, 118, 150, '#6f9fd0', op=.3)
m.line([(143.5, -11.5), (146.5, -20), (152, -28), (149, -36.5)], '#9b8263', 6)
m.text([(133, -24.5, '澳洲', 22), (175.6, -43.8, '紐西蘭', 14), (152, 11, '密克羅尼西亞（小島群）', 14), (163, -13.4, '美拉尼西亞（黑人群島）', 13), (207, -11, '玻里尼西亞（多島群）', 15), (142.6, -6.4, '巴布亞／紐幾內亞', 11)]).mt([(153.6, -31.4, '大分水嶺', 12), (122, -26, '西部高原', 13), (139.6, -29.6, '大自流盆地', 12)])
m.sea([(117, -35.5, '印度洋', 14), (195, 20.4, '太平洋', 18), (152.4, -17.6, '大堡礁', 12)])
m.city([(151.2, -33.9, '雪梨', 'r'), (115.9, -31.95, '伯斯', 'l'), (202.1, 21.3, '夏威夷', 'r'), (134.5, 7.5, '帛琉', 'b'), (171.2, 7.1, '馬紹爾', 'r'), (179.2, -8.5, '吐瓦魯', 'r')], 12)
M['oc'] = m.svg('帛琉、馬紹爾群島、吐瓦魯是臺灣的邦交國。')


# 兩極（正方位等距投影）
def polar(north, cx, cy, r, limit=55):
    o = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#dcebf6" stroke="#7fa9c9"/>']
    def p(lon, lat):
        d = (90 - abs(lat)) / (90 - limit) * r; a = math.radians(lon)
        return (cx + d * math.sin(a), cy + d * math.cos(a)) if north else (cx + d * math.sin(a), cy - d * math.cos(a))
    clip = box(-180, limit, 180, 90) if north else box(-180, -90, 180, -limit)
    land = unary_union([g.intersection(clip) for g in C.values()]).simplify(.35)
    for g in getattr(land, 'geoms', [land]):
        if g.geom_type != 'Polygon' or g.area < 3:
            continue
        pts = []
        for lon, lat in g.exterior.segmentize(4).coords:
            pts.append(p(lon, lat if abs(lat) < 89.9 else math.copysign(89.9, lat)))
        o.append('<path d="M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in pts) + f'Z" fill="{"#dfe8cf" if north else "#ffffff"}" stroke="#8b8f86" stroke-width=".7"/>')
    cr = (90 - 66.5) / (90 - limit) * r
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{cr:.0f}" fill="none" stroke="#b5533c" stroke-width="1.6" stroke-dasharray="7 5"/><circle cx="{cx}" cy="{cy}" r="4" fill="#b3261e"/>')
    return o, p


T = lambda x, y, t, s=14, c='#26343a': f'<text x="{x:.0f}" y="{y:.0f}" font-size="{s}" font-weight="700" fill="{c}" text-anchor="middle" stroke="#fff" stroke-width="3" paint-order="stroke">{t}</text>'
a, p = polar(True, 185, 190, 170); b, q = polar(False, 565, 190, 170)
a += [T(185, 210, '北極海', 18, '#2d6d9e'), T(*p(100, 65), '俄羅斯'), T(*p(-105, 63), '加拿大'), T(*p(-42, 71), '格陵蘭', 13), T(*p(-152, 65), '阿拉斯加', 12), T(*p(16, 64), '北歐', 12), T(185, 385, '北極：海洋被陸地包圍', 16, '#2f5f47'), T(*p(150, 78), '北極圈', 12, '#b5533c')]
b += [T(585, 185, '南極洲', 20), T(*q(0, -60), '大西洋', 13, '#2d6d9e'), T(*q(85, -60), '印度洋', 13, '#2d6d9e'), T(*q(-150, -60), '太平洋', 13, '#2d6d9e'), T(565, 385, '南極：大陸被海洋包圍', 16, '#2f5f47')]
M['polar'] = f'<figure class="fig"><svg viewBox="0 0 750 398" role="img" aria-label="北極與南極" {FONT}>{"".join(a + b)}</svg><figcaption>從正上方看南北極，紅虛線是極圈（66.5°）。底圖：Natural Earth（公有領域），標示為自製。</figcaption></figure>'

# 晝長：6/21 與 12/22 各緯度白天時數（只算幾何日照，不計大氣折射）
def daylen(lat, dec):
    v = -math.tan(math.radians(lat)) * math.tan(math.radians(dec))
    return 24 if v <= -1 else 0 if v >= 1 else 2 * math.degrees(math.acos(v)) / 15


rows = [(66.5, '北極圈 66.5°N'), (45, '45°N'), (23.5, '北回歸線 23.5°N'), (0, '赤道 0°'), (-23.5, '南回歸線 23.5°S'), (-45, '45°S'), (-66.5, '南極圈 66.5°S')]
o = []
for k, (dec, t) in enumerate(((23.5, '6 月 21 日前後（夏至）'), (-23.5, '12 月 22 日前後（冬至）'))):
    x0 = 150 + k * 310; o.append(T(x0 + 130, 22, t, 16, 'var(--c2)'))
    for i, (la, n) in enumerate(rows):
        y = 38 + i * 34; h = daylen(la, dec if abs(la) != 66.5 else math.copysign(23.6, dec)); w = h / 24 * 240
        if k == 0:
            o.append(f'<text x="142" y="{y+17}" font-size="13" font-weight="700" text-anchor="end" fill="#26343a">{n}</text>')
        o.append(f'<rect x="{x0}" y="{y}" width="240" height="24" fill="#46566b"/><rect x="{x0}" y="{y}" width="{w:.0f}" height="24" fill="#f6cf5e"/><text x="{x0+247}" y="{y+17}" font-size="13" font-weight="700" fill="#26343a">{h:.1f}</text>')
M['daylen'] = f'<figure class="fig"><svg viewBox="0 0 750 282" role="img" aria-label="夏至與冬至各緯度的白天長度" {FONT}>{"".join(o)}</svg><figcaption>黃＝白天、灰藍＝夜晚，數字是白天的小時數（理論值）。赤道全年都是 12 小時。</figcaption></figure>'

open(OUT, 'w', encoding='utf-8').write('<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><title>地理章節圖庫（由 make_maps.py 產生）</title>'
    '<link rel="stylesheet" href="../../shared/chapter.css"><style>:root{--c1:#4a8465;--c2:#2f5f47;--c0:#dcebe3}</style></head><body><main>\n' + '\n'.join(f'<div id="{k}">{v}</div>' for k, v in M.items()) + '\n</main></body></html>\n')
print(len(M), '張圖', os.path.getsize(OUT) // 1024, 'KB', {k: len(v) // 1024 for k, v in M.items() if len(v) > 30000})
