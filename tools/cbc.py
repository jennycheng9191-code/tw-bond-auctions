#!/usr/bin/env python3
"""央行開標新聞稿與 NCD 利率表的解析。純文字處理，連網只在 get()。"""
import datetime as dt, html, re, time, unicodedata, urllib.error, urllib.request

BASE = 'https://www.cbc.gov.tw'
def get(path):
    for i in range(3):
        time.sleep(1.5)                  # 放慢，不給央行網站負擔
        try:
            req = urllib.request.Request(BASE + path, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): raise   # 被限制時不要一直重試
            err = e
        except Exception as e: err = e
        time.sleep(5 * (i + 1))
    raise err

def text(s):
    """HTML -> 去掉所有空白的半形文字；換行改成 |"""
    s = html.unescape(re.sub(r'<(script|style).*?</\1>|<[^>]+>', '\n', s, flags=re.S))
    s = unicodedata.normalize('NFKC', s).replace('−', '-').replace('–', '-').replace('﹣', '-')
    s = '|'.join(x for x in (re.sub(r'\s+', '', l) for l in s.split('\n')) if x)
    i = s.find('友善列印'); j = s.find('|展開|', i)
    return s[i:j] if i >= 0 and j > i else s

def links(s, cat):
    """清單頁 -> [(網址, 標題)]"""
    return [(h, re.sub(r'\s+', '', html.unescape(re.sub(r'<[^>]+>', '', t))))
            for h, t in re.findall(rf'<a[^>]+href="([^"]*cp-{cat}-\d[^"]*)"[^>]*>(.*?)</a>', s, re.S)]

def rss(s):
    """RSS -> [(網址路徑, 標題)]"""
    out = []
    for x in re.findall(r'<item\b.*?</item>', s, re.S):
        t, l = re.search(r'<title>(.*?)</title>', x, re.S), re.search(r'<link>(.*?)</link>', x, re.S)
        if t and l:
            u = re.search(r'/tw/cp-\d+-[\w-]+\.html', html.unescape(l[1])); c = re.sub(r'<!\[CDATA\[|\]\]>', '', t[1])
            if u: out.append((u[0], re.sub(r'\s+', '', html.unescape(c))))
    return out

D = r'(\d{2,3})年\|?(\d{1,2})月\|?(\d{1,2})日'
def roc(m): return dt.date(int(m[0]) + 1911, int(m[1]), int(m[2])).isoformat()
N = r'\|?([\d,]+(?:\.\d+)?)\|?'
def num(x): return x.replace(',', '') if x else ''

BOND = ['auction_date', 'issue_date', 'maturity_date', 'bond', 'tenor_y', 'reopen', 'offer_twd100m', 'issued_twd100m', 'coupon_pct', 'comp_offer_twd100m', 'bid_twd100m',
        'award_twd100m', 'cover', 'low_pct', 'high_pct', 'avg_pct', 'bank_pct', 'sec_pct', 'bill_pct', 'ins_pct', 'url', 'date_note']
