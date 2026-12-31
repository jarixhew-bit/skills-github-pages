# trading/ 結構筆記

一句話：58 檔美股/ETF 技術信號掃描 + IBKR 真實持倉健康追蹤頁面，給使用者本人看；
日常資料由 GitHub Actions 自動產出（零 Claude 消耗），頁面
`https://jarixhew-bit.github.io/skills-github-pages/trading/`，密碼存私有倉庫
`jarixhew-bit/ai-vault` 的 `money/trading-analyzer.md`。**`trading/README.md`
是本專案的權威運行手冊，內容比本筆記更細（含對帳 SOP、數據契約），本筆記只做
「結構導覽＋改哪裡」，兩者衝突以 README.md 為準。**

## 注資方式：一年一次，到帳馬上買完（2026-11-03 用戶確認改成這樣）

**別再按「每月定投 $1,000」給他加功能**——定期定額自動化（IBKR Recurring Investment）
當天提過，用戶回「不用 策略已改 一年入金一次馬上買完」。

`trading/plan.html` 的模型仍是**每月**加 `pmt`（`DEFAULTS.pmt = 1000`，第 377 行在月循環裡
`val = val * growth + cfg.pmt`）。**這個不一致是刻意不修的**，當天算過：

| 注資方式 | 達標年數（零波動） |
|---|---|
| 每月 $1,000（頁面現在的假設） | 19.25 年 |
| 每年 1 月整筆 $12,000 | 18.92 年 |
| 每年 12 月整筆 $12,000 | 19.67 年 |

差 ±4~5 個月；而同一個問題帶上波動後的誠實區間是 **p10 11.4 年 ／ 中位 20.8 年 ／
p90 41.0 年**（整筆版 11.1／20.2／40.2）。**那個數字本身的不確定性有 30 年寬，
注資時點只值 5 個月**，為此改模型只會製造虛假的精確感。要改也只該在重寫那頁時順手改。

唯一有操作意義的一句：**整筆進場的月份無所謂，但別拖到年底**——年底投是三種裡最慢的。

連帶影響：現金 364 天都接近 0，所以 `build_add_suggestions()` 與決策日誌的
「現金足夠／不足」幾乎永遠報「不足」。**那是對的，不是 bug**，別去放寬它。

## 檔案清單與分工

- `README.md`（71 行）——架構總覽、對帳 SOP、常見維護、數據契約，**先讀這個**。
- `universe.json`——58 檔掃描名單（symbol/name/etf/contract_id）。加減股票動這裡。
- `fetch_prices.py`（126 行）——抓行情：Stooq 主源、Yahoo 備援，全量覆盖寫入
  `history/SYM.json`，只保留最近 320 根日線；`main()`（76-125 行）失敗超過 1/4
  檔案會 `sys.exit(1)` 讓 CI 失敗（防止發布殘缺資料，見 121 行）。只在 GitHub Actions
  跑（沙盒網路不通行情源，README.md:3 已註明）。2026-11-18 起單次請求超時 10 秒、
  同一源連續 3 次異常就熔斷（本輪停用，改走另一源；兩源都不行的檔沿用舊檔），
  `trading-daily` job 上限 20 分鐘；自檢在 `check-prices.py` 第【6】組。
- `flex_account.py`（122 行）——用 `IBKR_FLEX_TOKEN`/`IBKR_FLEX_QUERY_ID` 兩個
  Secret 拉 IBKR Flex Query，輸出 `raw/flex_account.json`（持倉/現金/NAV/成交）；
  失敗即 `sys.exit(1)`，workflow 層 `|| echo ...` 吞掉失敗、沿用舊底數（不阻斷管線）。
- `analyzer.py`（692 行）——核心管線，兩種模式自動判別（日常模式：只用 `history/`
  重算市值；對帳模式：`raw/` 有 IBKR 轉錄檔時刷新底數與 TWR 基準）。
  `analyze_ticker()`（124-230 行）算技術信號打分；`build_add_suggestions()`
  （331 行起）算加倉建議；`main()`（392 行起）組裝輸出、寫入三個產物檔。
  加密函式 `encrypt_json`/`decrypt_json`（53-74 行）：PBKDF2-SHA256(30 萬次)+AES-256-GCM。
- `data-public.json`——市場掃描信號，**明文**，頁面直接 `fetch` 讀取。
- `data-private.enc` / `state.enc`——持倉健康、台帳、TWR 基準，**加密**，頁面用使用者
  輸入的密碼在瀏覽器端解密（`index.html:214-221` 用 Web Crypto API）。
- `history/*.json`（58 檔）——各股票日線，`fetch_prices.py` 產出，`analyzer.py` 消費。
- `index.html`（457 行）——頁面本體，單檔 HTML（同 `skills/pwa-pages.md` 慣例）。
  密碼輸入框 `pwInput`（153 行），`PW_KEY = "tradingAnalyzerPw"`（194 行，
  localStorage key，與 `expense-tracker.html` 的 IBKR 卡共用同一把密碼，見 README.md:31-32）。
- `ibkr_trader.py`（75 行）——**不獨立執行**，是給 Claude session 內半自動下單用的
  system prompt/watchlist 文字模板，不是管線一部分。
- `signals.py` / `backtest.py`——README.md:34 明確標註「舊原型，不在使用」，
  改動前先確認使用者是否真要重啟這條路，不要當成主要邏輯來源。
- `.gitignore`——排除 `raw/`（對帳模式的臨時轉錄檔，含真實持倉數字，不入庫）。

## 資料流

```
UTC 13-21 點每小時（美股交易時段，週一至五）── GitHub Actions（trading-daily.yml）
  fetch_prices.py → history/*.json（無新行情不重寫，靠此判斷要不要 commit）
  flex_account.py → raw/flex_account.json（失敗不阻斷，沿用舊底數）
  analyzer.py     → data-public.json / data-private.enc / state.enc
  git commit + push → GitHub Pages 自動發布
```
（2026-07-18 由「收盤後 21:40 UTC + 次日 09:40 UTC 補漏跑」改為交易時段內每小時跑，
用戶要求讓 HTML 頁面資料每小時刷新，見下方「已知坑」的相關記錄。）

- `index.html` 讀 `data-public.json`（`index.html:228`，明文，任何人可看）與
  `data-private.enc`（`index.html:246`，需密碼解密才能看持倉）。
- 對帳模式（改真實持倉底數）不在自動化裡，是 Claude session 手動流程，
  完整步驟見 README.md 36-52 行「對帳流程」，此處不重複。

## 高頻修改操作

