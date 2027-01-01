# boss/ 老板专用 App 结构笔记（给 AI 改页面用）

读者：要修改这个只读 App 的模型。行号会漂移，**以函数名/id 锚点为准**。
背景规则：`skills/pwa-pages.md`（PWA 三件套 + SW 版本号）、`skills/bilingual-pages.md`、
CLAUDE.md 的双语与地图链接规则。

一句话：给老板看的只读 PWA——当日行程、未来行程（跳转本仓库的旅游手册）、账单 PDF、
酒茶虫草库存。老板什么都不能改。
URL: https://jarixhew-bit.github.io/skills-github-pages/boss/
配套：`boss/install.html`（给老板的安装说明）、`boss/manifest.webmanifest`、`boss/boss-sw.js`

## 数据在哪（关键：不在本仓库）
本仓库是**公开**的，账单是敏感内容，所以一个字节的数据都不住这里。
全部走 butler-bot（私有仓库）的 `POST /boss`：
- `data/boss-app/trips.json`、`data/boss-app/bills.json`、`data/boss-app/bills/<id>.pdf`
- 后端实现：`src/handlers/boss.js`（`bossHandle`）、`src/index.js` 的 `handleBoss`
- 测试：`tests/boss-http.test.mjs`

## ⚠️ 动它之前必须知道的安全不变量
**老板只能看不能改**，这条由三层保证，改任何一层前先想清楚：
1. 老板的钥匙是独立的 `BOSS_VIEW_TOKEN`（不是复用 `APP_SHARED_TOKEN`），
   它在整个 butler 范围内只能 `feed`/`bill`。
2. 服务端两道闸：`handleBoss` 判身份，`bossHandle` 的 `WRITE_ACTIONS` 再判一次。
   第二道是刻意的冗余——路由改坏了也拦得住，**不要以「重复」为由删掉它**。
3. 前端 viewer 身份下写操作控件**压根不进 DOM**（不是 CSS 隐藏）。
自检 `tools/check-boss.mjs` 守第 3 条（每周固定行程那几颗在 `check-boss-2` 场景四十五f），**并带 admin 对照组**——只断言「viewer 下为 0」
的话，整个管理功能坏掉也会显示通过。改自检时别把对照组删了。

## 结构地图（boss/index.html）
- 闸门（首次输入访问码）：`gateSubmit()` —— 调 `bossCall('feed')` 验证，
  **验证通过才 `saveToken`**，错的钥匙不许落地
- 接口封装：`bossCall(action, args)`
- 角色：`role = feed.role === 'admin' ? 'admin' : 'viewer'`（**服务端给的，不是前端算的**）
- 四个 tab 渲染：`renderToday()` / `renderTrips()` / `renderBills()` / `renderInventory()`
- 红点：`updateDots()` / `markSeen()` —— 比对 `feedData.updated.{trips,bills,inventory}`
  与 localStorage 的 seen 时间戳；进 tab 即清除；顺带 `navigator.setAppBadge?.()`
- 管理面板：`ensureAdminUI()` —— 只在 role==='admin' 时才 createElement 注入；
  静态 HTML 里 `#tab-admin` 永远是空容器
- 账单：`openBill()`（base64 → blob → iframe）、`openBillNewTab()`
  （**新分页按钮是必须的**：iOS Safari 的 iframe PDF 常只显示第一页）
- 离线：`init()` 先渲染 localStorage 缓存并 `markOffline(fetchedAt)`，联网成功再 `hideOffline()`


## 高频操作
1. **加行程**：admin 进 App 的管理面板，那里是**真表单**（行程/条目增删改、日期用
   日历选、手册下拉选、地点填名字自动生成地图链接）。相关函数：`renderAdmin()`、
   `adminTripsSectionHtml()`、`adminSaveTripsForm()`、`adminValidateTripsDraft()`。
   表单下面保留一个默认折叠的「高级：直接编辑 JSON」——一次填一整趟行程时，
   用户讲中文、AI 批量塞进去仍然更快，但那是**多一条路，不是唯一的路**
   （2026-08-27 用户明确反对「每次要回对话找 AI 填」，别再把 JSON 当主入口）。
   也可以直接改 butler 的 `data/boss-app/trips.json`。
2. **Trip 字段**：`{id, title:{zh,en}, start, end, location:{zh,en}, guideUrl, items:[
   {date, time, title:{zh,en}, note:{zh,en}, mapUrl}]}`。`guideUrl` 指向本仓库现有手册。
   按 CLAUDE.md 规则，行程条目**提到地点就要带 `mapUrl`**。
