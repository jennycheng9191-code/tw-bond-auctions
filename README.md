# 台灣公債標售與 NCD 利差

每次標售的得標利率、投標倍數、得標比重，以及和央行定期存單（NCD）的利差。

網站：https://jennycheng9191-code.github.io/tw-bond-auctions/

- GitHub Actions 每天更新兩次（台北約 15:37、19:37，可能延遲），讀官方 RSS、首頁與利率表，約 5–10 個請求
- `index.html` 與 `data/` 由程式產生，不要手動改；版面改 `tools/template.html`
- 本機重做：`python tools/update.py`，再 `python tools/build.py`；測試 `python tools/test_cbc.py`
- 央行網站會擋短時間大量請求（403），補歷史要放慢

## 資料出處

中央銀行「新聞稿」「定期存單標售利率」「電子公布欄」，依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用（[央行宣告](https://www.cbc.gov.tw/tw/cp-307-36676-DE020-1.html)）。

利差與比較為自行計算，非官方數字。僅供參考，不是投資建議。