**加一檔股票進監控**：改 `universe.json` 加一筆 `{symbol,name,etf,contract_id:null}`，
下一次 `trading-daily` 跑時 `fetch_prices.py` 會自動抓歷史、`analyzer.py` 自動納入掃描，
不需要手動回填 `history/`（README.md:56）。

**改信號打分規則**：全部邏輯在 `analyzer.py` 的 `analyze_ticker()`
（124-230 行），例如 RSI 超賣/超買閾值在 178/180 行（`<30`/`>70`）、
MA20/MA50 金死叉在 168-172 行、評分轉建議的門檻在 201-210 行
（`score>=4` 強烈買入 … `score<=-4` 強烈賣出）。改完閾值即生效，
下次 Actions 跑或本地手動跑 `python3 trading/analyzer.py --password-file ...` 驗證。

**改加倉建議規則**：`build_add_suggestions()`（331 行起），目標倉位比例讀
`state.enc` 裡加密的 `targets` 欄位（不在 git 明文中），改比例要解密 state 再重跑
管線，見 README.md:61-63。

**⚠️ 每日 Telegram 新聞摘要已於 2026-11-03 退訂刪除**（`daily-portfolio-news.yml`、
`.github/scripts/portfolio_news.py`、`.github/data/ibkr-positions-fallback.json`、
`tools/check-morning-positions.py` 一併刪掉）。用戶原話：「其實這個我也沒啥看」。
理由：對 80/20 二十年持有、不做擇時的策略，**每日新聞按定義不可操作**——日漲跌、
RSI、52 週位置、機翻頭條，沒有一項能改變明天做什麼，而那個「買入建議」直接跟
策略相反。把它做得更先進只會得到一份更精緻的、依然不看的東西。
**壓倒性的證據**：它 2026-10-31 與 11-03 兩次 `conclusion: failure`（換成 CSPX 後
Yahoo 不認光禿禿的 `CSPX`，要 `CSPX.L`；而且第一檔取不到價整個腳本就死），
用戶兩次都沒收到、也沒發現。一份停了兩次都沒人想起的日報就是該退訂的日報。
改由「只在有事時說話」接手，三件事：`drawdown-check`（大跌）、
`allocation-check`（偏離再平衡）、**butler-bot 的管線看門狗**（停更）。

## 牽一發動全身

- **history bars 格式**：`["YYYY-MM-DD", o, h, l, c, v]` 升序、留最近 320 根
  （README.md:68）。`fetch_prices.py` 產出、`analyzer.py` 的 `load_history()`/
  `validate_bars()`（235-263 行附近）消費——改這個陣列結構，兩邊都要同步改，
  且 `analyze_ticker()` 內用固定索引 `b[4]`（收盤）、`b[5]`（量）取值，改欄位順序
  會直接讀錯資料且不報錯。
- **加密封裝格式**（`{v,kdf,iter,salt,nonce,ct}`）：`analyzer.py` 的
  `encrypt_json`/`decrypt_json`（Python/cryptography）與 `index.html` 的
  `decryptEnvelope()`（214-221 行，Web Crypto API）是**兩套獨立實作、同一格式**，
  改 KDF 迭代次數、演算法或欄位名稱，兩邊必須同步改，否則頁面端解密會直接失敗
  （無版本協商機制，`v` 欄位目前恆為 1，未做多版本相容判斷，未查證）。
- **IBKR Flex 密鑰**（`IBKR_FLEX_TOKEN`/`IBKR_FLEX_QUERY_ID`）現在只有
  `trading/flex_account.py` 一處讀取（早報那一處已隨 2026-11-03 退訂刪除）。
  連帶好消息：下方「已知坑」裡「兩個 workflow 搶同一份 Flex 報表撞 1001」
  那個約束**消失了**，現在只剩一個消費者。

## 自動化（GitHub Actions）

- **`trading-daily.yml`**：UTC 13-21 點每小時（美股交易時段，週一至五），跑
  `fetch_prices.py → flex_account.py → analyzer.py`，成功則 commit+push 到 main
  （`concurrency` group 防重疊執行，有 `git pull --rebase` 防推送衝突，
  見 yml 註解「2026-07-12 曾因此推送被拒」）。需要 Secret：`ANALYZER_PW`
  （缺失時私密區停更但公開信號區照跑，README.md:29-30）、`IBKR_FLEX_TOKEN`、
  `IBKR_FLEX_QUERY_ID`。失敗排查：倉庫 Actions 頁看 `trading-daily` 執行日誌。
- **`daily-portfolio-news.yml`**：已於 2026-11-03 刪除（見上方退訂說明）。
- **「大批量數據走 CI 不走 Claude」規則的落點**：58 檔×320 根 K 線的抓取與計算全部
  在這兩個 workflow 裡跑完，Claude session 只在「對帳模式」時經手少量帳戶級 JSON
  （positions/summary/trades/perf，通常幾十行），不逐筆抄寫價格數據——這正是
  `dispatch.md` 教訓紀錄 2026-07-10 那條規則的具體實現案例。

## 已知坑

- 兩套 Flex 拉取實作重複（見上「牽一發動全身」），改帳戶欄位解析邏輯容易漏改一邊。
- `analyzer.py` 對「持倉但不在掃描名單/無歷史」的股票會退化成按成本估算市值並記警告
  （analyzer.py:561），不是精確值，深度對帳前不要用它算精確損益。
- `data-private.enc`/`state.enc` 解密密碼與 `expense-tracker.html` 共用同一
  localStorage key `tradingAnalyzerPw`，改其中一邊的密碼機制要考慮另一邊是否受影響。
- ⚠️ **`ErrorCode=1001` 遇到先做這一件事：換 `ndcdyn` 主機再送一次**（2026-08-12 查清）。
  同一個 token、同一分鐘：`gdcdyn` 回含糊的 `1001 Statement could not be generated`，
  `ndcdyn` 回明確的 **`1018 Too many requests have been made from this token`**。
  **1001 常常只是限流的偽裝**，而下面兩條「Query 定義殘缺」的結論就是這樣被誤導出來的
  ——同一個問題誤診三次（2026-07、2026-08 初、2026-08-11），每次都往 Query 定義查。
  判別法：`python3 tools/flex-doctor.py`（跑在 CI，凭证在 Secret 裡），它會兩台主機都試。
  另一個一直被忽略的線索：**網頁手動跑得出報表**——網頁走登入 session，不吃 token 額度，
  所以「網頁行、程式不行」正是限流的典型症狀，不是 Query 壞掉。