3. **Bill 字段**：`{id, title:{zh,en}, kind:"month"|"trip", period, tripId, filename,
   size, uploadedAt, readAt}`。**上传上限 20MB**（2026-08-30 从 8MB 提上来）。
   这个数字写在**三处**，改一处就要改三处：butler `MAX_BILL_MB`（正本）、
   `expense-tracker.html` 的 `BOSS_BILL_MAX_MB`、`boss/index.html` 的同名常量。
   为什么是 20 不是更大：一次上传路上同一串 base64 同时存在好几份（请求体原文、
   解析出来的对象、再发给 GitHub 的那份），Worker 只有 128MB 内存，20MB ≈ 80MB 峰值。
   还要往上加**先跑 butler 的 workflow「Boss App 账单上限体检」**（真传真读真删），
   拿结果说话，别只改数字。
4. **开通/收回老板权限**：只动 butler-bot 的 GitHub Secret `BOSS_VIEW_TOKEN`，
   再跑一次 `deploy.yml`。删掉 Secret 再跑 = 立刻收回。**不要在代码里做权限开关。**


## 各功能现在怎么运作（2026-12-13 从按日期的记录改写；原文与回退验证细节在 `.claude/notes/archive/boss-app-history.md`）

通用规矩（每个功能都适用，别破）：老板那边**不多开任何写入接口**，新数据只靠 feed 的副作用或 admin 动作（`ADMIN_ACTIONS`，老板钥匙打过来 403）；
admin 专属控件先判 `role`，viewer 下**不进 DOM**；每条新断言都配「老板那边没有」与「YANG 那边照旧能用」两组对照组，少了对照组改坏也会全绿；
「存」和「拉最新」分两段 try，确认消息在 `refreshFeed()` 重建 `#tab-admin` **之后**再写一次；新卡片用自己的类名，不借别的卡的类（自检靠类名数卡）。

### 航班实时状态框
`itemRowHtml()` 航班条目在 `flightInfoHtml()` 后多一个 `flightLiveBoxHtml(it)`（`.flive[data-flight][data-date]`），页尾 `FLIGHT-LIVE` 段直接打
butler `GET /flight-status`（不用钥匙），行程重画时 MutationObserver 用手上的状态补填。只读、两种身份都显示。这段 JS 跟新加坡／雅加达／首尔手册
**一字不差（四处）**。新框有实时数据时 CSS `:has()` 收起 feed `flight.live` 的旧胶囊，没数据时旧胶囊照常。自检 `tools/check-flight-live.mjs`。

### 跟记账 App 的连接
账单 PDF 由 `expense-tracker.html` 的 `buildStatementPDF()` 生成，上传口在那里：「📤 发给老板」`sendStatementToBoss()` POST `billUpload`
（用 `expenseTracker_companyToken`），同时送 `summary`（金额）。设置页「🧳 行程管理」链到 `boss/?admin=1`。
**不点就不发**（`check-expense-company.mjs` 守）；**同事版不给这两个入口**（同事钥匙打 `/boss` 被 403）；改完记账 App 必须重跑
`build-staff-page.py`，否则 `check-generated` 红。

### 账单：金额、已读、新账单卡、提醒
- 每行印「花了多少 · 几笔」＋账户名（`billAmountHtml()`／`billSubHtml()`，数据是 `bills.json` 的 `summary`，butler `cleanBillSummary()` 洗）。
  **币别必须跟金额一起**；**不给合计**（2026-09-05 用户拍板：不同账户、不同币别加起来是错的）；没有 summary 的老账单**什么都不印**，绝不退成 0.00；0 是合法金额。
- 「老板看了没」：后端 `doBill()` 读出 PDF 时往那条记录写 `readAt`——只记 viewer、只记第一次、不动 `updatedAt`、整段包 try。管理页每份显示「老板已看／还没看」。
- 新账单卡：`unreadBills()`（没 readAt 的，最多 3 份）→ `newBillsCardHtml()` 放「今天」最上面（`#new-bills-card`），一点就 `openBill()`；
  有它时空态的 `latestBillCardHtml()`（`.tbill-*` 类）不重复。admin 打开不算老板看过。
- 今天没安排时补一条最近的账单（`latestBillCardHtml()`），一点直接开 PDF；今天有安排或没账单时不出现。
- butler `src/cron/bill_nudge.js`：每天金边 10:00，没看过的账单满 3 天提醒 YANG 一次，之后每 3 天一次。
- 上传上限 20MB，写在三处（见上面「高频操作」第 3 条）。