def bond(s, url=''):
    t = text(s); f = t.replace('|', ''); r = dict.fromkeys(BOND, ''); r['url'] = BASE + url
    def g(p, src=f):
        m = re.search(p, src); return num(m[1]) if m else ''
    m = re.search(rf'於{D}標售', f); r['auction_date'] = roc(m.groups()) if m else ''
    m = re.search(rf'[^始]發行日期:{D}', f) or re.search(rf'發行日期:{D}', f); r['issue_date'] = roc(m.groups()) if m else ''
    m = re.search(rf'到期日期:{D}', f); r['maturity_date'] = roc(m.groups()) if m else ''
    r['tenor_y'] = g(r'標售(\d+)年期')
    m = re.search(r'(\d{2,3})年度(?:([甲乙])類?)?第?(\d+)(?:之?(\d+))?期', f[f.find('標售'):])
    if m: r['bond'] = f'{m[1]}{m[2] or ""}{m[3]}'
    r['reopen'] = '1' if '增額' in f[:f.find('標售結果')] else '0'
    i = f.find('競標部分:'); head, body = f[:i], f[i:]
    r['offer_twd100m'] = g(rf'公告發行額:新臺幣{N}億', head); r['issued_twd100m'] = g(rf'實際發行額:新臺幣{N}億', head)
    r['coupon_pct'] = g(rf'票面利率:.*?年息百分之{N}(?:訂定|。)', head)
    r['comp_offer_twd100m'] = g(rf'公告發行額:新臺幣{N}億', body)
    r['bid_twd100m'] = g(rf'投標總額:新臺幣{N}億', body); r['award_twd100m'] = g(rf'得標總額:新臺幣{N}億', body)
    r['cover'] = g(rf'投標倍數:{N}', body)
    for k, w in (('low_pct', '最低得標利率'), ('high_pct', '最高得標利率'), ('avg_pct', '得標加權平均利率')): r[k] = g(rf'{w}:年息百分之{N}', body)
    k = f.find('依得標行業別')
    if k >= 0:
        m = re.search(r'((?:(?:銀行|證券|票券|保險)(?:業|公司)?){4})[^\d%]*?(?:本期(?:公債)?)' + r'([\d.]+)%' * 4, f[k:])
        if m:
            for w, v in zip(re.findall('銀行|證券|票券|保險', m[1]), m.groups()[1:]): r[{'銀行': 'bank_pct', '證券': 'sec_pct', '票券': 'bill_pct', '保險': 'ins_pct'}[w]] = v
    return r

def problems(r):
    """這一筆有什麼不合理；空清單代表可以收。"""
    e = [k for k in ('auction_date', 'issue_date', 'bond', 'tenor_y', 'offer_twd100m', 'cover', 'high_pct', 'avg_pct') if not r[k]]
    if e: return ['缺 ' + ','.join(e)]
    x = lambda k: float(r[k])
    if r['low_pct'] and not x('low_pct') <= x('avg_pct') <= x('high_pct'): e.append('利率高低順序不對')
    if r['bid_twd100m'] and r['comp_offer_twd100m'] and abs(x('bid_twd100m') / x('comp_offer_twd100m') - x('cover')) > .02 * x('cover') + .01: e.append('倍數與投標÷公告額不符')
    s = [r[k] for k in ('bank_pct', 'sec_pct', 'bill_pct', 'ins_pct')]
    if not all(s): e.append('缺得標比重')
    elif abs(sum(map(float, s)) - 100) > .1: e.append('比重加總不是 100')
    if not 0 <= (dt.date.fromisoformat(r['issue_date']) - dt.date.fromisoformat(r['auction_date'])).days <= 20: e.append('發行日與標售日差太多')
    return e

NCD = ['tenor', 'issue_date', 'auction_date', 'offer_twd100m', 'award_twd100m', 'avg_pct']
def ncd_table(s, tenor):
    """央行利率表頁（最近幾期）"""
    return [dict(zip(NCD, (tenor, roc((a, b, c)), '', num(o), num(w), v)))
            for a, b, c, o, w, v in re.findall(r'\|(\d{2,3})/(\d{1,2})/(\d{1,2})\|([\d,.]+)\|([\d,.]+)\|(\d+\.\d+)', text(s))]
def ncd_dates(s):
    """NCD 開標新聞稿 -> (天期, 發行日, 開標日)"""
    f = text(s).replace('|', ''); m = re.search(rf'{D}發行(364天|2年)期', f); k = re.search(rf'於(?:民國)?{D}開標', f)
    return (m[4], roc(m.groups()[:3]), roc(k.groups())) if m and k else None

def upcoming(title):
    """電子公布欄標題 -> 預定標售"""
    t = unicodedata.normalize('NFKC', title)
    m = re.search(rf'訂於{D}標售(\d+)年期(.*?公債).*?([\d,]+)億元', t)
    if not m: return None
    b = re.search(r'(\d{2,3})年度([甲乙])類第(\d+)期', m[5])
    return dict(auction_date=roc(m.groups()[:3]), tenor_y=m[4], bond=f'{b[1]}{b[2]}{b[3]}' if b else '', reopen='1' if '增額' in m[5] else '0', offer_twd100m=num(m[6]))