- ⚠️ **但「用量超標」不是完整答案——真正的病是重試把偶發放大成永久**（2026-08-12 用戶
  質疑「之前用了那麼久都沒事」後重算，訂正上一條當天的初版結論）。把數字攤開：
  | | 一切正常 | 一旦開始失敗 |
  |---|---|---|
  | trading-daily | 9 次/天（一發就中） | 9 × 4 次重試 = 36 |
  | 早報 | 1 次 | × 8 次重試 = 8 |
  | 合計 | **約 10 次/天** | **40+ 次/天** |
  也就是說 40 次/天**只在已經壞掉時才成立**，它是結果不是起因——正常運作是 10 次/天，
  所以能連跑好幾週沒事。真正的機制是**沒有出口的迴圈**：一次偶發失敗 → 重試把當天
  流量翻四倍 → 1018 被觸發並維持 → 隔天一開始就在超標狀態 → 又是 40 次。
  **失敗本身就是產生額外流量的來源，所以它永遠爬不出來。**
  修法是切斷放大器：Flex 一天只抓兩個時段（UTC 13/20）、重試減到 2 次、手動觸發預設
  不抓，**即使整天全失敗也只有 6 次——比健康時的 10 次還少**，所以有機會自己恢復。
  誠實標註（未查證）：IBKR **沒有公布每日上限**（公開文件只提每秒約 1 次的限制），
  所以「10 次在額度內、40 次超標」這個門檻我沒有證據，只有 1018 這個實測事實。
  另一個併存的可能：IBKR 對**同一個 Query** 有生成冷卻期，而 trading-daily 從 2026-07-18
  起改成每小時打同一個 query id（在那之前一天只打一次）。兩種機制都被同一個修法蓋住，
  暫時無法區分——真要區分得拿一整天的乾淨數據觀察。

- **（已被上一條修正，保留供對照）2026-07-16~18 曾判定根因是 Flex Query 定義殘缺**：一開始誤判是 `trading-daily` 與 `daily-portfolio-news`
  共用同一組 Flex 憑證、實際執行時間點太接近導致 IBKR 報表生成冷卻期衝突，因此把
  `daily-portfolio-news` 的排程改了兩次（先避開 1 小時，再改到用戶指定的柬埔寨 9 點）；
  但改完排程後、手動觸發驗證仍然 100% 失敗（且觸發時間點離另一個 workflow 已超過
  3.5 小時，遠超正常冷卻期），才確認真正原因是 IBKR 帳戶那邊的 Flex Query 定義本身
  缺 Section（只有 NAV 沒有 Cash Report / Open Positions，且 NAV 裡也只勾了
  Report Date 一個欄位）——報表天生生成不出完整數據，跟哪個時間點請求無關。
  **教訓**：`1001` 報錯本身模糊、不能只從症狀反推「服務器忙/衝突」這類猜測性根因，
  收到同一報錯連續多天出現時，優先直接讓用戶到 IBKR Client Portal → Reports →
  Flex Queries 把對應 Query 手動「運行」一次核對，比在我們這端猜測排程/頻率因素
  快得多、準得多。修復後的 Query 需要三個 Section 都在：**Cash Report**（Currency/
  Starting Cash/Ending Cash/Ending Settled Cash）、**Net Asset Value (NAV) in Base**
  （至少 Report Date + Cash + Stock + Total）、**Open Positions**（Currency/Asset
  Class/Symbol/Quantity/Cost Basis Price/Position Value/Open Price/Mark Price 等）；
  `flex_account.py` 的殘缺報表校驗（見檔案內註解）就是靠這三塊互相對帳（持倉市值+
  現金 應約等於 NAV Total，容差 5%）。
- **2026-11-18 起下面這條已解決**：`analyzer.write_encrypted()` 先比對明文 HMAC（旁檔
  `state.enc.mac`／`data-private.enc.mac`：「明文 HMAC 密文 sha256」，HMAC key 由
  ANALYZER_PW 經 PBKDF2 固定鹽導出），明文沒變就不重寫 .enc；自檢在 `check-prices.py` 第【5】組。
  加密寫入一律走 `write_encrypted`，別再直接 `open(...).write(encrypt_json(...))`，否則旁檔脫節
  （脫節時會因密文 sha 對不上而照常重寫，不會漏寫，只是又變回每次提交）。
- （舊）**`trading-daily.yml` 改成每小時跑後，`state.enc` 幾乎每次都會判定「有變化」並
  提交**：因為加密用隨機 salt/nonce，即使底層持倉數據完全不變，密文每次也不同。
  這是預期行為（用戶要的就是 HTML 頁面每小時刷新），不是 bug，但意味著 main 的
  提交歷史會變得密集（工作日每小時一次），提交訊息已改成帶時鐘點的
  `hourly data update YYYY-MM-DD HH:00 UTC` 格式，方便日後排查。
- **AI 點評改為自動生成（`trading/ai_note.py`，2026-08-04）**：在 `analyzer.py` 之後跑，
  用 Gemini 免費檔（需 repo Secret `GEMINI_API_KEY`）把當天數字翻成 3-5 句人話，
  直接改寫 `data-private.enc` / `state.enc`（加解密函式從 analyzer 匯入，不重複實作）。
  每天只生成一次（`state["ai_note_date"]` 等於今天就跳過），缺密鑰／網路失敗一律
  exit 0 保留舊點評。`analyzer.py` 只在有手寫 `raw/ai_note.md` 時才覆蓋點評，否則
  從 state 原樣帶走（analyzer.py:662-686），所以自動點評能活過後續每小時的運行。
  **改它之前先讀 `tools/check-ai-note.py`**：模型輸出裡凡是帶小數點或 >=1000 的數字，
  都必須能在餵進去的事實裡找到，否則整段丟棄。這道防線是因為 2026-07/08 兩次
  「頁面上出現錯誤金額」導致用戶不再信任帳目才加的，不要為了「每天都有話說」而放寬。
  另：生成點評會把淨值/持倉金額發給 Google，用戶 2026-08-04 知情並同意。