### 交接：一条带码的链接
发给老板的是 `boss/#k=<访问码>`（可加 `&t=bills` 等指定落地分页，只认 today/trips/bills/inventory/restaurants，`t=admin` 进不去）。
`readCodeFromHash()`：**验证通过才落地**、进去后 `history.replaceState` 抹掉网址里的码、链接里的码优先于已存的。管理页「发给老板的链接」四颗复制
（整条消息／账单来了／只链接／只访问码）（「账单来了」那句文案 2027-01-01 用户定：月份＋链接＋花费结余，**不写访问码那行**；butler `buildBossMessage()` 是同一句，要改两边一起改），并写明「不装到主屏就收不到通知」。没装到主屏是正常状态，**只陈述、不报红**（场景二十五别再要求 `.err`）。
iPhone 加主屏：`homeScreenCarriesCode()` 只对老板的码＋iPhone/iPad＋还在浏览器里，网址栏留 `#k=码`、manifest 换成带码的 blob；**管理员的码绝不进网址**。
真机是否带上码要 iPhone 实测才算数。`install.html` 保留。

### 「老板到底装上了没有」与通知
- 管理页「📱 老板那边」三种状态：没打开过／打开了但在浏览器里／已装到主屏。数据是老板拉 feed 时服务端写 `seen.json`（`recordSeen()`，前端带
  `standalone: isStandalonePwa()`）；只记 viewer、节流 6 小时但 standalone 一变立刻记、「没来过」是 `null` 不是 `false`。
- 老板的通知入口有两个，**都要留**：顶部横幅 `pushBar`（按 × 永久消失）＋「今天」最底下常驻一行 `viewerPushFooterHtml()`（只给老板）。只留一个的话按过 × 就再也开不了通知。
- 管理页三颗按钮：开启／关闭（本机订阅）、试一下本机通知（会不会显示）、「发一条到老板手机」（`adminTestRemotePush()`，打 `pushTest`，列出每台设备的
  HTTP 状态码，只回 endpoint 主机名：apple.com＝iPhone、googleapis.com＝安卓）。
- 推送实现在 butler `src/push.js`（VAPID＋aes128gcm）。安卓已验，**iPhone 从没真机验过**。

### 今天谁请假
「今天」行程下 `leaveTodayCardHtml()`：今天谁没来＋接下来 14 天谁要请假（`feed.leaveToday`／`leaveUpcoming`），两段都空就整段不出现。
同事在同事版「🏖 请假」自己登记；司机等由 YANG 在记账 App「员工 → 请假登记」代录（名字自由文本，代录框只在 `scope==='owner'` 时进 DOM）。
后端 butler `src/handlers/staff_leave.js`＋`data/staff-leave.json`，挂 `/company-expense`（`leaveList/leaveAdd/leaveDelete`），**person 由钥匙决定**。
弹窗 `#modal-leave` 放在 `<!-- PDF REPORT (hidden) -->` 之后（那段生成同事版时会被切掉）。排版用自己的 `.leave-row/.leave-name/.leave-meta`，
自检在 360px 量真实宽度。

### 牙医
**不做自动就诊记录**（排了不等于去了）。老板端 `dentalCardHtml()`：`nextVisit` 已过就当「还没约」。YANG 端预约日过后问「那次去了吗？」
（`dentalDonePromptHtml()`／`adminDentalDone()`），预约还没到时**不许问**。牙医卡底部 `dentalWaBtnHtml()` 一键 WhatsApp 约诊（号码 `dental.bookWa`
由管理页 `#admin-dental-wa` 填，8~15 位数字，空＝让他自己挑联系人）。`dentalSave` 是整份覆写，`adminSaveDental()` 必须带上 bookWa。

### 一键分享去 WhatsApp（只给 YANG）
`shareDayBtnHtml()` 在今天／明天标题栏与行程页每一天；餐厅单店与整区 `shareRestaurant()`／`shareRestRegion()`。全部走 `canShare()`（admin 才有，
2026-09-03 用户：「老板不必有分享」）；**地图链接老板端照样要有**。弹窗是可改的 `#share-text`，**送出的是文本框当下内容**；纯文字、网址原样写进文字
（不写成「🗺 地图」）；航班判定共用 `flightTimeParts()`；语言用 `pick()`/`pickObj()` 不用 `bl()`；`wa.me/?text=` 不带号码。

### 收藏餐厅
底部第 5 个分页，直接端 butler `data/restaurants.json`（`feed.restaurants`，经 `restaurantsForBoss()`，正本在 `src/handlers/restaurant.js`，**不许在
boss.js 另写一份**）。备注里的长网址摘成 `mapUrl`；读挂给空数组；红点只看老板看得到的记录。老板端没有任何写入控件。管理页 `#admin-rest-section`
只做加和删（`matchKey` 同名同地区算同一家，跟 Telegram 同一条查重）。

