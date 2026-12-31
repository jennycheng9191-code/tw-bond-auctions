#!/usr/bin/env python3
"""抓央行最新開標結果、NCD 利率、預定標售，補進 data/。只補新的；解析不合理的不寫入並回報失敗。

用法: python3 tools/update.py            # 每天跑：讀官方 RSS 與首頁，約 5–10 個請求
"""
import csv, datetime as dt, os, re, sys
import cbc

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
P = lambda n: os.path.join(DATA, n + '.csv')
UP = ['auction_date', 'tenor_y', 'bond', 'reopen', 'offer_twd100m', 'url']
NCD_PAGES = {'364天': '/tw/cp-1008-162772-42520-1.html', '2年': '/tw/cp-1008-101111-b1ab8-1.html'}

def load(n):
    if not os.path.exists(P(n)): return []
    with open(P(n), encoding='utf-8', newline='') as f: return list(csv.DictReader(f))
def save(n, cols, rows):
    with open(P(n), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, cols, lineterminator='\n'); w.writeheader(); w.writerows(rows)

def connected(news, auctions):
    """RSS 裡有沒有已經存過的公債新聞稿；有才代表中間沒有漏。早年的資料沒有連結，略過。"""
    old = {m[0] for r in auctions if (m := re.search(r'cp-302-\d+-', r['url']))}
    return any((m := re.search(r'cp-302-\d+-', h)) and m[0] in old for h, _ in news)

def main():
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).date().isoformat(); bad = []
    def step(name, fn):
        try: print(name, fn())
        except Exception as e: bad.append(name); print(f'✗ {name}：{type(e).__name__} {e}')
    auctions, ncd = load('auctions'), load('ncd'); news = []

    def lists():
        """優先用官方 RSS（一次請求）；RSS 沒有接到舊資料時才看清單頁。"""
        news.extend(cbc.rss(cbc.get('/tw/rss-302-1.xml')))
        n = len(news)
        if not connected(news, auctions):
            seen = {h for h, _ in news}
            news.extend(x for x in cbc.links(cbc.get('/tw/lp-302-1-1-60.html'), 302) if x[0] not in seen)
        if len(news) < 10: raise ValueError(f'新聞稿只有 {len(news)} 則')
        return f'RSS {n} 則，共 {len(news)} 則'
    step('新聞稿清單', lists)

    def bonds():
        have = {r['url'] for r in auctions}; add = 0
        for h, t in news:
            if '公債' not in t or '開標' not in t or cbc.BASE + h in have: continue
            r = cbc.bond(cbc.get(h), h); e = cbc.problems(r)
            if e: bad.append(t); print('✗', t, e); continue
            auctions.append(r); add += 1
        auctions.sort(key=lambda r: (r['auction_date'], r['bond'])); save('auctions', cbc.BOND, auctions); return f'新增 {add} 筆，共 {len(auctions)}'
    step('公債開標', bonds)

    def rates():
        have = {(r['tenor'], r['issue_date']): r for r in ncd}; add = 0
        for tenor, path in NCD_PAGES.items():
            got = cbc.ncd_table(cbc.get(path), tenor)
            if not got: raise ValueError(f'{tenor} 利率表是空的')
            if not any((tenor, r['issue_date']) in have for r in got): raise ValueError(f'{tenor} 和舊資料接不起來，中間可能漏了')
            for r in got:
                if (tenor, r['issue_date']) not in have: ncd.append(r); have[tenor, r['issue_date']] = r; add += 1
        for h, t in news:
            if '定期存單開標' not in t: continue
            x = cbc.ncd_dates(cbc.get(h)) if any(not r['auction_date'] for r in ncd[-30:]) else None
            if x and x[:2] in have: have[x[:2]]['auction_date'] = x[2]
        ncd.sort(key=lambda r: (r['issue_date'], r['tenor'])); save('ncd', cbc.NCD, ncd); return f'新增 {add} 筆，共 {len(ncd)}'
    step('NCD 利率', rates)

    def plan():
        got = cbc.links(cbc.get('/tw/mp-1.html'), 459)         # 首頁列最新幾則公告；舊的已存在 upcoming.csv
        if not got: raise ValueError('首頁找不到公告')
        done = {(r['auction_date'], r['bond']) for r in auctions}
        rows = [r for r in load('upcoming') if r['auction_date'] >= today and (r['auction_date'], r['bond']) not in done]; have = {r['auction_date'] + r['bond'] for r in rows}
        for h, t in got:
            u = cbc.upcoming(t)
            if u and u['auction_date'] >= today and (u['auction_date'], u['bond']) not in done and u['auction_date'] + u['bond'] not in have: rows.append(u | {'url': cbc.BASE + h})
        rows.sort(key=lambda r: r['auction_date']); save('upcoming', UP, rows); return f'{len(rows)} 場'
    step('預定標售', plan)
    if not bad: 
        with open(os.path.join(DATA, 'checked.txt'), 'w', encoding='utf-8', newline='\n') as f: f.write(today + '\n')
    sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