- **Gemini 免费档接入的三个坑（2026-08-05 上线当天连踩，各花一轮 CI 才发现）**：
  (1) **模型名写死必踩 404**——`gemini-2.5-flash` 对用户的密钥不存在；且 ListModels
  列出的模型未必可调用（`gemini-2.5-flash-lite` 列在清单里但调用 404）。解法是问
  ListModels 拿清单 ＋ 按偏好**轮流试**，不是挑一个。
  (2) **思考 token 算进 maxOutputTokens**——`gemini-flash-latest` 现指向 Gemini 3 系列，
  不吃 `thinkingBudget=0`（Gemini 3 改用 `thinkingLevel`），给 2000 仍返回
  `finishReason=MAX_TOKENS`，正文被截成半句话。偏好顺序把无思考的 `gemini-2.0-flash`
  排前面，并按 finishReason 拒收。
  (3) **密集手动触发会打光免费额度**——为了验证连按四次 workflow_dispatch，第四次起
  全部 429。**验证这类外部 API 集成时，改动要一次做足再触发，不要边改边试**；
  被 429 挡住时看不出前面的修复对不对，反而更慢。
- **教训（比上面三条更重要）**：LLM 生成的内容进页面前，「已经存进去的旧内容」也要体检。
  第一次成功调用写进去的半句话，因为占着当天日期，后续运行全部跳过，一直挂在页面上——
  把关只做在「新产出」上是不够的。现在 `ai_note.py` 每次运行先检查已存点评，
  不合格就连日期一起清空，且这一步排在「有没有密钥」之前。
- **2026-08-05 当天把点评供应商从 Gemini 换成 Agnes**（用户决定）。Agnes 是 OpenAI 兼容
  接口，跟 butler-bot、记帐工具共用同一把 key：`POST {base}/chat/completions`、
  `Authorization: Bearer <key>`、默认 `agnes-2.5-flash` @ `apihub.agnes-ai.com/v1`
  （正本在 butler-bot 的 `src/ai.js`，改默认值时两边一起看）。仓库 Secret 是
  `AGNES_API_KEY`，可选 `AGNES_MODEL` / `AGNES_BASE_URL` 覆盖。
  **Agnes 分 .cn / .com 两站，key 不通用，打错站报「无效的令牌」**——看着像 key 错，
  其实是站点错（butler-bot 与 Qwen 中国站/国际站踩过同款坑）。
  换供应商只动了 `call_agnes()` 一个函数：防编造数字、拒收半句话、清除坏点评三道防线
  与供应商无关，原样适用——接入新 LLM 时把关逻辑不要跟调用逻辑缠在一起，就是为了这个。
- **1001 第二次復發（2026-08-04~06）與「不要什麼都丟回給用戶」的教訓**：同一個
  `ErrorCode=1001` 在 2026-08 初再次連續多天出現，且**兩個 workflow 同時失敗**
  （早報 8/8、trading-daily 4/4），但用 IBKR MCP 連接器 `get_account_positions`
  查帳戶本身完全正常——證明壞的只是 Flex 報表通道，不是帳戶或憑證。
  用戶明確要求（2026-08-06）：「以後這類型的情況你們直接動手，真的不行再給我」。
  **所以順序是：先把自己這端能修的全修完、把傷害降到最低，再把真正只有用戶能做的
  那一步（登入 IBKR 改 Query 定義，需要他的登入態與 2FA）單獨列出來給他。**
  當時自己動手修的兩件事：(1) 早報的 fallback 持倉原本**寫死在程式碼裡且已過期**
  （IBIT 357.57 股，實際 407.57 股）——Flex 一掛就拿錯數字算錢，已抽成
  `.github/data/ibkr-positions-fallback.json`，用連接器讀到的真實持倉刷新，
  帶 `as_of` 欄位、超過 14 天未刷新會在 Telegram 提示；
  (2) 重試從 8 次×45 秒縮成 4 次×30 秒（1001 若是定義問題，長重試只是白等 6 分鐘），
  並把「服務端繁忙、非配置問題」這句誤導性文案改掉——它會讓人以為等等就好。
  **刷新 fallback 的做法**：Claude session 裡呼叫 IBKR MCP 的
  `get_account_positions`，把 `position`/`average_price` 填進該 JSON 的
  `qty`/`cost` 並更新 `as_of`。這是目前繞開 Flex 的唯一可靠通道。
- **`plan.html` 进度推演页（2026-08-05）**：纯前端蒙特卡洛，不碰管线、不产生新数据文件。
  复用 index.html 的解密函数与密码 key（`tradingAnalyzerPw`），带入 `account.net_liq` 与
  IBIT 权重当默认值。改它要知道的三件事：
  (1) **页面自带自检**（`selfTest()`）：把波动设 0，模拟值必须等于年金终值公式，误差 >0.5%
  就在页尾显示红字。改 `simulate()` 后先看这行还绿不绿，比肉眼查快得多。
  (2) **纵轴必须是对数刻度**：线性刻度下 30 年后的 p90 能到 $13M，把目标线压成底部一条缝，
  等于图白画。（第一版就是这样，截图才看出来。）
  (3) **默认 IBIT 预期年化 15% 是刻意的**——那是「跟纯 VOO 打平」的分水岭，用户一打开
  就看到两者持平，往上拖才代表看好。这个默认值本身就是页面要传达的结论，别随手改成别的数。

- **`fund.html` 作业系统简报页（2026-08-16）**：用户看到 IG 上一组「AI 避险基金作业系统」
  信息图，要同样的东西但接真数据。七个区块：绩效／每日扫描＋新闻／组合配置／风险指标／
  即时部位／再平衡／管线状态。跟 `index.html` 共用 `data-public.json`、`data-private.enc`
  与密码 key `tradingAnalyzerPw`。改它要知道的四件事：
  (1) **风险指标全是前端现算的**（夏普、波动率、最大回撤、VaR、ES），后端没算好送过来。
      来源优先用 `PRIV.twr_daily`（analyzer 导出，出入金已用「持仓×价差」精确剔除），
      只在该字段缺失时才退回从 `nav_series` 推、用 6% 阈值猜转帐——**退路法会把真实的
      单日暴跌当成入金剔掉，回撤因此偏轻**，所以走退路时页面会明写「目前为估算」。
      别为了省事把主来源拿掉。
  (2) **页内自带算法自检**（`runSelfTest()`）：用手算得出答案的序列验回撤／累积／
      暴跌不被误剔／样本不足要拒绝，不过就在页尾显红字。改 `riskMetrics()` 后先看这行。
  (3) **`news.json` 是明文公开的**，只按 `universe.json` 那份本来就公开的名单组织。
      「哪几檔是我的持仓」由前端解锁后自己比对高亮——**不要**把任何 state.enc 的东西
      写进 news.json，`tools/check-fund.mjs` 有两条断言专门守这件事。
  (4) 原图那些数字（+28.64%、夏普 2.18、扫描 200+ 来源、压力测试 2008）是营销模板数。
      这页的原则是**没有的数据就不做那一块**，不填好看的数字。要加区块前先问「这个数
      我们真的有吗」。