### 备忘／提醒
跟 Telegram 提醒共用 `data/reminders.json`，可选字段 `audience`（默认 `me`）与 `notify:{telegram,me,boss}`（默认只推 Telegram）。
**默认值不许改成老板可见**；`memoCardHtml()` 前端再筛一次是刻意的冗余。没填时间＝纯备忘，cron 跳过。`memoSave/memoDelete/memoDone` 全在 `ADMIN_ACTIONS`。
推送分边靠 `s.who` 对比导出常量 `BOSS_REPORTER`（`pushToOwnerDevices()`／`pushToBossDevices()`），不比名字。卡片用 `.memo-card`。
每月重复 `advanceMonth()`（butler `src/cron/reminders.js`）保留「几号」，靠 `anchorDay` 记住原日子（1/31 → 2/28 → 3/31）。现有一条每月 1 号的 `billmonthly` 提醒 YANG 发账单。自动发账单（2027-01-01，见 expense-tracker.md 末节）开着时它不响，关掉自动恢复。

### 写行程
- 管理页真表单（见「高频操作」第 1 条）。**名称与日期可不填**：`autoTripFill()` 保存前从条目补起讫日与名称（`autoTripTitle()`），一个日期都没有才拦。
- 「用讲的」：管理页最上面输入框，`adminSayParse()` → 服务端 `itineraryParse`／`parseItineraryText()`。**AI 只拆他写的话，不补没写的**（「早上」不变 08:00），
  `cleanItineraryItem()` 再洗；航班号交 `adminFlightLookup` 查真接口；**只填进表单，不落盘**；地点用 `sayPlaceToMapUrl()`。正展开那一趟有日期范围、
  这段话的日期全在外面就另开一趟。
- 「从手册导入」：纯函数 `parseGuideHtml(html, url)`＋`adminImportGuide()`（同源 fetch）。`.day[data-date]` 的 `.tl .ev`／`.stop` → 条目，`.bpass` → 航班（含乘客座位）；
  **不编钟点**；只填进表单不落盘；同一个 guideUrl 已有的那一趟给「合并／覆盖／取消」三颗按钮。`adminFlightLookup` 成功失败都**保留 pax**。
  `GUIDE_OPTIONS` 含 `sg-jkt-trip/singapore.html`、`sg-jkt-trip/jakarta.html`、`seoul-trip/`。
- 选填字段：`item.period`（morning/afternoon/evening）、`item.flight.pax:[{name,seat}]`（订位代号与票号不放）、`item.kind="hotel"`＋`item.hotel`
  （`adminHotelSync()` 自动生成标题与地图）。butler `cleanTripItem()` 在 `tripsSave` 落盘前洗；`flight.live` 不许存回去。
- 排序 `itemSortMinutes()`／`sortItemsByTime()`（四处共用）：有钟点照钟点；只有时段的排**时段末尾**（别改成开头）；都没有的排当天最前。
- 「今晚住」`hotelsTonight(date)`＝入住日 ≤ 今天 < 退房日，卡片 `.tonight-hotel`。两趟日期重叠时 `activeTripsForDate()` 各出一张横幅，分享标题用「＋」串起来。

### 每周固定行程
`trips.json` 顶层 `recurring:[{id, weekday, time, period?, title, note, mapUrl, skipDates, startDate, endDate?}]`，写入走单独的 admin 动作 `recurringSave`；
`tripsSave` 与 `trips_cleanup.js` **必须原样带过 recurring**。后端 `cleanRecurring()` 洗。前端 `recurringOccurrences()` 展开 56 天（`RECUR_WINDOW_DAYS`），
条目印「🔁 每周」。**出远门判定** `awayTripOn()`／`isAwayTrip()`：那天落在某一趟里、且那趟地点有填又不含「金边／Phnom Penh」——**建外地行程一定要填地点**。
**只改这一次的时间**（2026-12-27，用户：「今天去庙改一点，重复的行程要能改时间」）：规则多一个 `timeOverrides:{"YYYY-MM-DD":"HH:MM"}`，
`recurTimeOn(rule,date)` 取实际钟点（`recurringItem`／`recurringDupOf` 都用它），每周原时间不动；admin 才有「🕐 改这次时间」（`recurTimeBtnHtml`，今天页条目＋管理页每一排，
原地展开时间选择＋保存＋「恢复原时间」，`adminRecurTimeOpen/Apply`），走 `recurringSave`；✏️ 改整条规则时 `timeOverrides` 要原样带过。
**butler 端 `cleanRecurringRule` 不认识的字段会被洗掉，所以后端必须先部署**（`src/handlers/boss.js`＋早报用的 `src/boss_schedule.js`）。自检 `check-boss-2` 场景四十五g。
防重复 `recurringDupOf()`：同一天同钟点、地图或中文标题相同才算重复。「这次取消」只 admin 有（`recurSkipBtnHtml()`）。现有规则 `rec-shifu`（周日 14:00 见师父）。
未做：butler Telegram 早报还不读 recurring。

