#!/usr/bin/env python3
"""離線測試：解析與配對。用法: python3 tools/test_cbc.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, cbc, update
T = '''友善列印\n增額發行115年甲類第9期（10年期）中央政府建設公債開標結果\n本行受財政部委託，於115年 12 月 7 日標售10年期115年度甲類第9期中央政府建設公債─增額公債，開標結果如次：
一、標售結果\n（一）發行日期：115年 12 月 10 日\n（二）原始公債發行日期：115年 10 月 27 日\n（三）到期日期：125年 10 月 27 日\n（四）公告發行額：新臺幣250億元。\n（五）實際發行額：新臺幣250億元。
（六）票面利率：年息百分之2.0000。\n（九）競標部分：\n公告發行額：新臺幣249.965億元。\n投標總額：新臺幣377.500億元。\n得標總額：新臺幣249.965億元。\n投標倍數：1.51。
最低得標利率：年息百分之1.7500。\n最高得標利率：年息百分之1.8990。\n得標加權平均利率：年息百分之1.8590。\n三、依得標行業別，本期公債與上次同年期公債比較情形：\n銀行業 證券業 票券業 保險業
本　期 49.60% 48.60% 0.80% 1.00%\n上次同年期 47.60% 52.00% 0.40% 0.00%\n展開\n'''
r = cbc.bond(T, '/tw/x'); assert cbc.problems(r) == [], cbc.problems(r)
assert [r[k] for k in ('auction_date', 'issue_date', 'bond', 'tenor_y', 'reopen', 'offer_twd100m', 'comp_offer_twd100m', 'high_pct', 'bank_pct', 'sec_pct', 'bill_pct', 'ins_pct')] == \
    ['2026-12-07', '2026-12-10', '115甲9', '10', '1', '250', '249.965', '1.8990', '49.60', '48.60', '0.80', '1.00'], r
assert cbc.problems(cbc.bond(T.replace('1.51', '2.51'))) and cbc.problems(cbc.bond(T.replace('最高得標利率', '某利率')))
n = '友善列印\n本行訂於民國116年1月4日發行364天期定期存單新台幣800億元，經於115年12月31日開標，得標結果如次：\n展開\n'
assert cbc.ncd_dates(n) == ('364天', '2027-01-04', '2026-12-31')
assert cbc.ncd_table('友善列印\n發行日\n116/1/4\n800\n800\n1.596\n115/12/4\n1,100\n1,100\n1.551\n展開\n', '364天')[1]['offer_twd100m'] == '1100'
u = cbc.upcoming('本行受財政部委託訂於116年1月6日標售20年期116年度乙類第1期中央政府建設公債新臺幣100億元'); assert u['auction_date'] == '2027-01-06' and u['bond'] == '116乙1'
assert cbc.upcoming('本行受財政部委託訂於116年1月5日標售「財116-1期182天期國庫券」新臺幣300億元') is None
assert cbc.rss('<item><title><![CDATA[甲 乙]]></title><link>https://www.cbc.gov.tw/tw/cp-302-1-ab-1.html</link></item>') == [('/tw/cp-302-1-ab-1.html', '甲乙')]
N = [dict(tenor='364天', issue_date='2026-12-04', auction_date='2026-12-03', avg_pct='1.551'), dict(tenor='364天', issue_date='2027-01-04', auction_date='2026-12-31', avg_pct='1.596')]
assert build.ncd_at(N, '364天', '2026-12-07')[1] == 1.551 and build.ncd_at(N, '364天', '2026-12-31')[1] == 1.596 and build.ncd_at(N, '364天', '2026-12-02') is None
A = [dict(url=''), dict(url=cbc.BASE + '/tw/cp-302-195288-2cc71-1.html')]
assert update.connected([('/tw/cp-302-195288-2cc71-1.html', '')], A) and not update.connected([('/tw/cp-302-1952-a-1.html', '')], A)
print('OK')