- **`board.html` 券商风格自选股看板（2026-10-07）**：用户看到一个终端里的台股/美股券商表格
  插件（darrell-tw/darrelltw-mods 的 tw-stock-mod），要同样的版面但接本管线的美股数据。
  三个分页：自选股（代号/名称/现价/涨跌/涨跌%，指数列 SPY/QQQ/DIA/IWM，搜索＋筛选＋
  点表头排序，宽屏超过一屏分左右两栏）、损益（持仓表＋合计＋摘要）、趋势图（读
  `history/SYM.json` 画 SVG K 线＋量＋20/50 日均线，不引外部库）。改它要知道的四件事：
  (1) **近即时报价（2026-10-07 起）**：页面开着时浏览器直连 CNBC restQuote
      （`quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=A|B…`，
      免 key、`Access-Control-Allow-Origin:*`、一次回 58 档、约 0.1~0.3 秒），常规交易时段每 45 秒、
      其余时段每 5 分钟轮询，`document.hidden` 时暂停、回前台立即补抓。盘中复测（美东 09:52~09:58，
      GitHub runner 4 次采样）：`last_time` 形如 `2026-10-07T09:52:11.126-0400`（有毫秒、时区无冒号，
      解析时要补冒号）、中位延迟约 0 分钟、`realTime:"true"`、SPY/AAPL 与 IBKR 即时价差 0.01~0.2、
      58 档齐全、无限流迹象。**风险：这是非官方端点**，没有 SLA，可能随时改版/限流/收费；
      所以页面设计成「失败即退回每小时 data-public 价」：失败后保留上次好价最多 150 秒
      （避免偶发一次失败就闪烁），之后整体退回并在状态条与页脚标示；恢复后自动切回。
      取舍：只用常规盘价（`last`），盘前盘后价（`ExtendedMktQuote`）一律不用；**前收 = last − change**，
      不要直接用 `previous_day_closing`（收盘后它会变成当天收盘价）。中位延迟只在 `REG_MKT` 的报价里算，
      非常规时段页面改写「非常规交易时段，显示最近常规收盘价」。
      **缺档处理**：CNBC 没回（`code≠0`/无价）的代号沿用 data-public 每小时价，该行标「延迟」小标记
      （整体退回时不逐行标）；持仓行同理沿用 IBKR 每小时价与 `daily_pnl`。有即时价的持仓：
      市值 = 股数×即时价，今日损益 = 股数×(即时价−前收)。**隐私**：请求只带 58 档公开代号，
      `credentials:omit`、`no-referrer`、无 body，自检 F6~F9/F35 守着。`window.BOARD_CFG` 可覆盖
      地址与间隔（测试用）。页脚仍明说「不是 IBKR 价格」，持仓与成本是每小时 IBKR 数据。
      趋势图仍是日线，不跟即时价动。
  (2) **名单读 `data-public.json` 的 `tickers`**（它就是 `universe.json` 58 档的扫描结果），
      `check-board.mjs` 断言两者代号一致；英文名在页内 `EN_NAMES`，universe 加股票时一并补，
      自检会点名漏的。
  (3) **损益只用持仓的 `qty/avg_price/price/daily_pnl` 四个字段现算**，不信 `upnl/value`
      那些已四舍五入的小计；解密沿用 `decryptEnvelope` 与 `tradingAnalyzerPw`。
      **没存密码时根本不请求 `data-private.enc`**，「持仓」筛选也等解锁后才出现——
      别在未解锁时露出哪几档是持仓（与 fund.html 同一条底线）。
  (4) 绿涨红跌（美股）；方向按「显示出来的四舍五入值」判，免得 +0.00% 却标绿。
  自检 `node tools/check-board.mjs`（155 项，F 区拦截假 CNBC 响应：同价／缺档异价／休市／500／乱格式／超时／先好后坏／页面隐藏暂停，固定 fixture 手算，推导写在文件头），
  `python3 tools/check-all.py` 已含，CI job 叫 `board`。
  未做：逐笔推送（现为 45 秒轮询）、台股、盘前盘后价、自定义自选清单（现在就是 universe 那 58 档）、
  分时图（只有日线）。
- **自动下单：个人帐户目前做不到（2026-08-16 查证）**。用户问过「扫到目标价就 Telegram
  问我，我点确定就下单」。前半段已经做了（在 butler-bot，见下），**后半段卡在券商那端**：
  IBKR 的 OAuth 1.0a 明确只开放给机构客户，OAuth 2.0 对个人「still being considered,
  no ETA」；零售帐户存取 Web API **只被批准走 Client Portal Gateway**——那是一支要手动
  输入帐密＋2FA 登入的 Java 程式，session 会过期，等于每天要人去点一次。
  **所以不要再叫用户去申请 OAuth，他申请不到。** 想真的无人值守下单只有两条路：
  养一台常开的机器跑 CP Gateway（每天手动登入），或等 IBKR 开放 OAuth 2.0。
  两条都不划算时，现行做法（Telegram 推送＋下单参数卡片，用户在券商 App 按最后一下）
  已经是成本最低的解。将来若 OAuth 开放，要改的只有 butler-bot 那支 `buildOrderTicket`
  旁边加一段送单，其余流程不动。
  来源：interactivebrokers.com/campus 的 Web API 文件（沙盒连不上该站，是用 WebSearch
  查到的官方说明；要复查请走 CI 通道或本机）。
- **目标价盯盘在 butler-bot，不在这个仓库**（2026-08-16）：`src/cron/watchlist.js`
  每 5 分钟跑一次（Cloudflare cron），美东 04:00-20:00 含盘前盘后，行情走 Yahoo 的
  chart 接口（`src/providers/quote.js`）。**为什么不放 GitHub Actions**：它的 cron 最短
  5 分钟且免费档实际常延迟 10-20 分钟，盯目标价会漏。触发后那条会自动 disarm，等用户
  按按钮才恢复——不这样做，价格在目标价附近来回穿越会每 5 分钟推一条。

