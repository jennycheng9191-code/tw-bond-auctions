#!/usr/bin/env python3
"""由 data/ 產生 index.html。不連網。"""
import bisect, csv, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def load(n):
    with open(os.path.join(ROOT, 'data', n + '.csv'), encoding='utf-8', newline='') as f: return list(csv.DictReader(f))
def f(x): return float(x) if x else None

def ncd_at(ncd, tenor, day):
    """day 當天或之前最近一次 NCD：有開標日用開標日，沒有就用發行日。超過 100 天沒有就不配。"""
    import datetime as dt
    R = sorted((r['auction_date'] or r['issue_date'], float(r['avg_pct'])) for r in ncd if r['tenor'] == tenor)
    i = bisect.bisect_right(R, (day, 99)) - 1
    if i < 0 or (dt.date.fromisoformat(day) - dt.date.fromisoformat(R[i][0])).days > 100: return None
    return R[i]

def build():
    A, ncd = load('auctions'), load('ncd'); out = []
    for r in A:
        d = {k: r[k] for k in ('auction_date', 'issue_date', 'maturity_date', 'bond', 'url', 'date_note')}
        d.update(t=int(r['tenor_y']), re=int(r['reopen']), offer=f(r['offer_twd100m']), comp=f(r['comp_offer_twd100m']), award=f(r['award_twd100m']), coupon=f(r['coupon_pct']),
                 cover=f(r['cover']), low=f(r['low_pct']), high=f(r['high_pct']), avg=f(r['avg_pct']), mix=[f(r[k]) for k in ('bank_pct', 'sec_pct', 'bill_pct', 'ins_pct')])
        for k, te in (('s1', '364天'), ('s2', '2年')):
            x = ncd_at(ncd, te, r['auction_date']); d[k] = [round((d['high'] - x[1]) * 100, 1), x[0], x[1]] if x else None
        out.append(d)
    with open(os.path.join(ROOT, 'data', 'checked.txt'), encoding='utf-8') as g: checked = g.read().strip()
    return dict(checked=checked, auctions=out, upcoming=load('upcoming'),
                ncd={te: [[r['issue_date'], float(r['avg_pct'])] for r in ncd if r['tenor'] == te] for te in ('364天', '2年')})

def main():
    d = build(); L = lambda v: '[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in v) + '\n]'
    js = '{' + ',\n'.join(f'"{k}":' + (L(v) if k == 'auctions' else json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in d.items()) + '}'
    with open(os.path.join(ROOT, 'tools', 'template.html'), encoding='utf-8') as g: t = g.read()
    assert t.count('/*DATA*/null') == 1
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='\n') as g: g.write(t.replace('/*DATA*/null', js.replace('</', '<\\/')))
    print('標售', len(d['auctions']), '最新', d['auctions'][-1]['auction_date'], d['auctions'][-1]['s1'], '預定', len(d['upcoming']))
if __name__ == '__main__': main()
