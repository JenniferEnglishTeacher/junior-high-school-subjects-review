#!/usr/bin/env python3
"""把指定 YouTube 頻道的影片清單（標題、片長、觀看次數、所屬播放清單）存成 chapter-data/youtube/<代號>.json

用法：pip install yt-dlp ； python3 tools/yt_catalog.py [代號 ...]   （不給代號＝全部）
只讀公開的頻道頁與播放清單頁，不下載影片。觀看次數是頻道頁顯示的約略值（例：2.4萬），read_at 是讀取日期。
輸出：{"channel","id","read_at","videos":[{"id","t"標題,"v"觀看數,"s"秒數,"pl":[播放清單標題...]}]}
"""
import concurrent.futures as cf, datetime, json, os, re, sys, time
import yt_dlp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'chapter-data', 'youtube')
OPT = {'extract_flat': True, 'quiet': True, 'no_warnings': True, 'ignoreerrors': True}


def get(url):
    with yt_dlp.YoutubeDL(OPT) as y:
        d = y.extract_info(url, download=False) or {}
    time.sleep(.5)
    return [e for e in d.get('entries') or [] if e]


def crawl(key, ch):
    base = f'https://www.youtube.com/channel/{ch["id"]}/'
    vids = {}
    def add(e, pl=None):
        if not e.get('id') or e.get('title') in ('[Private video]', '[Deleted video]'):
            return
        r = vids.setdefault(e['id'], {'id': e['id'], 't': e.get('title') or '', 'v': None, 's': None, 'pl': []})
        r['v'] = r['v'] if r['v'] is not None else e.get('view_count')
        r['s'] = r['s'] or e.get('duration')
        if pl and pl not in r['pl']:
            r['pl'].append(pl)
    for tab in ('videos', 'streams'):
        for e in get(base + tab):
            add(e)
    own = set(vids)
    pls = get(base + 'playlists')
    flt = re.compile(ch['title_filter']) if ch.get('title_filter') else None
    for p in pls[:80]:
        if flt and not flt.search(p.get('title') or ''):
            continue
        for e in get(f'https://www.youtube.com/playlist?list={p["id"]}'):
            if e.get('channel_id') in (None, ch['id']) or e.get('id') in own:   # 播放清單可能混有別的頻道的影片
                add(e, p.get('title'))
    out = [r for r in vids.values() if not flt or flt.search(r['t'] + ''.join(r['pl']))]
    json_out = {'channel': ch['name'], 'id': ch['id'], 'read_at': datetime.date.today().isoformat(), 'videos': out}
    with open(os.path.join(DIR, key + '.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(json_out, ensure_ascii=False).replace('{"id"', '\n{"id"'))
    return key, len(out), len(pls), sum(r['v'] is None for r in out)


if __name__ == '__main__':
    chans = {k: v for k, v in json.load(open(os.path.join(DIR, 'channels.json'), encoding='utf-8')).items() if not k.startswith('_')}
    keys = sys.argv[1:] or list(chans)
    with cf.ThreadPoolExecutor(3) as ex:   # 不要再調高，對 YouTube 客氣一點
        for f in cf.as_completed([ex.submit(crawl, k, chans[k]) for k in keys]):
            print(*f.result(), flush=True)