- **新闻因子接进打分（2026-08-16，用户要求）**：用户问「能不能用新闻预测买卖信号」。
  **我明确说过不推荐**，理由三条都有实证：RSS 是滞后的（价格几分钟内就消化完，我们
  每小时抓一次）、关键词情绪表很粗（`beat` 在 earnings beat 与 beaten down 里意思相反）、
  Yahoo 的 ticker RSS 常混进泛市场文章（同一篇同时挂在 GOOGL/AMZN/KO 底下，去重时实证）。
  用户仍要求接进去，于是做了，但配三道保险——**要放宽任何一道，先看 `tools/check-news.py`
  第【7】组，那里每条都有断言钉着**：
  1. **最多 ±1 分**。买卖阈值是 ±2（偏多/偏空）、±4（强烈），所以新闻**永远无法单独
     产生一个信号**，只能在技术面已贴近阈值时推一把。
  2. 少于 2 条不给分，多空条数相等不给分。
  3. 给分必进 `signals` 清单、输出 `news_score`，页面信号卡上标出「新闻 +1／-1」，
     准不准用户自己看得见。
  开关：环境变量 `NEWS_FACTOR=0`。
  **想验证它到底有没有用，现在验不了**——RSS 只给 48 小时，没有历史新闻可回测。
  `news-history.json` 从这天起累积每檔每日新闻条数，攒三到六个月才谈得上回测。
- **新闻量异常（spike）**：`news-history.json` 存每檔每日条数，今日条数 ≥3 且达近期日均
  2.5 倍就报。**只报「有事发生」，绝不报方向**——方向靠关键词判不可靠，但发文量是数
  出来的，不需要判断语义。页面上那句「不代表该买或该卖」是刻意的，自检里有一条断言
  守着异常区块不得出现买卖字眼。基准至少要 3 天才会开始报。
- **workflow 顺序**：抓新闻**必须排在分析管线之前**（2026-08-16 调整）。analyzer 会读
  news.json 算新闻因子，摆在后面的话每次读到的都是上一小时的旧新闻。

- **決策日誌（`decision_log`，2026-08-25 建）**：`analyzer.build_decision_entry()` 每個交易日
  記一筆，重點是**記下「什麼都沒做」以及為什麼**——只記成交的話，事後無法回答
  「那幾個月明明差了幾個百分點，我為什麼一直沒補」。存在 `state["decision_log"]`
  （留 400 天）與 `data-private.enc`（發到頁面的留 120 天），顯示在 index.html 的
  「🗒️ 決策日誌」區，有成交的那幾天標綠。
  改它要知道的三件事：
  (1) **台賬的日期欄位是 `trade_time`（ISO 時間戳）不是 `date`**，取前 10 位比對。
  (2) **`REBALANCE_TOLERANCE = 2.0` 跟 `build_add_suggestions` 裡 `gap >= 2` 是刻意同一個數**，
  只改一邊會出現「日誌說該補、建議區沒提」的矛盾；`tools/check-decision-log.py` 會擋住。
  (3) **欠配的標的要全部列出，不能只報最大的那個**——SGOV 與現金會占掉權重，
  VOO 和 IBIT 可能同時欠配（實跑真實數據才發現，兩者都差 2.4 點），只報一個會讓人
  以為另一個已到位。
  自檢：`python3 tools/check-decision-log.py`（11 個用例，合成數據、不需密碼，已掛 CI）。

- **持倉股數／現金天生落後一個交易日（2026-10-26 查清）**。使用者加倉後發現「股數沒更新」，
  查出來不是 bug，是兩件事疊起來：
  (1) **`flex_account.py` 用的 Flex Query 週期是 `LastBusinessDay`**，給的永遠是**上一個交易日
  收盤**的持倉。再加上 `.flex-fetched` 一天只抓一次，所以**正常狀態就是落後 1 個交易日**，
  週五買的要等下一個交易日的排程才會進來。這不能修——Flex 就是這樣給資料的。
  (2) **GitHub 的 cron 會延遲甚至整批丟棄**。設的是 `0 13-21 * * 1-5`（每小時），
  實測每天只落地 2~3 次，而且時間點全是延遲一兩小時的（17:41／20:58／23:47）。
  那天週一到 16:21 UTC 一次都沒跑，所以頁面停在**週四**的股數。
  **要立刻追上就手動觸發 trading-daily**（`.flex-fetched` 不是今天的日期時不會被跳過；
  真要強制可勾 `force_flex`）。
  **危險在現金而不在股數**：價格每小時刷新、股數與現金一天一次，所以過期時頁面是
  「新價格 × 舊股數 ＋ 舊現金」。而「建議」與「決策日誌」的「現金足夠／不足」是拿
  `account.cash` 算的——那次使用者現金實際只剩 $7.78，頁面上還寫著 $1,839，
  建議區會告出與事實相反的結論。
  所以 2026-10-26 加了 `#flexStale` 警告區（`index.html` 的 `renderFlexStale()`）：
  落後 **≥2 個交易日**才跳，並明寫「股數和現金是舊的」。
  **落後幾天一定要數 `nav_series`，不能算日曆天數**——日曆天數在每個週一都是 3 天，
  美股假日更亂，會每週誤報一次；`nav_series` 本身是逐交易日的序列，數它比對帳日更晚的
  條目，週末與假日自動不算。`#pfSub` 也改成「N 項持倉 · 股數與現金截至 <日期>」，
  把日期挪到股數旁邊——日期本來就在頁面上，但掛在現金底下的 sub 裡，沒人會聯想到股數。
  自檢：`node tools/check-flex-stale.mjs`（11 個用例，把 `index.html` 裡那兩個函數抠出來實跑，
  不需瀏覽器也不需密碼，已掛 CI）。**它做過變異測試**：放寬門檻、改成算日曆天數、
  文案只說股數、拿掉 `#pfSub` 的日期，四種改法都會讓它紅。

- **長橋（Longbridge）：評估過，決定不接（2026-08-25）**。別再從頭查一遍。
  查到的事實：claude.ai 的 skill 庫與 MCP 連接器registry **都沒有**長橋；但長橋自己站上
  （`https://open.longbridge.com/zh-HK`）有 AI Skill 與 Claude Connector，認證是 OAuth 2.0
  （`https://openapi.longbridge.com/oauth2/token`，REST 走 `/v1/...` Bearer，要註冊 client_id）。
  **不接的理由是用戶在長橋沒有實際倉位**——所以頁面上的淨值、VOO/IBIT 占比、配置缺口、
  `plan.html` 的年數本來就是完整的，接進來只多一個沒在用的券商行情，代價卻是多一套會過期的
  OAuth、多一個會掛的環節、以及**多一個能下單的憑證**（違反本系統只讀的原則）。
  **重新評估的唯一觸發條件：用戶真的在長橋開了倉。** 那時是必須做，因為第二個帳戶一出現，
  頁面的淨值與配置就真的殘缺，`plan.html` 算出的年數會偏。
  副產物：`.github/workflows/fetch-url.yml`（沙盒連不上 `open.longbridge.com`，靠 CI 抓回來的）。