### 手册 → 老板 App 自动同步（手册是正本）
`tools/sync-boss-trip.mjs` 用 playwright 开 `boss/index.html` 调同一个 `parseGuideHtml()`，跟 `trips.json` 里 `guideSync:true` 且还没走完的那几趟比对，`--write` 才改；
手册来的条目带 `fromGuide:true`（下次同步会被覆盖，要长期保留的改动请改手册，或在管理页新加不带标记的条目），手动条目与航班 `trackId` 保留。
**安全阀**：解析出的条目少于原来一半或航班全没了 → 不写、退出码 2。自动跑在 butler-bot `.github/workflows/boss-guide-sync.yml`（金边 08:41／20:41），
直接写 trips.json 不经 `tripsSave`（不发推送、红点照亮），形状要能原样通过 `cleanTripItem`。首尔这趟四段航班已追踪；`pickFlightForDate` 按出发当地日期挑航班。

### 库存
字段来自 butler `inventoryHandle({action:"list"})` 的 `normalizeItem`：`{id,name,count,unit,location,note,added_at,image}`，`image` 选填外链，加载失败 `onerror` 拿掉。
库存服务挂时 feed 仍回 200、`inventory:null`，其余照常（别改成白屏）。

### 自检与杂项
- `tools/check-boss.mjs`（前半）＋`tools/check-boss-2.mjs`（后半）共用 `tools/lib/boss-check-kit.mjs`，拆的是场景不是断言，**两边合计不能变少**；
  接线三处：`tools/check-all.py`、`tools/ci-decide.py`（"boss" glob 含 `check-boss-2.mjs` 与 `tools/lib/**`）、`.github/workflows/checks.yml` 的 `boss` job。
  `until` 超时记一条红继续跑，不 throw。butler 那边各功能有对应 `tests/*.test.mjs`。
- 管理页 `#adminVer` 文字必须 === `boss-sw.js` 的 `CACHE`（`check-boss-sw.mjs`【10】），升版两处一起改。
- **属性值里绝不能塞 `bl()`**（它回的是 HTML）：属性要双语一律 `escapeHtml(pick(zh, en))`。「控件在不在」验不出「它长什么样」，自检要看可见文本里有没有 HTML 痕迹。

## 版式 A 做完又退回（2026-11-11）——要再套用时看这里
- 用户看样张选了「秘书日程单」版式（纸底、宋体、细线、无表情符号），连同「下一件事置顶」「库存不足提醒」
  「打开手册通栏细框」上线了几个小时（PR #781、#782），随后用户：「先退回旧版设计，要套用时我再跟你说，
  那个账单新功能保留」。所以现在线上是**旧版设计＋账单结余**。
- **要再套用**：整套成品在 main 的提交 `b3aa795`（#782 合并后的状态）。取回办法：
  `git checkout b3aa795 -- boss tools/check-boss.mjs tools/check-boss-2.mjs tools/lib/boss-check-kit.mjs`，
  再把那之后旧版上新加的东西（至少是下面的账单结余自检「场景四十六」——版式 A 那份里叫「四十七」，
  内容等价，别重复加）对一遍，SW 版本号升到比线上大。那份的笔记在 `b3aa795:.claude/notes/boss-app.md` 末尾一节。
- **留下来的账单结余**：`billAmountHtml()` 在「花费」那行下面多印一行「结余」（`summary.closing`，
  记账本发账单时带的**截止日结余，不是实时余额**）。没有 closing 整行不印、绝不退成 0.00；真是 0 印 0.00；
  负数带负号并标 `.bill-bal-neg`。今日页的新账单卡与账单分页共用这个函数。自检：`check-boss-2.mjs` 场景四十六。
- 没跟着留下的（都随版式一起退回了）：下一件事置顶、库存不足提醒、通知条挪到底部、入住当天酒店信息去重、
  酒照片放大、打开手册通栏。用户没说要，别自己加回去。


## 原始按日期记录（历史档）

本档 2026-12-13 前的完整原文（每次加功能的起因、回退验证、测试项数）原样在 `.claude/notes/archive/boss-app-history.md`。不必先读；要查某功能当初为什么这样做，`grep -n` 函数名或标题。