## 配置检查（2026-10-29 建，2026-12-06 改成比特币累积期规则）

政策：**标普一边 75% / 比特币一边 25%**（只算两边占比，SGOV 当现金缓冲/大跌子弹不计入）。**标普一边 = VOO+CSPX+VUAA 市值合计**（`allocation-policy.json` 的 `members`；CSPX、VUAA 是爱尔兰上市、伦敦交易、美元计价的同指数 ETF）；**比特币一边 = IBIT＋以后可能换的 IB1T／BTCN**。**政策只放 `trading/allocation-policy.json`（规则，无任何数量或金额）**。

**比特币累积期规则（`btc_accumulation`，2026-12-06 用户拍板）**：
- 持有比特币总数**未满 1 个**：比特币一边占比**低于 20%** 才提醒「卖 CSPX 补回目标」；**超过上限不提醒、不卖**（目标是累积，`upper_alert` 为空）。恰好 20% 不提醒。
- **满 1 个之后**：比特币一边不再参与再平衡提醒（不补），新钱全买标普那一边；高位卖出例外见「补仓价位提醒」一节。
- 持有比特币数 = **IBIT 股数 × `btc_per_ibit_share`**（参考日 2026-12-06 用 IBIT 收盘 ÷ 当日比特币价推算；每年按 `annual_fee`（0.25% 管理费）复利递减，`btc_per_share()`）。股数取自解密后的 `positions[].qty`（IBIT 不在持仓记 0；在但股数不是数字判缺失）。**只按 IBIT 股数估算**：换成 IB1T／BTCN 后它们的每股比例没登记，要先补比例再用，否则会低估比特币数、一直停在累积期。
- 缺失只在「标普三者都没有」、比特币一边一只都没有、或 IBIT 股数不合法时才判。标普一边是补数，不单独提醒。

- 算法＋自检：`tools/check-allocation.py`。纯函数 `evaluate(values, policy, ibit_qty, today)` 回 ok / breach / missing；
  `python3 tools/check-allocation.py --selftest`（累积期 19.9% 提醒、20%／40%／60% 不提醒；满 1 个后 10%／60% 都不提醒；年费递减算出 1 年后每股比例约少 0.25%、1758 股参考日满 1 个而一年后掉回累积期；含 VOO+CSPX 混持、只有 CSPX/VUAA、BTCN 计入比特币一边、三者全无判缺失、股数缺失判缺失、
  SGOV 不计入、错密码判缺失、用真加密函数造假 `data-private.enc`（带 IBIT 股数）的端到端、政策文件字段与补仓价位 17.08、通知文案不含任何数字）。已登记 `check-all.py`
  （名字 `allocation`）与 `checks.yml`／`ci-decide.py`。
- 定期跑：`.github/workflows/allocation-check.yml`，每月 1、15 号 UTC 14:00，可手动触发
  （Actions 页 allocation-check → Run workflow）。通知沿用 `tools/ci-notify.py`：低于下限开 issue
  ＋ Telegram（issue 标题沿用「配置偏离…」，正文改成比特币累积期口吻），已有就静默，回到下限以上自动关；拿不到数据另开一个「缺数据」issue。
- 数据来源：解密 `data-private.enc` 的 `positions[].value`（需 Secret `ANALYZER_PW`），
  **没有另打 IBKR Flex**——Flex 按 token 限流，上面 1001/1018 那条的教训。代价：数据新旧
  跟随 trading-daily 的持仓底数（Flex 失败时沿用旧底数，占比也就是旧的）。
- 坑：(1) 仓库公开，Actions 日志与 issue 都是公开的：`--run` 只印状态不印数字，通知文案
  不得含任何数字（自检逐字拦，加文案时别写金额/百分比/股数）。(2) 缺 VOO 或 IBIT 必须判
  缺失而不是通过；但 IBIT 值为 0（清仓）是真实状态，判超限。(3) 浮点：恰好 5 个百分点
  （如 25% 对 20%）算出来可能是 0.05000000000000002，比较时带了 1e-9 容差。
  (4) 改了政策的目标/下限/价位，自检里「政策文件」那一项会因为数值对不上而红，要同步改自检。
- **CSPX 的 symbol（2026-10-29 判断，未实测）**：持仓 symbol 取自 Flex `OpenPosition` 的 `symbol` 属性
  （`trading/flex_account.py`），IBKR 对伦敦 ETF 的该属性就是裸代码 `CSPX`／`VUAA`（交易所在另一个
  `listingExchange` 字段，不进 symbol），所以政策直接写这两个代码。**两个疑虑**：(1) 若实际带后缀或
  大小写不同，会被判「标普一边缺失」开缺数据 issue——到时把真实 symbol 补进 `members`；(2) CSPX／VUAA
  已于 2026-10-29 加进 `trading/universe.json`（见下节），换仓后按市价计市值。

### 美国资产遗产税提醒（2026-10-29 加，同一脚本同一排程）

用户是马来西亚居民，**美国资产超过 $60,000 身故时要交美国遗产税**；他把 VOO 换成爱尔兰的 CSPX 后，
美国资产只剩 IBIT、SGOV、现金。**美国资产合计 ≥ $50,000（`allocation-policy.json` 的 `us_situs.alert_usd`，留 $1 万缓冲）就提醒**，
到时再决定把比特币部分换成 iShares Bitcoin ETP（BTCN／IB1T，瑞士发行，非美国资产）。

- 判定从保守：持仓里**不在 `us_situs.non_us_symbols`（CSPX／VUAA／SXR8／IB1T／BTCN）的代码一律算美国资产**
  （VOO、IBIT、SGOV、任何未知代码）；**账户美元现金也算入**（取自 `data-private.enc` 的 `account.cash`；
  IB LLC 是美国券商，现金是否算美国资产未查证；负现金不抵扣）。
- 纯函数 `evaluate_us_situs()` 回 ok / over（≥ 提醒线）/ missing；已超线时缺现金仍报 over。自检在 `check-allocation.py --selftest`
  （IBIT+SGOV 低于线 ok、加现金刚好到线 over、CSPX/BTCN 不计、未知代码计入、缺数据 missing、文案无数字）。
- 通知：独立标题的两个 issue（超线／缺数据）＋ Telegram，文案与日志**不含任何数字**；回到线下自动关。
  workflow 输出 `us`／`usmissing`。没有新增检查文件，所以 `check-*` 计数不变。

## 伦敦美元线 CSPX／VUAA 行情（2026-10-29 建）

- `board.html` 的 CNBC 近即时报价**排除 CSPX／VUAA**（`NO_LIVE`）：CNBC 按裸代号会认成别的标的，价格会张冠李戴；这两档用 data-public 的收盘价。

- `universe.json` 条目可带 **`stooq`／`yahoo` 行情代码覆盖**（缺省用 symbol）：CSPX＝`cspx.uk`／`CSPX.L`
  （contract_id 76023663），VUAA＝`vuaa.uk`／`VUAA.L`（366244335），都是 LSEETF、美元计价。
  `analyzer.py` 持仓市值＝数量×history 最新收盘价（`sig["price"]`），所以进了 universe 就不再按成本估。
  两档也加进 `BROAD_INDEX`（与 VOO 同指数，适用打折加大定投规则），会跑技术打分、出现在榜单里。
- **币种／量级护栏（`fetch_prices.py`）**：伦敦线可能以 GBp（差约 100 倍）或 GBP（差约 1.27 倍）报价，
  估值会静默错。两道闸：(1) Yahoo `meta.currency` 不是 USD 直接拒绝；(2) universe 的 `usd_guard`
  `{ref:"SPY", ratio, tol}`：该档最新收盘 ÷ SPY 同日收盘，必须落在 ratio±tol（现为 ±10%，CSPX 约 1.08、
  VUAA 约 0.194，2026-10-29 用 835.29／149.80 对 SPY 772.31 定），否则判该源失败、不写入、走备援，
  都失败就计入失败档（超过 1/4 才让 CI 红，但该档 history 不更新、analyzer 会报缺历史）。
  基准读不到也拒绝。**ratio 会随累积型 ETF 分红再投缓慢漂移（每年约 1 个点）**，若某天护栏误拒，
  先确认币种没错，再按当时的比值更新 ratio。
- 自检：`tools/check-prices.py` 第 4、5 段（美元量级接受、GBp/GBP 拒绝、Yahoo 币种闸、universe 登记、
  假持仓含 CSPX 在临时目录跑真 analyzer，市值＝数量×最新收盘且无「按成本估算」警告）。
  该检查现需 `cryptography`（`checks.yml` 的 prices 任务已装）。
- 首次验证：`.github/workflows/price-doctor.yml`（手动触发，可选 `only`，把抓到的 history 写回触发分支，
  日志印最新收盘）。`ONLY=CSPX,VUAA` 环境变量也可用于 `fetch_prices.py` 只抓指定几档。
- `check-board.mjs` E3 对「已有 history 但还没被 trading-daily 分析进 data-public」的新票放行（过渡中，最多 5 档）。

## 大跌开枪提醒（2026-10-29 建）

用户把 SGOV 当大跌子弹。规则：VOO 收盘价较**过去 252 个交易日最高收盘价**跌 ≥20% → 一级提醒
（卖一半 SGOV 买入）；≥30% → 二级（卖剩下一半）；回到 <15% 才解除（15%~20% 保持原状，防抖）。

- 算法＋自检：`tools/check-drawdown.py`（纯函数 `evaluate(closes, prev)`＋`--selftest`），登记
  `check-all.py`（名字 `drawdown`）与 `checks.yml`／`ci-decide.py`。行情读 `trading/history/VOO.json`
  的收盘价（第 5 列），不足 252 根用现有全部并在正文注明；少于 20 根、含非法价、或最后一根离今天
  超过 10 天判「行情缺失」另开 issue。
- 定期跑：`.github/workflows/drawdown-check.yml`，2026-11-18 起由 trading-daily **成功完成后**的
  `workflow_run` 触发，gate job 只放行美东 16:15 之后／09:30 之前那几轮（盘中 K 线没走完不判）；
  另留周一至五 UTC 23:43 cron 兜底（trading-daily 整天挂掉时靠它判「行情过期」），可手动触发。
  原本固定 22:30 cron 会抢在 trading-daily 推数据之前跑、读到前一天收盘（11-17 实测）。**不提交状态文件**：上一状态 = 有没有开着的同名 issue（二级 issue 开着=2，一级开着=1）。
  读 issue 失败时整轮罢工（退出码 1），不能当「没有」，否则回落区间里会误关提醒。
- 级别 → issue：level≥1 时一级 issue（标题「大跌一级提醒…」）开着，level=2 时二级 issue（标题不同，
  所以能在一级之后再开一次）也开着；回到 <15% 两个自动关。一步跌穿 30% 两个一起开。二级之后回到
  20%~30% 之间保持二级，直到 <15% 才全解除。
- 公开仓库铁则：提醒只写 VOO 跌幅百分比与日期（公开行情）；脚本不读持仓，**文案不得出现持仓数量、
  金额、SGOV 余额**，自检逐字拦（去掉跌幅／日期后文案里不许再有任何数字）。
- 坑：恰好 20%／30% 要触发，比较带 1e-9 容差；改阈值要同步改自检。

### 补仓价位提醒（2026-12-06 加，同一脚本同一 workflow，每个交易日跑）

用户规则（2026-12-31 改）：比特币跌到约 $30,000 先查下跌原因，加密技术出事就不补；不是才卖 CSPX 补仓，比特币一边最多 30%、总数不超过一个。同日加**高位卖出**：约 $150,000（IBIT 收盘 ≥ `sell_ibit_price` 85.35）提醒卖回 25%、剩下的换非美国比特币产品，`evaluate_sell()`，workflow 输出 `sell`，缺行情共用补仓那张 issue。用 **IBIT 收盘价近似**：
`trading/history/IBIT.json` 最新收盘 ≤ `allocation-policy.json` 的 `btc_accumulation.topup_ibit_price`（17.08，
= 30000 × 每股比例 0.000569；每年因 0.25% 管理费每股比特币约少 0.25%，价位不自动随年费调整，要调就改政策）。
- `check-drawdown.py` 的 `evaluate_topup()`＋`topup_states()`；workflow 输出 `topup`（bad/ok/skip）与 `topupmissing`。
  跌到价位开 issue（标题「比特币跌到预设的补仓价位…」）＋ Telegram，回到价位以上自动关（无滞后区间）；
  IBIT 行情缺失/过期（>10 天）开独立「补仓价位检查缺行情」issue，**不动**已开的补仓 issue。
- 不读持仓，**不判有没有满一个比特币**（满了之后补仓提醒仍会响，要不要照做看政策书）；文案与日志不含任何数字，自检逐字拦。
- 自检在 `check-drawdown.py --selftest`：收盘 17.09 不提醒、17.08 提醒、回到价位以上解除、行情缺失/过期判缺数据、文案无数字。
