# 旅游类页面结构笔记（给 AI 改页面用，不给游客看）

读者：要修改这六个页面的模型。行号会漂移，**以 id/class 锚点为准**。
改完必跑 `python3 tools/check-html.py 文件名.html`（标签平衡 + siteLangUser key 检查）。
背景规则：`skills/bilingual-pages.md`、`skills/media-files.md`、CLAUDE.md 双语/媒体规则。

## 通用坑（改任何一本手册都适用，2026-09-19 新加坡那轮踩出来的）

1. **挪动行程里的地点之前，先把那天其余站点在地图上的方向过一遍。**
   只判断「这一站塞得进那天吗」会造出折返路线：把新加坡观音庙（市区）挪进 D4，
   而那天前后都在义顺（北边），实际跑法变成「北 → 市区 → 回北」，白跑约 40 公里。
   是用户问「你这样排下去那个路线呢？」才发现的，不是自己查出来的。
   判别法：读每张卡自己写的地址与车程数字，别凭印象；同向的串成一条线，别来回穿城。
   路程最短≠最顺：用户要的是「不要来回跑」（2026-11-04 新加坡 D3）。最短排法若要东→西→东
   折返，宁可多几百米选单向走到底再回城；跟用户报路线时别说「最顺／最短」，除非真的把各种顺序都算过。
2. **跨天的说明要在两天各写一遍。** 「D2 这站来不及可以改到 D4」只写在 D2 卡上，
   当天翻到 D4 的人看不到。原处写进那张卡的 `.desc`，另一天在 `.wxbox` 之后、第一张
   `.stop` 之前补一个 `.note amber`，两边都要有。
3. **顶部 `.daystrip` 的 chip 顺序必须跟区块在页面上的先后一致。** `navSetup()` 判断
   「现在停在哪一段」是 `targets.forEach(t => { if (t.offsetTop <= pos) current = t; })`，
   取的是**链接数组里最后一个**已经滚过的区块——所以 chip 排错位的那一个永远轮不到高亮。
   新加坡手册的「🍷 备用」chip 本来排在 D1 前面，可它指的 `#boss` 区块在全页最后，
   结果滑到最底下亮的是 D5，那颗 chip 从上线起就没亮过（2026-09-21 用户问
   「你一直都没发现那个备用按钮放在错的地方吗」才发现）。加 chip 时对着区块顺序排一遍。
4. **要退回前几版就整档还原，别手工逐句改回去。** 做法：先
   `git log --oneline <基准commit>..HEAD -- <手册路径>` 确认这中间没有别的改动碰过这个文件，
   再 `git checkout <基准commit> -- <手册路径>`，最后 `git diff <基准commit> -- <手册路径>`
   确认输出为空。手工回退必留孤儿句子——改一个地点动到的远不止那张卡，还有天名（`.dn`/`.dt`）、
   那几天的雨天/烟霾备案、以及别的卡片里对这站的交叉引用（「离观音庙车程 3 分钟」这类）。

## japan-trip-2026.html（1190 行）
主行程手册，9天8夜大阪/京都/东京，双语（全站参考实现）。
URL: .../japan-trip-2026.html
结构：topbar(:268) → `nav#daystrip`(:275-289) → cover(:292) → `#flights`(:315)
→ `#hotels`(:417) → `#itinerary`(:469) → `.day#day01`~`#day09`(:472/498/580/618/
712/745/775/864/941，各含`.dh`日头/`.db`内容/`.dayfoot`雨天备案) → `#weather`(:974)
→ `#checklist`(:998) → `<script>`(:1046起)。
高频操作：
1. 加/替换景点卡片，类名 `.stop`（例 :479）：`.pin`(must★/side○/dine🍽)+`<h4>`
   （cn/en+可选`.star`）+`.gal`（Google Places 图片）+`.desc`(cn/en)+`.chips`
   （hours/verify/ok/book）+`.btn-map`。
2. 加/删一整天：除 `.day` 块本身，必须同步 daystrip 对应 `<a data-date
   href="#dayXX">`(:278-286)，并检查 topbar「9天8夜」(:269)与封面总天数文案。
牵一发：`applyLang/toggleLang/initLang`(:1048-1069)控全站cn/en；`markToday()`
(:1072起)靠`.day[data-date]`与`daystrip a[data-date]`日期字符串一致；`navSetup()`
(:1094起)靠daystrip href与section/day id一致；lightbox(约:1159)靠`.gal>img`结构。
双语：siteLangUser，旧key`handbookV2LangUser`仅读取兜底(:1061)。PWA：不适用。
已知坑：单行图片链接最长699字符；不跑check-html.py易漏闭合标签（曾真实翻车，
见dispatch.md教训2026-07-11）。
内容决定：D04备选=Cup Noodles池田+GIGO道顿堀，**用户2026-07-20确认有意为之**，
不要再把Nintendo Museum卡片/刷票清单项加回来（c158fec的commit信息写反了，勿信）。

## usj-disney-restaurants.html（823 行）
USJ/迪士尼后餐厅指南（大阪+东京各10家），双语，卡片支持按区域筛选。
URL: .../usj-disney-restaurants.html
结构：topbar(:164) → `nav#scstrip`(:174-177，"10 SPOTS"计数) → cover(:180)
→ `#osaka`(:199，`.sec-meta`计数:201 + `.areas`筛选按钮:202-208) → 10张`.card`
(:210起) → `#tokyo`(:457同构) → `<script>`（applyLang:733/toggleLang:738/
initLang:743-752/区域筛选:781-794/lightbox:797-820）。
高频操作：
1. 加/替换餐厅卡片`.card`（例:210）：`.ch`(`.num`①②③手打+区域名+`.bdg`徽章)
   +`.gal`+`.gal-hint`+`.cb`(`<h3>`+`.cuisine`+`.desc`+`.hours`+`.note`+`.links`)。
2. **必须手动同步 4 处计数**（无JS自动生成）：区块内①②③编号顺延、`.card`与
   `.area-chip`的`data-area`字符串须精确相等(筛选逻辑:791用===比对)、
   `.area-chip`内`<span class="n">`计数、`.sec-meta`「N家」(:201)、`#scstrip`
   「N SPOTS」(:175/176)、封面dates文案「大阪N家·东京N家—共M家」(:185)。
   新区域要新增`.area-chip`按钮。
双语：siteLangUser，旧key`restoV2LangUser`兜底(:746)。PWA：不适用。
已知坑：单行最长704字符；①②③手打非JS生成；本页计数同步点最多，最易漏改。

## restaurant-guide.html（673 行，旧页面，仅保网址不主动维护）
东京/大阪/京都35家餐厅指南，**仅中文单语**，中英文名写同一字符串（`&nbsp;`
分隔），非cn/en切换机制。
URL: .../restaurant-guide.html
结构：hero总数统计(:81"35")+**炸鸡餐厅编号交叉引用**(:86) → `.container`(:91)
→ 3个`.city-section`：东京(:94,"16家餐厅"在:97)、大阪(:353,"15家"在:356)、
京都(:597,"4家"在:600)，各含多个`.rest-card`。
高频操作：
1. 加/替换餐厅卡片（例:101-115）：`.rest-card`(`.rest-photo`)→`.rest-body`
   →`.rest-header`(`.rest-num-name`内`.rest-num`①②③手打+`.rest-name`)+
   `.rest-badges`→`.rest-desc`→`.rest-footer`(`.rest-hours`+`.rest-link`+
   可选`.theme-note`)→`.menu-links`。
2. **本页风险最高的坑**——加/删/挪卡片必须同步：a)城市内①②③顺延（每城市
   独立从①开始，见:104/:363/:607）；b)`.city-count`「N家餐厅」；c)hero
   `.stat-num`总数「35」(:81)；d)hero炸鸡编号交叉引用文字(:86，如「东京②④
   ⑬⑭⑮⑯·大阪⑧⑨⑭⑮·京都①②」)——按位置引用编号，编号顺延后**不会报错，
   只会静默失真**，改动前必须手动核对每个数字对应的卡片是否真含炸鸡。
双语：无，`<html lang="zh">`。PWA：不适用。
已知坑：单卡片常压缩成个位数行、单行最长359字符，嵌套span多，手改易漏闭合，
务必跑check-html.py。

## boss-dinner.html（599 行）
老板晚餐候选（大阪14家+东京13家），双语，按场地分组，无编号系统。
URL: .../boss-dinner.html
结构：topbar(:84) → `.page-h1`(:89) → `.page-sub`总数「大阪14家·东京13家」(:90)
→ `.sec-head`(:92) → 6个`h3.city-h`分组（各带`.note.amber`）：Conrad酒店内(:99)、
大阪外出(:120)、大阪中餐(:291)、东京·四季大手町(:323)、东京酒店内(:325)、
东京周边(:372)，各组下接
`.stop`卡片 → lightbox(:529) → `<script>`(lightbox:537/applyLang:579/
toggleLang:583/initLang:588-594)。
高频操作：
1. 加/替换餐厅`.stop`（例:105-118）：结构同japan-trip-2026的`.stop`（`<h4>`
   cn/en+`.star`+`.gal`+`.desc`+`.chips`+`.btn-map`），**无`.pin`图标列**。
   挂在正确的`city-h`分组之后。
2. 加/删后检查`.page-sub`「N家·M家」(:90)是否要更新。**无编号系统**，不存在
   restaurant-guide.html那种交叉引用坑，风险较低。
牵一发：applyLang/toggleLang/initLang与lightbox都是本页**独立复制的一份**，
不引用其他文件，改语言/相册逻辑要单独改这份。
双语：siteLangUser，无需旧key兜底(:590)，说明是key统一后新建的页面。
PWA：不适用。
已知坑：单行最长704字符；五页中改动风险相对最低。

## singapore-trip/index.html（约 1060 行）
新加坡手册，2026-09-23~27 五天四夜，7 人团（老板 Tan Chin Hooi 一行），双语。
URL: .../singapore-trip/ （旧的 8/1–5 那版行程已被这份覆盖，网址沿用不换）
结构：topbar → `nav`（含 `#flights` FLT）→ `#flights`(01) → 酒店区块（MBS 三房 +
分房名单 + MBS 贵宾接送 + 全程包车，都是 `.note green`）→ 特别节目 → `#itinerary`
`.day#day01`~`#day05`（`data-date="2026-09-23"`…）→ 午餐候选 → 老板晚餐备选(05)。
高频操作：
1. 每天卡片开头必须有 `.wxbox`（`.wx[data-wx="YYYY-MM-DD"]` + `.rainplan` cn/en
   **＋ `.hazeplan` cn/en**），**加一天就要配一组**，否则 `tools/check-weather.mjs` 会红。
   烟霾备案（`.hazeplan`）跟雨天备案不同：它**预设 hidden**，里面分两层——
   `.hazenow`（JS 填的实时读数）与 `.hazeact`（写死的当天替代方案）。
   只有「今天」那张卡（`.day.today`）在抓到 PSI 之后才露出来：≤100 只报数字说照常、
   替代方案仍收着；>100 才标红并摊开 `.hazeact`；抓不到数字时也摊开备用。
   这是 2026-09-19 用户两次要求的结果——先问「像雨天一样每天都有吗」，
   再要求「别写死的，只在当天抓完数据写上当天的空气质量」。改这段必跑
   `node tools/check-weather.mjs`（四个情境：非行程日／中等／不健康／API 挂掉）。
2. **画廊图一律带 `loading="lazy" decoding="async"`**（封面 `img.bg` 除外，它在第一屏）。
   2026-09-23 出发当天补的：原本 166 张图一打开就全部下载（实测 159 个请求），
   在新加坡用漫游流量很吃数据；加上后首屏只剩约 40 个。`.gal img` 有 `aspect-ratio`
   先占好位置，所以延后加载不会让「跳到今天」落点跑掉。**新增卡片的图照这个写。**
3. D1/D2–D4 用 `.stop` 卡；**D5 用时间线** `.tl > .ev`（`.ev.hot` 强调、`.ev.fin` 收尾），
   跟 japan-trip 同一套 CSS。
4. 餐厅卡分两种：正文里的是**午餐**候选；05 区块是**老板晚餐备选**（用户 2026-08-19
   明确：措辞不要用「请」）。
牵一发：天气条是前端现抓 open-meteo，改动它必跑 `node tools/check-weather.mjs`
（先起 `python3 -m http.server 8899`）；`jumpToToday()` 靠 `.day.today`。
内容决定（勿擅自回退）：
- Albert Centre 已删（周四休，用户 2026-08-19 说「吃不了就别放」）。
- 机场贵宾服务是樟宜 **JetQuay CIP**（服务名 Quayside Arrival/Departure）。
  旧的独立贵宾楼 60 Airport Boulevard **2025 年已拆**，现为 T2 内临时贵宾室、走
  T2 VIP Drive 下客，2027 年才有新楼——**别把旧地址写回去**。JetQuay 官方要求
  起飞前 120 分钟到。**2026-09-21 用户改口：回程那天贵宾车 10:00 出发**（此前
  2026-08-19 定的是 10:25，已作废）。故 D5 写成「10:00 出发、约 10:20 到、距起飞
  约 125 分钟，刚好达到 120 分钟，09:50 前集合完毕」——别再把「建议提早出发」写回去，
  现在时间本来就够。**退房维持 09:45**（我一度自作主张前移到 09:20 好留集合时间，
  用户 2026-09-21 说不用改、09:45 就好）。
  改这个时刻要**同时改三处**：酒店区块那条 `.note green`（中英各一）、D5 时间线的
  `.ev.hot`（`.t` 时刻＋中英说明里的到达时刻/分钟数/集合时间）；退房那格不要跟着动。
  以上查证于 2026-08-19，来源全被沙盒挡、只有搜索摘要，页面上已标「以 MBS 礼宾
  确认为准」；日后若拿到官网原文或 MBS 回覆，以那个为准。

## sg-jkt-trip/singapore.html（约 1300 行；2026-10-30 建，同日按用户要求大改）
11 月新加坡手册，2026-11-11（三）～11-14（六）三晚四天，Tan Chin Hooi／Yap Lian Khoon／Hew Chern Yang 3 位成年人（**封面一律写全名**，2026-11-01 用户要求，不再写 Nak／Yang／Jacky），**没有小孩**，双语。
URL: .../sg-jkt-trip/singapore.html。`sg-jkt-trip/index.html` 原是四套航班方案比较页，2026-10-31 航班订好后用户说「他们选了就不需要存在了」，改成跳转页（跳到 singapore.html，保住已发出去的 /sg-jkt-trip/ 网址），勿再恢复方案内容；
本页**不再链回** `./index.html`（2026-10-31 航班已订）。已登记 `tools/lib/trips.py`（行程最后一天 2026-11-14）。
**离线（2026-11-04 加）**：两本页尾 `<script>` 最后一段 `offlineReady()` 注册 `sg-jkt-trip/sw.js`（scope 只到本文件夹、没有 manifest）。页面网络优先（6 秒没回应才用缓存），第一次打开就预缓存两本＋背景预抓两本的 Google 照片；天气／PSI 接口不缓存。**改了 singapore.html／jakarta.html／index.html 要把 `sw.js` 的 `VERSION` 加一**（`check-sw-version.py` 会拦）；自检 `tools/check-trip-offline.mjs`。
**航班实时状态（2026-11-05 加）**：每张 `.bpass` 在 `.route` 与 `.perf` 之间有 `<div class="flive" data-flight="SQ958" data-date="2026-11-14" hidden>`（航班号与出发日只写在这两个 data 属性里），页尾 `FLIGHT-LIVE BEGIN～END` 那段 JS 去 butler-bot `/flight-status` 抓来填；原本的「追踪 SQxxx」FlightAware 按钮已全部拿掉（用户 2026-11-05 拍板）。这段 JS 与 `boss/index.html`、`seoul-trip/index.html` 共四处一字不差，改一处四处一起改；自检 `tools/check-flight-live.mjs`。加新航班卡照抄那一行 `.flive` 即可。
**版面（2026-11-01 改版，两本共用，用户拍板「F 礼宾风＋E 站点时间轴」）**：
- CSS 整套换掉（JS 只动两处，见下），字体是 Google Fonts 的 Cormorant Garamond（拉丁）＋Noto Serif SC（`<head>` 里一个 `<link>`）。颜色全走 `:root` 变量：
  `--navy`（吸顶栏／封面底）、`--gold`／`--gold2`（香槟金细线）、`--ivory`／`--paper`（底色）、`--ink`／`--ink2`／`--muted`／`--faint`／`--hair`、
  `--alert`（朱红 #a3271f，**只给「多雨／留意」警示用**，配方框小字标签 `.wx.wet::before`「多雨/WET」、`.psi.bad::before`「留意/ALERT」，不只靠颜色）。
- **每天的线路色** `--l1`～`--l4`，`#day01 { --line: var(--l1) }` 这样挂：新加坡 D1 地铁蓝 `#36689c`（滨海市区线，2026-11-01 用户要求换掉红色）、D2 绿 `#3f7d5c`、D3 紫 `#7a4f86`、D4 橙 `#b5793a`；
  **线路色禁用红色**，会跟警示朱红撞。雅加达 `--l1` 深蓝 `#3d5689`、`--l2` 橙 `#b8743a`、`--l3` 橄榄绿 `#5b7a4e`（Transjakarta 走廊色）。
- 雅加达主题：同一套 CSS 末尾再覆盖一段 `:root`（soga 深棕 `--navy:#3a2618`＋金 `--gold:#b8904f`）＋蜡染纹 `--kawung`（四瓣圆纹：封面上下纹带、区块标题下、页尾）与 `--parang`（斜纹：每天标题上沿、餐厅分组线）。
- 逐日：`.day .dh` 居中节目单式标题；`.day .db::before` 是竖线，`.wxbox`／`.stop`／`.tl .ev` 的 `::before` 是站点圆点（新加坡与雅加达都不用 `.pin.must`，`.tl .ev.hot` 双圈＋虚线＝在空中）。
  `.pin` 本身隐藏、内容清空，「可选」靠 `h4::before` 文字；**有路线编号的 pin（新加坡 D3 的 1／2）挂 `.num` 显示成「第 1 站／STOP 1」**，编号别删。**新加坡本页不再用 `.pin.must`（「必去」标签与实心圆点的 CSS 已删，2026-11-01）**。
- nav chip：`<span class="d">` 是区块名（中英）或 D1，`<span class="m">` 是罗马数字或「11 Nov」；当前位置是金色细下划线（`.active::after`）。
- **跳转一律「扣掉吸顶栏高度再 `scrollTo` 平滑滚动」**：nav chip（`navSetup`）、正文页内链接（`inPageLinks`，document 上委派 `a[href^="#"]`）、`jumpToToday`（**先等 `document.fonts.ready` 再滚**，否则字体替换重排会停在半路）。
  **不要加 `scroll-margin-top`／`scroll-padding`／`html{scroll-behavior}`**——预览阶段证实会打断平滑滚动、标题被吸顶栏挡住。
- **链接按钮（地图／官网／售票／航班追踪）**：标记固定为 `<div class="links"><a class="btn-map [web|tix]"><svg class="ico">…</svg><span class="lbl"><span class="cn">地图<span class="tag">MAP</span></span><span class="en">Google Maps</span></span></a> …</div>`，
  航班追踪是 `<a class="track">` 同一套；地图＝地标针图标、`web`＝地球、`tix`＝票券、track＝飞机（全是 inline SVG 细线描边，不用 emoji）。连着的按钮包在同一个 `.links`（grid，两颗并排各占一半、一颗整行）。
  样式是方角 1px 金框、高 46px、按下反底色（用户 2026-11-01 选的方案①）；**外观只写在 CSS 末尾「可点链接按钮」那一组**，以后要换成「下划线文字前加图标」或「卡片底部整条横栏」只改那段 CSS。
  `class="btn-map"` 这个名字别改：`refresh-photos.py`、`check-map-coords.py`、老板 App 的手册导入都靠它或靠 href 找地图链接。开头 `.tip` 那句说明（「带地标图标的『地图』按钮…」）要跟按钮长相一致。
- 全页不用 emoji 当图标（天气 JS 也拿掉了 `w.i` 图示）。
- **可点元素统一要有明显样式＋按下发亮**（2026-11-03 用户：老板那辈只看一条细下划线不会意识到能点）：CSS 末尾「可点元素：平时一眼看得出、按下发亮」一段，两本同一段、颜色走 `:root` 的 `--gold-rgb`／`--gold-ink`。文内链接＝`.wrap a:not([class])`（**不加 class**，新写的文内链接自动套用；所以文内链接千万别加 class）：金褐字＋淡金底色块＋2px 金下划线，`#锚点`／`*.html` 后面自动带 →、`http` 带 ↗、`tel:` 前面带电话线描图标；上下 padding 10px＋`z-index:1` 撑出约 34px 点击区，不改行距。按下发亮＝`:active`／`:focus-visible`／`[data-tapped]`（JS `tapGlow` 在 pointerdown 挂属性、放开后留 0.45 秒；**用属性不用 class**，挂 class 会让文内链接失去 `:not([class])` 样式），覆盖文内链接、`.btn-map`／`.track`、`.daystrip a`、`.gal img`、`.topbar .lang`／`.jump`、灯箱按钮。开头 `.tip` 有一句「金色带箭头的文字也可以点」，改样式要跟着对。

**CSS 与 JS 整套复制自 singapore-trip/index.html**（**2026-11-01 改版后 CSS 已整套换掉，见上；下面这句只说 JS 来源**）（`.day`／`.stop`／`.evt`／`.tl`／lightbox／天气条／PSI 条／
hazeplan／jumpToToday／initLang，key `siteLangUser`）；JS 只改了文案常数（「十一月常态 25–31°C，午后雷阵雨常见」，
逻辑一行没动），CSS 末尾多一条 `.note a, .desc a …` 让文内链接不显示默认蓝。
结构：topbar → nav（FLT／STAY／EVT／D1–D4／FOOD，**顺序与区块顺序一致**）→ cover → tip → `#flights`(01，三张 `.bpass`：去程 SQ153 KTI→SIN 09:35–12:50〔Tan Chin Hooi 商务／Hew Chern Yang 经济〕、
SQ133 PEN→SIN 12:00–13:35〔Yap Lian Khoon 商务〕；11/14 SQ958 SIN T2→CGK T3 12:30–13:20〔三人〕；下面 `.tbl` 行李额表＋随身小物一句) →
`#hotel`(02，`.hotel` 卡：MBS 11/11 入住 11/14 退房，分房带房型；接送 note 写两次接送：11/11 同车接机、11/14 10:00 送机，见下方「房型与接送」) →
`#events`(03，开头一句「供参考、去不去由你们、没排进行程」＋9 张 `.evt`＋圣诞灯饰提示，清单见下) → `#itinerary`(04，`.day#day01`~`#day04`，
`data-date="2026-11-11"`…) → `#food`(05「餐厅 / Restaurants」，22 张 `.evt`，四个 `.grp` 小标题：乌节路 10 → 滨海湾金沙 4 → 其他区域 6 → 东部友诺士一带 2（组标题里的家数是手写的，加卡要同步改），组内按菜系排；
每张卡 `.et` 开头有「📍区域 · 」标签，chips 写午市＋晚市)。**2026-10-30 用户要求「餐厅直接搞成列表，别分晚餐」**：
原 `#orchard`＋`#dinner` 两区块合并、D2 的两张午餐 `.stop` 也搬进来，**逐日行程不再放餐厅卡**，只用一句话＋`#food` 链接。
逐日（2026-10-31 改，见文末）：D1 `.tl` 航班时间轴→MBS 接机→入住→午餐与下午自由（一句链到 `#mall-shoppes`）→晚餐指 `#food` 的 MBS 组（PUTIEN／JUMBO Signatures），没有 `.dayfoot`；
D2 上午四马路观音庙（用户指定保留，不标「必去」）→午餐 `.note` 一句话链 `#food`（点名 Violet Oon／麦士威，卡在「其他区域」组）→
`.note`「下午：逛商场（任选）」→ **6 张商场 `.stop`（`id="mall-*"`，2026-10-31 用户：「丢去 D2 那边就好」「高岛屋也去 D2」）**：
Raffles City（市政区，离观音庙最近）→ Takashimaya（义安城）→ Paragon → ION → Mandarin Gallery（乌节路四家）→ The Shoppes at MBS；
每张写 📍区域、⭐评分（N 条）、地址、11/11–11/13 营业时间、主打什么、距离；楼里有 `#food` 餐厅的只写一句「见餐厅列表」，不另做卡。
**没有独立的「购物商场」区块、没有 nav chip**（用户先要过，随即改口放 D2）。D2 雨天／烟霾备案写明六家全室内。→ `.dayfoot` 链 `#food`；
D3「植物园 · 福康宁 · 牛车水」（2026-11-01 拿掉甘榜格南；2026-11-04 加福康宁）：路线 `.note`（开头一句「以下按顺路排列，挑想去的就好」）→ 绿色 `.note` 车程（酒店→植物园 Tyersall Gate 15–20 分）→
`.stop#d3-botanic`（第 1 站，国家胡姬园 4.8／2,012）→ 车程（10–15 分，目的地 Fort Canning Centre）→ `.stop#d3-fortcanning`（第 2 站，4.6／12,113，不写 Battlebox）→ 车程（约 10 分）→ `.stop#d3-temple`（第 3 站，佛牙寺 4.6／12,406，遮肩遮膝、门口可借披肩）→
午餐 `.note` 链 `#food-maxwell`／`#food-songfa` → `.note`「下午自由活动」（回酒店休息或就近逛街，牛车水回酒店 10–15 分）→ `.dayfoot` 晚餐链 `#food`。
雨天先去佛牙寺、植物园和福康宁可换 D2 商场；烟霾不去植物园和福康宁、午餐改松发、下午待室内。
D4 是 `.tl > .ev`（未改）。
餐厅卡有 `id="food-*"`（putien／jumbo／dtf／rasapura／violet／maxwell／songfa），逐日行程用来直链；D1 晚餐一句话带全 MBS 组四家（含 B2 的 Rasapura Masters）。
天天海南鸡饭：10:00–19:30、周一休息（Michelin 指南），卖完提早收。
`#food` 乌节路组：江南春（四季）、夏宫（康莱德）、华厅（乌节大酒店）、Fook Kin、Paradise Teochew（Takashimaya）、翡翠金阁 Crystal Jade Golden Palace（Paragon #05-22）、Song Fa Signatures（Paragon）、Chatterbox、Aburi-EN；
MBS 组：PUTIEN、JUMBO Signatures、鼎泰丰（#B1-01）、Rasapura Masters（B2 美食广场，2025-11 翻新重开）；其他组：National Kitchen by Violet Oon（市政区）、Candlenut（登布西）、麦士威熟食中心（牛车水）、松发总店、Sushi Katori（丹戎巴葛）。2026-10-31 用户：「Gourmet Paradise 我搞错了，是 Rasapura Masters 才对」——Gourmet Paradise（Marina Square）已删，勿再加回。
**2026-10-31 用户指定加的三家不受 4.2 门槛**：鼎泰丰 MBS 4.2（1,304）、翡翠金阁 4.3（886）、Rasapura Masters 4.0（2,602），评分照实写。新 7 家的 Google 评分取自 2026-10-30 CI 抓图（fetch-photos 的 rating 字段）；
海南美味佳肴鸡饭（远东广场）CI 评分 3.8，未达 4.2 门槛不放。
**餐厅不重复（2026-10-30 用户要求「那些有的餐厅就不要重复了」）**：每个品牌全页只留一张卡——JUMBO 留 MBS 的 JUMBO Signatures（删 ION 店）、
PUTIEN 留 MBS（删吉真那路店）、松发留新桥路总店（2026-10-31 用户指定「本来那家」，删 Centrepoint）。加新餐厅前先 grep 品牌名，已有就不加分店。
内容决定（勿擅自回退）：
- **2026-10-31 用户亲选 D3：植物园、牛车水佛牙寺**（原本还有甘榜格南）；只放在 D3，别处不放。
- **2026-11-01 用户拿掉甘榜格南**（苏丹回教堂＋哈芝巷，「主要我们也不是回教徒」），D3 下午改自由活动；`check-weather.mjs` 把甘榜格南／苏丹回教堂／哈芝放回整页禁词。勿加回。
- **2026-11-01 景点不写「必去」**（「不必放必去，让他们自己选」），D2 观音庙也一样；`check-weather.mjs` 整页禁「必去」，连 CSS 生成的标签也查。
  四马路观音庙仍在 D2。
- **2026-10-30 用户明确删除**：按摩、国家美术馆（景点）、
  滨海湾花园（花穹／云雾林／Garden Rhapsody 灯光秀）、酒吧（CÉ LA VI／Atlas／LeVeL33／Jigger & Pony）。
  **赌场一个字都不写**（「让他们自己来」）——他们主要是去赌场，所以下午留白，不排活动。
  National Kitchen 是餐厅照留（地址里有 National Gallery 字样是允许的），但描述不要叫人去逛美术馆。
- 9 月那本的**儿童活动、环球影城、体检、贵宾通道、包车分房、老板晚餐**一律不进本页（用户 2026-10-30 指示「去掉小孩子玩乐的地方」）。
  Banana Leaf Apolo（Google 4.1）、Crystal Jade（其他分店；Golden Palace 是用户 10-31 指定加的）、Syun、Sushi Tei、亚音、Miyuki、925、33 鲜味园评分不到 4.2 或位置偏远，不用。
- **限时活动（2026-10-30 用户：「限时活动你加下去，去不去由他」）**：只列不排进行程，区块开头中英各一句说明。顺序＝单场按日期 → 限期展演按结束日 → 每晚常态：
  My Chemical Romance（11/11，室内体育馆，可能售罄）→ 新加坡作家节（11/13–22，通行证约 S$15–30）→ Morgan Jay 单口喜剧（11/13 两场、11/14 一场，16+）→
  《CATS》（Sands Theatre，演到 11/15）→ SINGAPORAMA（国家美术馆中庭，免费，展到 11 月下旬）→ In the Ether（ArtScience，免费，到 12/6）→
  「圣窟：敦煌」（亚洲文明博物馆，到 2027/3/7）→ Spectra → 星耀樟宜雨漩涡灯光秀（每晚）→ 圣诞灯饰提示。
  活动卡照片（2026-10-30 CI 抓 8 张逐张挑，360 全景／餐厅／人像不要）：作家节 5、雨漩涡 5、CATS 4、Morgan Jay（Esplanade）3、MCR（室内体育馆）3、
  In the Ether（ArtScience，teamLab 展厅图不用）3、敦煌（ACM）2、SINGAPORAMA（国家美术馆，候选几乎全是馆内餐厅）1——合格照不足，日后可补。
  **不放**：teamLab、小印度屠妖节灯饰、樟宜节庆村、Fear No Power；Garden Rhapsody 是用户先前明确删掉的，且 `check-weather.mjs` 整页禁词会拦，也没放。
  乌节路圣诞灯饰：2026 开灯日官方未公布，卡上写「请留意乌节路官方公告」＋往年开灯日（2025=11/8、2024=11/9、2023=11/16）作参考。
- **读者可见文字不写制作备注**（2026-10-30 清理过一轮）：不写「来源／未查证／搜索摘要／两说并陈／推算／旧手册」这类字眼；
  没把握的写成读者能照做的提醒（「票价与场次请以售票页为准」「营业时间出发前请电话或上官网确认」）。
- 日程里的吃饭指引用 `.dayfoot`／`.note` 链到 `#food`，**不是 `.stop`**，所以没有相册也不违规；
  真正的地点卡（`.stop`／`.evt`）每张都带 4–5 张图（Candlenut 只有 4 张合格：其余是 360 全景或疑似同园区别家店）。
- 每张卡都写 11 月那天的营业时间；资料矛盾就写保守的那个（观音庙 → 写「7:00–18:00 一定开」）；查不到写成提醒（「出发前请电话确认」「有没有包厢请订位时询问」），不写「未查证」。
- D4：SQ958 12:30 起飞，不去 Jewel（见文末 2026-10-31）。
天气自检：`tools/check-weather.mjs` **已把本页加进去**（`[sg-nov]` 前缀：4 天结构、预报／部分预报／挂掉／窗口外、三档 PSI、
当天烟霾行，D2 替代方案要含观音庙、Violet Oon 与商场，D2 要有 6 张商场卡（每张 ≥4 图、其他天不得再放商场卡）、且不能再提美术馆／Capitol／按摩；另有一条整页禁词检查，
已删地点（Garden Rhapsody、花穹、云雾林、按摩、各酒吧、赌场）出现就红；佛牙寺／植物园／胡姬园只准出现在 `#day03`，甘榜格南／苏丹回教堂／哈芝整页禁、「必去」整页禁，
另有正向断言 D3 要有植物园、佛牙寺两张卡（第 1、2 站）、每张 ≥4 图、写明下午自由活动）；`tools/ci-decide.py` 的 `weather` 组也已登记本页。
加一天仍要配一组 `.wxbox`（`.wx`＋`.rainplan`＋`.hazeplan`），否则那支脚本会红。

**2026-10-31 用户给了确定资料**（Trip.com 行程单＋MBS WhatsApp）：
- 航班、酒店已订，见上。`check-flight-times.py` 的扫描范围已扩到 `*/*.html`（原本只扫 `*/index.html`，本页漏扫），TZ 表补了 CGK（UTC+7）。
- **座位（2026-10-31 用户已给）**：SQ153 Tan Chin Hooi 11A、Hew Chern Yang 49C；SQ133 Yap Lian Khoon 14A；
  SQ958 Tan Chin Hooi 14A、Yap Lian Khoon 15A、Hew Chern Yang 32G。各航段各自排座，别互抄。雅加达之后的回程航段不属于本手册，不放。
- **房型与接送（2026-11-03 MBS 确认单，用户给截图）**：分房 Tan Chin Hooi＝Paiza 一卧套房（海景，Paiza Premier Suite 1 Bedroom Sea View）；Yap、Hew＝Sands Premier 大床房（滨海湾花园景）。
  接送：11/11 **三人同一辆 MBS 专车（MPV）**——Tan、Hew（SQ153 12:50）走 JetQuay 贵宾通道（Quayside）入境、有电瓶车，在 CIP Terminal 上车**等 Yap 到了再一起出发**；
  Yap（SQ133 13:35）「一下飞机有机场人员迎接，陪同经主航站楼一般通道出关，再带到同一辆 MBS 专车」（英文 met at the aircraft by airport staff, who escort him out through the main terminal (regular immigration) to the same MBS car）（用户逐字定的口径，**不写否定句**如「没有电瓶车／不走贵宾通道」，也不写原因；电瓶车与 JetQuay 只出现在 Tan／Hew 那一路与 11/14 离境）；
  三人一起到 MBS Tower 1 B1 Paiza Lobby；接机牌各写「Mr Tan Chin Hooi」「Mr Yap Lian Khoon」；Paiza 礼宾 Wyman 会发短信。
  **11/14 10:00 Tower 1 B1 Paiza Lobby 上车**→CIP Terminal，JetQuay 贵宾通道（Quayside）离境，退房与早餐排在 10:00 前。（2026-11-03 用户改成 10:00，原 MBS 确认单写 10:30）
  用词：中文「JetQuay 贵宾通道（Quayside）」、英文「JetQuay CIP (Quayside)」。**Booking ID、JQ 编号、房间确认号、会员号与会员等级一律不写**（公开仓库；老板 App 也照此）。老板 App `trip-sg-2026-11` 的接机／酒店／送机三条已同步。
- **订位代号、电子机票号、Trip.com 订单号一律不进页面与 commit**（公开仓库）。
- **每天不写固定钟点（用户：「我不知道他们几点起来，不必固定时间」）**：D2/D3 只写「上午 → 午餐 → 其余时间自由」的顺序；
  D1/D4 是 `.tl` 时间轴，只有航班钟点（D1 07:00 金边家里出发、09:35、12:00、12:50、13:35；D4 12:30、13:20），
  其余节点 `.t` 写「落地后／下午／晚上／早上」；D4 唯一的非航班钟点是 MBS 确认的「10:00 Paiza Lobby 上车」（2026-11-03 起，取代旧的「建议 10:00 前」）。
  店家营业时间（观音庙、Takashimaya）属于店家信息，照留。
- D4 的星耀樟宜卡与所有 15:15 班机内容已删（12:30 班机去不了 Jewel）；Jewel 照片并进限时活动区的雨漩涡卡，那张只建议 D2/D3 晚上去。
- **2026-11-01 用户再指定三家（不受 4.2 门槛）**：YuCun Claypot Curry Fish Head（29/31 Sultan Gate，4.8／2,577，`#food-yucun`，「其他区域」组，标「武吉士」——**卡上不能写甘榜格南／Kampong Glam**（整页禁词）；2026-11-01 起只写在武吉士一带＋离 MBS／离牛车水的车程，不再链 D3）；
  新开「东部 · 友诺士一带」组：Katong Laksa (George's)（307 Changi Rd，4.5／702，`#food-katonglaksa`；**不是 328 Katong Laksa**；店内告示写 08:15–14:30 或卖完、部分周二休）、
  乐城海南鸡饭 Le Cheng Kampong（389 Changi Rd，4.7／1,246，`#food-lecheng`，与隔壁古早人台湾粥共用厨房）。三家照片各 4 张（CI 候选里有同图不同网址的重复，挑时剔掉）。
- **用户亲自指定的三家店（不受 4.2 门槛限制，地图链接用用户给的短链接）**：
  Paradise Teochew 改 **Takashimaya 分店**（391A Orchard Rd #03-10，Google 4.7／1,126 条）；
  松发肉骨茶改「本来那家」**新桥路总店**（11 New Bridge Rd，4.4／8,226 条，放「其他区域」组，Centrepoint 分店卡已删）；
  新增 **Song Fa Signatures**（Paragon B1-06，4.8／1,202 条，乌节路组）。松发与 Song Fa Signatures 是用户指定的两家不同店，不算重复。

- **两餐已订晚饭（2026-11-08 用户给，老板朋友订的）**：D1（11/11）`.tl` 最后一格 `.ev.fin` 改成「18:30 Beauty in The Pot（已订）」链 `#food-bitp`（乌节路组第 10 张，The Centrepoint 5 楼，4.7／3,491，照片 4 张），D1 标题改「乌节路晚餐」、雨天／烟霾备案与 Spectra 卡跟着改；D2（11/12）`.dayfoot` 改「已订：18:30 Sushi Katori」链 `#food-katori`（卡上已订字样）。**不写订位人名字、订位号、订位人电话**（公开仓库）。
- **营业时间一律查实写死**（2026-11-08 用户：「你不会查好了再放下去吗」）：不准写「请订位时确认」之类，`tools/check-trip-hours.py` 会拦；查法是 `fetch-photos.yml` 的 RESULT `hours`，来源不一就两种都写。

## sg-jkt-trip/jakarta.html（约 900 行；2026-10-31 建）
雅加达段手册，2026-11-14（六）～11-16（一）两晚三天，Tan Chin Hooi／Yap Lian Khoon／Hew Chern Yang 三人，双语。**版面与按钮做法同 `singapore.html`（见上一节「版面（2026-11-01 改版）」），本页另有蜡染主题覆盖段与 Transjakarta 线路色。**跟 `singapore.html` 配套：
两本 topbar 各有一颗 `a.jump`（新加坡「雅加达 →」、雅加达「← 新加坡」，CSS 一行 `.topbar a.jump` 两边都有）。已登记 `tools/lib/trips.py`（2026-11-16）。
**CSS／JS 整套复制自 singapore.html**，删掉了 PSI 条与 `.hazeplan`（JS 的 airQuality 整段拿掉，CSS 里 psi/haze 行也删了）；天气坐标改 PIK（-6.109, 106.744）、
时区 `Asia/Jakarta`、常态文案「十一月雨季常态 25–33°C，午后常下大雨」。**本页没有空气质量条**（新加坡 PSI 接口只管新加坡；要加就照槟城的 open-meteo 空气质量做法）。
天气自检：`check-weather.mjs` 已加 `[jkt]` 一段（3 天结构、坐标与时区、正常／部分／挂掉／窗口外、只有 ≥60% 那天标红、页面不得出现 #psi／.hazeplan、无 JS 错误）；`ci-decide.py` 的 weather 组已登记本页。
结构：topbar → nav（FLT／STAY／D1–D3／FOOD，顺序与区块一致）→ cover（酒店夜景）→ tip（雅加达比新加坡慢 1 小时）→
`#flights`(01：SQ958 去程＋All Indonesia 电子入境卡 note → SQ957 回程＋分开转机 note → SQ138〔Yap，红色 note：转机 1h25m 偏紧〕→ SQ158〔Tan、Hew，绿色 note：3h35m〕→ 行李额表) →
`#hotel`(02：Swissôtel PIK Avenue，⭐4.7，11/14 入住、11/16 退房，14:00 后入住、12:00 前退房；2026-11-01 加分房 note〔Tan Chin Hooi 套房含 11/15、11/16 早餐；Yap、Hew 各一间 Premier King 不含早餐〕＋早餐 note〔另两位在酒店付费或 11/15 去商场；11/16 08:30 出发商场未开只能酒店付费〕；D1 入住格写「约 14:00」、D3 早餐格已对齐；接送用户没给，不写也不写「待定」；Trip.com 确认号／PIN／订单号／价钱一律不写) →
`#itinerary`(03：`#day01` `.tl` 航班时间轴〔早上 MBS 退房→12:30→13:20→落地后车程 15–20 分→入住→晚上「朋友生日宴」，不写人名〕；
`#day02` 开头 note「今天以见朋友为主…」→ `.grp` 酒店附近 3 张 `.stop`（`#d2-pantjoran`／`#d2-angke`／`#d2-landsend`）→ `.grp` 市区 + 无车日 note（周日 05:30–10:00 Sudirman–Thamrin）→
5 张 `.stop`（`#d2-monas`／`#d2-kotatua`／`#d2-gi`／`#d2-pi`／`#d2-scbd`）→ `.dayfoot` 链 `#food`；`#day03` `.tl`〔建议 08:30 前离开酒店→11:10→13:55→15:20 SQ138→17:30 SQ158→到家〕) →
`#food`(04：PIK 酒店附近 6 家 → 市区 5 家，`.evt` 卡 id `food-maystar／putien／sanur／wingheng／pagisore／padangpadang／tangcourt／lifeng／songxl／taste／dtf`；2026-11-03 用户追加两家巴东菜 Pagi Sore、Padang Padang，地图按钮用用户给的 maps.app.goo.gl 短链接，营业时间 10:00–22:00 来自店家资料)。
内容决定（用户 2026-10-31 指定，勿擅改）：
- **每天不写固定钟点**，只有 D1、D3 航班时间轴有钟点；D3 唯一的非航班钟点是「建议 08:30 前离开酒店」（周一早高峰＋起飞前约 2 小时到）。
- 8 个景点与 9 家餐厅都是用户挑的；餐厅不受 4.2 门槛限制。景点评分、地址、营业状态来自 2026-10-31 CI 抓图（全部 open、≥4.2、标题对得上）。
- 营业时间查到的：May Star／PUTIEN 10:00–22:00；唐阁 午 11:30–15:00、晚 17:30–22:00；松香楼 10:00–15:00、18:00–22:00；Taste Paradise 午 11:00–15:00。
  没查到的写成读者能照做的提醒：Sanur（订位时电话确认）、Wing Heng（出发前看 Google 地图）、丽凤（每天午晚市，时段订位时确认）、Taste Paradise 晚市、鼎泰丰（随商场 10:00–22:00）。
- Monas 售票只收 JakCard 储值卡（现场可买），周一闭馆；红树林建议上午去（雨后泥泞）；Land's End 傍晚看日落。
- **订位代号、票号、订单号一律不进页面与 commit**（公开仓库）。
- **包车**（2026-11-03 用户给）：11/14–11/16 三天全程包车 Toyota Alphard（第四代），含 11/14 接机、11/16 送机，每天最多用 18 小时。手册写在三处：`#hotel` 分房 note 前的绿色「包车」note、D1「坐包车（Alphard）往酒店」格、D3「坐包车离开酒店 → 雅加达 T3」格（08:30 不变）；D2 原本没写打车，未动。老板 App（butler `trips.json` 的 `trip-jkt-2026-11`）写在入住条目 note 与 11/16 08:30 条目 note。**价钱（含超时加价）一律不进手册**（公开网页），老板 App 也暂不写；回程单程接送价未定，用户告知前不写、也不写「待定」。车的照片不加。
- 照片：每张卡 4–5 张，2026-10-31 CI 抓 8 张／家后逐张看缩图挑；360 全景、人像、广告文字图、重复图都剔掉。Grand Indonesia、Plaza Indonesia、Kota Tua、Land's End 合格照只有 4 张。

## seoul-trip/index.html（约 1800 行；2026-11-19 建）
首尔家庭手册，2027-01-02（六）～01-08（五）7天6夜（首尔住 6 夜，1/3–1/8，旅行社订 6 晚、1/3 凌晨提早入住），6 人含 10、13 岁两个小孩（全名写在封面），旅行社接送（VE Elite Travel 私人团，2026-12-05 旅行社 rv.1 起；原 Alan Travel），双语。用户原话「请用之前新加坡雅加达的做法」，所以**整套版型复制自 `sg-jkt-trip/jakarta.html`**（礼宾风 CSS、站点竖线时间轴、方角 `btn-map`、nav 跳转、自动跳当天、tapGlow、`siteLangUser`、天气条、`.flive` 航班实时框），去掉 PSI／烟霾。已登记 `tools/lib/trips.py`（2027-01-08）、`home/index.html` 的 `HOME_DATA`、`tools/check-sw-version.py` 的 `PWAS`。
- **主题（韩国宫廷／丹青）**：文末 `:root` 覆盖段——靛蓝（쪽빛）`--navy:#1b2a55`＋金 `--gold:#b39149`＋石绿 `--jade`。纹样全是 CSS：`--changsal` 窗棂（封面上下纹带、区块标题下、页尾；**用到的地方不要再设 `background-size`**，尺寸写在变量各层里，否则变实心色块）、`--dancheong` 丹青三色细带（每天标题上沿、餐厅分组线）。**丹青本来的红不用**，红只给警示。
- **1/2（六）出发日 `#day00`（2026-11-21 用户交代：「2号要写早上9点金边家里出发」）**：逐日在 D1 前多一天 D0（`data-date=2027-01-02`，线色复用 `--l1`），站点 09:00 金边家里出发→11:45 CX608→15:30 香港转机→20:05 CX426，只写已知时刻、不编车程；航班用页内链接引用 `#fl-cx608`／`#fl-cx426`（这两张登机牌卡的 id），不重复整张卡；daystrip 有 D0 chip；1/2 不写任何用餐。自检第 ⑧ 项 `check_day00` 守着（D1 里旧的「1/2 从金边出发见航班」那句已删，复活会红）。
- **出发时间（2026-11-21 用户：「出发时间一般是10点早上 时间我们自己定 我们私人团的」）**：这团是私人团，每天一般早上 10:00 从酒店出发，时间自己定。D1–D5 的出发站点一律 10:00（**2026-12-09 起 D1 例外：写「睡饱后」**；2026-12-05 起 D1 也有：10:00 出发去 Seoul Sky；D0 09:00 金边家里出发、D6 06:30 赶 10:00 航班不在此列）；出发后的时刻按 10:00 顺延（D2 约 11:00 入园、13:00–14:00 离开爱宝（最晚 15:00）、约 15:35 到水原（2026-12-09 晚改，见「离园时间」条；原 17:30 离开、18:10 到）；D3 补了 10:00 出发站点，不写车程）。「私人团，时间可自行调整」提示只在 `#itinerary` 开头放一处。自检第 ⑨ 项 `check_depart_time` 守着。
- **午餐时间（2026-11-21 用户：「吃饭是12点半到1点之间 10点出发酒店 意思是10-12点这段时间要先去景点」）**：这团午餐 12:30–13:00；10:00 出发后 10–12 点先去景点。D1–D5 时间轴各有一个 12:30「午餐」`.ev`（放在上午景点 `.stop` 之后、下午行程之前，只引用「吃饭」栏已有的餐厅锚点；2026-12-05 rv.1 起每天都点名当天的店：**（对调后 2026-12-09：D1 Galaxy 附近周日有开的 4 家、D3 蚕室 5 家，合计 27 家）**D1 5 家（蚕室，含 Haemok／Bogil 两家日料）／D2 1 家（爱宝园外附近只剩 Yukpanjang，12:30 本身仍在园内吃；12 公里内没有日料）／D3 6 家（Galaxy 附近 3 家烤肉＋12 公里内当天有开的日料 Haemok／Bogil／Saikabo）／D4 9 家（Starfield 高阳附近 3 家烤肉＋日料最近的 6 家：Teien／Tamai／Hikarimono／TAWA／Hamru／Hibari，第 7 家 Namu 留给筛选）／D5 9 家（汝矣岛 3 家烤肉＋日料最近的 6 家：Dandan／Hibari／TAWA／Namu／Tamai／Teien，其余 Hamru／Hikarimono／Saikabo 留给筛选）；日料的距离、当天营业日（`data-lunch-days`）都由快照算，不手填；2026-12-05 验收后又删 Jyo Jyo，原 4 家，2026-12-05 删掉拉面／拌面／荞麦面／炸猪排 11 家＋大阪烧 1 家后的数字，时间轴与「吃饭」栏点名同一批；2026-12-05 用户从日料候选里只挑 Haemok 与 Bogil 放 1/3，其余候选都不要）；D1 上午 10:00 出发去 Seoul Sky（不再有「上午休息」例外）。**「吃饭」栏（`.dayfoot`）已于 2026-12-08 整个拿掉，别加回**（见本节末「删吃饭栏」条）；营业时间与距离只在餐厅卡上。自检第 ⑩ 项 `check_lunch_slot` 守着。
- **每天线路色（首尔地铁线色压低饱和，禁红）**：D1 1号线深蓝 `--l1`、D2 2号线绿、D3 3号线橙、D4 5号线紫、D5 9号线金、D6 4号线天蓝。
- 结构：topbar → nav（航班／住宿／D1–D6／餐厅／玩乐／资讯）→ cover → `#overview` 总览（7 天一览＋航班／住宿按钮；「出发前要确认」框已于 2026-12-04 拿掉）→ tip → `#flights`(01，4 张 `.bpass`：CX608 KTI→HKG 2h45、CX426 HKG→ICN 3h35、CX417 ICN→HKG 4h15、CX605 HKG→KTI 2h45，香港转机去 4h35／回 2h45，仁川 T1 国泰柜台 09:00 关) → `#hotel`(02，Sofitel Ambassador Seoul 6 晚，Opera Suite／Prestige Suite／Luxury Room 三间都在 29 楼) → `#itinerary`(03，`#day01`~`#day06`，`data-date="2027-01-03"`…`-08`) → `#food`(04，56 张 `.evt`（2026-12-06 起；下文旧数字是当时的），id `food-*`，按 Naver 类别两组：烤肉（猪肉为主）26／日本料理 13（2026-12-05 又加 1/4 爱宝周边两家 Yangsando［鳗鱼饭，`food-yangsando`］与 Mike［日式料理，`food-mike`］，11 → 13；含居酒屋、烤鸡串，2026-11-21 用户要求统一；2026-12-05 用户说「拉面 拌面 荞麦面 炸猪排这些 不要」、又说「大阪烧也不要」，11 家拉面／拌面／荞麦面／炸猪排＋1 家大阪烧整张拿掉，原 22）；第三轮 2026-11-20 用户拍板整组移除韩定食、生鱼片与中餐) → `#fun`(05，26 张 `.evt`，id `fun-*`，全室内：电玩城夹娃娃 16 家排最前（原 8＋2026-12-05 新增 8），其余室内 10 处；2026-11-21 加了 JUMP 芦原区立冒险乐园 `fun-jump`、VR Zone COEX `fun-vrzone`、国立果川科学馆 `fun-gwacheon`，JUMP 与果川周一固定休，卡上标 1/4（一）休) → `#info`(06，`.info` 实用资讯) → footer。
- **⚠️ 选店标准（找店、派 researcher 前必须整段抄进委派 prompt；2026-12-05 用户：「之前吃的也是找错方向 不是做手册前给你说过了 你怎么会忘了」）**——这团的偏好 2026-11-20 就讲过、也存在 vault（`travel/2026-11-22-首尔亲子行程-2027-01.md`「这团的偏好」），12-04～05 补店时没先读，连续三次找偏（拉面炸猪排等平价店、自助烤肉、水族馆保龄球），全部白做。
  - **餐厅**：只吃午餐 12:30–13:00；**中上等级**；两位不吃牛（纯牛肉店不要，菜单要有猪肉／鳗鱼等非牛选项）；Google ≥4.2，Naver 评论多的优先。 日料／居酒屋要看**午餐菜单**：中午能点的饭类不能只有生食或牛肉（2026-12-06 用户拿掉 아이노쇼텐：「选择太少了」）。
    - 要：韩式烤肉（以猪肉为主、有人帮烤的正式店）；日料要**鳗鱼饭、日式料理（套餐、有炸鸡块那种）、中午也开的居酒屋、釜饭**这类档次（参照 TAWA、Hamru、Tamai、Teien、Hikarimono、Haemok、Bogil）。
    - 不要：中餐、炸鸡专门店、韩定食、生鱼片／寿司专门店、omakase、**拉面、拌面、荞麦面、炸猪排、大阪烧、自助烤肉**（后六类 12-05 用户点名，自检第 17 项守）。
  - **玩乐**：冬天只要室内，**以电玩城／夹娃娃为主**（Google ≥3.8）。水族馆、保龄球、蹦床、水上乐园这类 12-05 找来被用户否掉，不要再当「补玩乐」交上去。
  - 范围：有包车，可以放宽（12-05 用户：「范围调大点也没关系」），约 15 km 内。
- **旅行社确认版 rv.1（2026-12-05，用户给的 `V-VIP_7D6N_SEOUL_WHITE_WINTER_HOLIDAYS_EVGD2027-rv.1.pdf`；旅行社改名 VE Elite Travel）**：酒店确定 **Sofitel Ambassador Seoul**（Google 4.6／2,198 则，Naver 1374313303，地址 209 Jamsil-ro，+82 2-2092-6000），`.stay` 仍写「首尔 · 1月3–8日」（老板 App 解析靠这串字）、标签「6 晚」；分房三间都在 29 楼（2026-12-10 起；原写同层）：Opera Suite＝Tan Kuan Ze＋Tan Yong Liang＋Chet Pov（一张 King＋保姆加床），Prestige Suite（Opera 隔壁）＝Tan Chin Hooi＋Thun Savry，Luxury Room 37㎡＝Hew Chern Yang（2026-12-10 确认信：③ 是 Luxury 不是 Deluxe；官网 sofitel-seoul.com/en/rooms/luxury 写 37㎡、Double or Twin Bed，故床型不写）；**不写价格、加床费、订单号**；酒店标签里不准再有「待确认」「Westin」。逐日（**2026-12-09 起 D1、D3 已对调，见本节末「1/3 与 1/5 对调」条；下面的 D1／D3 写的是对调前**）：D1＝00:40 抵达→凌晨提早入住→早餐→10:00 上午乐天世界（`#d1-lotte`，一日自由券）→12:30 蚕室午餐→下午 Seoul Sky（`#d1-seoulsky`，含门票）（12-05 用户：「早上会直接去lotte world」）；D3＝10:00 出发去 Galaxy（`#d3-galaxy`，周二 11:00 开门，1/5（二）没有机器人表演，只有互动体验；12-05 用户：「galaxy先去 我们没那么早出门的」）→12:30 Galaxy 附近午餐→下午南杨州草莓＋「备用方案：不想去 Galaxy 的话」框（连 `#fun-legend`／`#fun-lumieres`，周二开、室内、Google ≥4.2，写直线距离）；D4＝SMOB→12:30 Starfield 高阳附近午餐→下午明洞（**弘大整段删掉**，`#fun` 里四张弘大卡仍在但逐日不再引用）；D5＝The Hyundai Seoul→汝矣岛午餐→SEOULDAL（12:00–22:00，空中 15 分钟、连安全说明和登机共约 30 分钟）；D6 早餐＝简便早餐（三明治和饮料）。餐厅 rv.1 新增 28 家、同日删掉其中 11 家拉面／拌面／荞麦面／炸猪排（menchurujamsil hanabi masinnae sobalang tonka seukimaya pilsalgi haruae suzak menchuruyeouido jeongdon）＋1 家大阪烧（okoyaki）后剩 16 家，同日用户又从高档日料候选里挑 해목 롯데월드몰점（Haemok，鳗鱼饭三吃，有儿童鳗鱼饭）与 보길（Bogil，釜饭，有鳗鱼釜饭）两家放 1/3 蚕室、各自生成卡片与快照（`food_group:jp`），共 18 家，之后 12-05 用户说「自助烤肉不要」，爱宝周边 Biwichi／Lagrils 两张卡删掉，现共 16 家，其后删 Jyo Jyo 剩 15 家（1/3 蚕室 5、1/4 爱宝周边 1（只剩 Yukpanjang）、1/5 Galaxy 周边 3、1/6 高阳 3、1/7 汝矣岛 4），每张卡的 `data-*`、营业时间（Naver 周表转成「1/3（日）…；1/4–1/8（一至五）…」）、`离酒店`、快照条目都由生成脚本从数据文件算出、不手填；新卡在各组最前（按日期），旧 22 家在后（日本料理组最前是 Haemok、Bogil），其 `data-km`／`data-trip-km` 与「离酒店」行已按 Sofitel 重算。玩乐区各卡「离酒店」当时曾改成对 Sofitel 的直线公里，**同日又改成车程（见下面「车程按新酒店重算」条）**（原「车程约 N 分钟」是对旧酒店估的，已删；G-Plex（已删，2026-12-08，Naver 查无此店）没有 Naver 坐标算不了，这行拿掉）。**注意**：旧 spec 说 `ev-skydeck` 是 Seoul Sky，其实它是市厅展望台，Seoul Sky 的资料是 2026-12-05 另抓的（`seoul-place-status.json` 里 title「Seoul Sky」）。自检 `check_rv1`（第 16 项）守这些事实。
- **车程按新酒店重算（2026-12-05，用户：「车程也要重新算」）**：页面所有车程改成 Sofitel Ambassador Seoul 出发。**数据正本 `tools/lib/seoul-drive-times.json`**（place_url → 秒数／分钟数／直线公里，`legs` 是机场与逐日各段，`_meta` 记来源与日期）：来源 OSRM 公共路线服务 `router.project-osrm.org/table/v1/driving/…`（驾车、免路况，**不含塞车**），沙盒连不上、用 CI 的 `fetch-url.yml`（mode=html）一次请求拿 78 个点（酒店 `sources=0`）；坐标用快照 `naver_lat／naver_lng`，仁川 T1 用 37.4492,126.4510（OSM 的 Nominatim／Overpass 在 CI 也被挡，没有第二来源；相邻点 63–73 分钟，取贴近航站楼的一点＝65）。取整到 5 分钟、最少 5。写法：卡片 `离酒店：车程约 N 分钟`／英文 `From the hotel: about N min by car`（49 张）；**直线不到 1 公里的 9 张（乐天世界一带，步行可达）仍写「直线约 X 公里」**，不写车程；（2026-12-08 起每张卡都有这行，见第 31 项；当时没有 Naver 坐标的 G-Plex（已删，2026-12-08，Naver 查无此店）就是被省掉的）。逐日：仁川 T1↔酒店 1 小时 5 分钟（原 1 小时 15 分钟；D6「约 07:45 抵达」跟着改 07:35，D1「约 02:30 到酒店」是含入境时间的估计未动）、D2 去 Everland 35 分钟（原 1 小时）、Everland→Starfield 水原 30 分钟（原 40，与酒店无关但一并按 OSRM 算，18:10 到改 18:00）、D4 去高阳 Starfield 35 分钟（原 50，10:50→10:35 到）、D5 去 The Hyundai Seoul 15 分钟（原 25，10:25→10:15 到）、D3 Galaxy「离酒店车程约 10 分钟」。**（声明已改，见下一条「车程统一乘 1.3」：现在是「车程按一般路况再多留三成时间估算；上下班尖峰仍可能更久」，仍只在 #info 的「交通」行写一处，不再有「不含塞车」。）**午餐筛选的 `data-km`／「离酒店 1 公里内」／餐厅栏里的「直线约 X 公里」（离当天行程的距离）**不动**，仍是直线。自检第 ⑱ 项 `check_drive_times`（对着 JSON 核卡片、各段、旧值、声明一处；对修改前的页面跑红 172 项里含它，改完绿；11 种人工变异验过会红）。要重算（换酒店、加地点）：照 JSON 的做法再跑一次 OSRM、更新 JSON 与页面。
- **车程统一乘 1.3（2026-12-05，用户：「车程统一加 30%」）**：OSRM 是不塞车的时间，太乐观。`seoul-drive-times.json` 的 `seconds` 仍存 OSRM 原值，`minutes` ＝ `seconds × _meta.factor`（1.3）再取整到 5 分钟；**系数只写在 JSON 的 `_meta.factor`，检查脚本读它，不在别处写死**（要改系数：改 factor、重算每条 minutes、改页面、改声明里的「三成」，第 ⑱ 项会逐项对）。新值：每张卡「离酒店」多 5～10 分钟（共 49 张，直线 <1 公里的 9 张不动）；仁川 T1↔酒店 **1 小时 25 分钟**（原 65 分钟，3 处）、D2 去 Everland 45 分钟（约 11:00 入园不变）、Everland→Starfield 水原 35 分钟（**到达 18:00→18:05**，水原卡「离 Everland」中英同为 35 分钟，英文原先错写 40 分钟）、D4 去高阳 Starfield 45 分钟（**到达 10:35→10:45**）、D5 去 The Hyundai 25 分钟（**到达 10:15→10:25**）、D1 到酒店 **02:30→02:50**（＝00:40 落地＋入境取行李约 45 分钟＋车程 85 分钟）、D6 抵达仁川 **07:35→07:55**。到达时刻的算法写在 JSON 的 `_meta.arrivals`（出发钟点＋车程＋入境分钟），第 ⑱ 项逐处核对（中英各一处）。声明改成「车程按一般路况再多留三成时间估算；上下班尖峰仍可能更久」（英文 plus 30% extra time／rush hour can still take longer），「三成／30%」由 factor 算出，**旧说法「不含塞车」、旧老值「车程约 1 小时 5 分钟」（`stale_unscaled_phrases`）复活会红**。直线距离（餐厅筛选、`data-km`／`data-trip-km`、步行可达 9 张卡）不动。对改前页面红 124 项，改后绿；系数改 1.2、拿回旧声明、改错一处到达时刻或英文水原值，各会红。
- **1/4 爱宝是 Dream Tour 的 Select Tour（2026-12-10，旅行社 WhatsApp 核对；不是 Private Tour）**：Q-Pass 可优先玩 5 项（当天现场选）；停近正门、Dream Tour 专用入口、休息室有人说明流程但**无全程陪同**。页面（`#d2-everland-guide` 的 h5「Dream Tour 精选行程（Select Tour）」＋D2 10:00 出发那条）不准写全程陪同／团体合照／冲印／Private Tour，也不写价钱、预约时段、旅行社人员名；自检第 33 项守（含对「没有人全程陪同」否定句放行）。
- **D2 爱宝乐园详细介绍（2026-12-05，用户：「爱宝乐园详细也写下去，比如室内玩乐有什么，什么种类的玩乐比较多」）**：`#d2-everland` 卡里（Google／Naver 按钮行之后）多一块 `<div class="evg" id="d2-everland-guide">`，中英成对：总览（官网分类数：游乐设施 46、动物园 16、表演 4、餐厅 35、便利设施 26、礼品店 23、拍照点 1；46 项里 31 项身高下限 ≤105 厘米或没有、130 厘米以上刺激型只有 5、110–120 有 10，**家庭型最多**，魔法乐园一区 19 项）→五个园区→室内清单（Panda World 室内外两段、Panda 2nd House 室内、Space Tour 4D、电玩厅 Game Pia／Game Adventure；官网没标室内的当户外）→旅行社 Dream Tour 优先入场五项对照官网→孩子段（2026-12-09 起按身高 140／158 讲，见「孩子身高」条；原 10 岁／13 岁按年龄的写法已废）→停运与时间→来源。**事实来源**：爱宝官网是 Vue 单页（`www.everland.com` 只回空壳），真数据在 `wwwapi.everland.com/api/v1/iam/facilities/`（`kind?parkKindCd=01&faciltCateKindCd=01..07` 每类清单含英文名、介绍、身高、运行时间；`dailyOper?parkKindCd=01&salesDate=20270104&currentPage=1&pagePerCount=200` 与 `closed?…&operTypeFlag=A` 取 1/4 时间表与停运名单；设施分类码 01 游乐设施、02 表演、03 动物乐园、04 餐厅、05 便利设施、06 礼品店、07 拍照点；区域码 02 美洲探险、03 魔法乐园、05 欧洲探险、06 动物乐园）。**沙盒与 CI 的 urllib 直接请求会被 403／302，必须在 `everland.com/everland/map/list` 页面里用浏览器内 `fetch`**（所以要无头浏览器：临时在分支上加 push 触发的 playwright workflow，用完删，勿合入）。整理后的事实存 `tools/lib/seoul-everland.json`（`_meta` 记日期与来源）。**要点（改页面前先读）**：① 官网 1/4 时间表多数标「准备中」（STND，预排），停运名单是已定的：monimo-RUSH（原 T Express）、Thunder Falls、Amazon Express（冬季停运）、Flying Rescue（维修）、Play Yard（施工）；**旅行社优先入场五项里 Amazon Express 1/4 官网列冬季停运**，用不上。② **双胞胎熊猫 Rui Bao、Hui Bao 已定 2026 年 12 月第三周去中国**（爱宝新闻稿 witheverland.com/427907、427923，9/30、10/19），1/4 看不到；官网仍列 Panda 2nd House 1/4 10:00–17:00。③ Space Tour 4D 周一至三放《To the Lost World》、周四至日放《Monster Family 4D》，1/4 是周一。④ 官网 1/4 表演时间表是空的，圣诞拍照写到 12/31。⑤ 官网没有室内标记，室内清单只收官网原文写「不受天气影响」「室内放养」或影片放映的；Panda World 室内外靠 seoultourism.org 与中央日报。⑥ 乐园 10:00–20:00（Naver）但多数游乐设施预排 18:00–18:40 前结束。官网这几处是 2026-12-05 取的，爱宝时间表会变；想更新就重跑浏览器取数、改 JSON 与页面。自检第 ⑲ 项 `check_everland_guide`（数字、五园区、室内清单、优先入场、停运名单、时间表、身高线与上限、熊猫、片名、来源网址、中英成对、不准有「请查／自行」，全部对着 JSON；对改前页面红，8 种以上人工变异验过会红）。
- **玩乐区新增 8 张电玩卡（2026-12-05，用户拍板）**：fun-zzangsuwon（짱오락실 수원역점）、fun-funcitysuwon（펀시티 스타필드 수원점）〔1/4〕，fun-ppyong（뿅뿅오락실）、fun-zzangguri（짱오락실 구리돌다리점）〔1/5〕，fun-zzanggu（짱구게임장）、fun-zzangsangam（짱오락실 상암동 메가박스점）、fun-funcitygoyang（펀시티 스타필드고양점）〔1/6〕，fun-action（액션 영등포 타임스퀘어점）〔1/7，近汝矣岛〕；接在 fun-funcity 之后、「电玩城 · 夹娃娃」组变 16 处。格式与旧电玩卡一致，另有三行：**顺路**（哪天顺路、直线几公里）、**营业时间**（当天时刻；抓到的周表不全的店只写查到的那一天）、**未成年人**（「未满 18 岁可待到 22:00（韩国法规）」，구리 21:00 关门所以没有这行）。数据来自 CI 抓取（候选清单 `seoul-arcade-more.json`／`seoul-arcade-large.json` 在 session scratchpad，不进仓库；规模证据 `size_evidence／size_sources` 已存进快照条目）。离酒店车程用同一次 OSRM table 请求补进 `seoul-drive-times.json`（×1.3：水原站 45、水原 Fun City 45、뿅뿅 5、구리 20、짱구 35、상암 35、高阳 Fun City 45、액션 30 分钟）。照片 4 张/家逐张看过：Naver 优先；짱구게임장的 Naver 图全是机台商品图（白底），改用 Google 的店内照；구리有 2 张 Google。**用户不要的店**：게임천국、게임랜드、액트몬（小店换掉）、PSR、TFL、仁川삼산——自检第 ⑳ 项拦。**Fun City 两家破例**（用户原话：「Fun City 两家都放」）：水原 Google 3.0（4 则）、高阳 Google 没有评分，低于电玩类 3.8 门槛，写进 `RATING_EXCEPTIONS` 白名单（门槛本身不放宽），快照条目有 `rating_override_note`；高阳卡评分行写「Google 未显示评分」（快照 `google_rating: null`＋`google_reviews: 0`，`check_ratings` 认这种写法），Naver 4.42，Naver 状态 unknown 用 `naver_note` 放行、时间 10:00–22:00 是 Naver 博客写的每日时间。自检第 ⑳ 项 `check_fun_ratings`：玩乐区门槛（电玩城组 3.8、其余 4.2，VR Zone 3.8）、破例名单与 `rating_override_note` 双向对、8 张新卡事实（组、日子、营业时间、未成年人、车程）、排除名单；对没有这 8 张卡的页面红，把 뿅뿅 评分改 3.0／把 Fun City 移出名单／名单里的店缺说明／出现 게임천국，各会红。
- **自助烤肉不要（2026-12-05，用户原话）**：Biwichi（`food-biwichi`）与 Lagrils（`food-lagrils`）两张卡整张删（快照条目同删），D2 午餐站点与吃饭栏改「园外附近的 1 家」，烤肉组标题 28→26，餐厅区 52→50 张，筛选初始「50 家符合」。自检第 ⑰ 项加了禁用词：中文「自助烤肉」、英文 self-service barbecue／self-serve／self-grill／self BBQ、韩文「셀프」（页面 `.orig` 与快照 naver_category／title），对删除前的页面红、删完绿。
- **酒店第 4 张照片（2026-12-05）**：原来是浴室，换成客房（King 床、扶手椅、书桌的 Sofitel 客房，Naver 访客照，CI `fetch-photos`（google 20 张／naver 24 张）＋`photo-preview` 逐张看过）。Google 那 20 张里没有这家的清楚客房（是全景图或别家客房）。
- **订位代号（FPVOBS 等）、订单号一律不进页面**（公开仓库，沿用新加坡那本的规矩），航班卡只按人名列座位。
- **韩文原店名放 `<div class="orig">`（在 cn/en span 之外）**：`check-html.py` 只扫 cn/en span 里的韩文，店名原文放外面就不必登记白名单，也不会在英文模式被隐藏；地址里的楼层要写 B1／3F，别留「층」。
- **品牌、商场一律写现场招牌名（2026-12-08 用户：乐天玛特改 Lotte Mart）**：中文侧写招牌上的英文名（必要时括号附中文），不写生硬音译——Lotte Mart 松坡店、Emart 明逸店、新世界百货（Shinsegae）本店（同卡第二次起可简写 Shinsegae）。**地名不改**（同日用户一度要把乐天世界、爱宝乐园、明洞、汝矣岛改英文，随后撤回：这些华人熟悉的地名、蚕室／弘大等一律保持中文）；已中英并列的保留（Hanaro Mart、The Hyundai Seoul 汝矣岛现代百货）。自检第 29 项 `check_brand_signage` 禁「乐天玛特／易买得／喜互惠／乐购」与单写「新世界百货」；新增连锁品牌时把它的音译写法加进 `BRAND_TRANSLIT`。
- 逐日里**同时出现在玩乐区的地点**（Zzang、Trickeye、NANTA、溜冰场、乐天世界等）不再重复做 `.stop` 大卡，只在 `.note` 里链到 `#fun-*`；只在逐日出现的（爱宝、星空图书馆、Galaxy、草莓农场、SMOB、The Hyundai Seoul、SEOULDAL）才是 `.stop`。餐厅卡的说明里必须有「日期＋确切时刻」（`check-trip-hours` 会拦），营业时间由 JSON 的英文星期表自动换算。
- 天气：坐标 37.5644,126.9801、时区 Asia/Seoul，常态文案「一月常态 −6～2°C，干冷多风，偶有降雪」；`wmo()` 多了雪的代码，`.wx.wet` 的标签改成「雨雪／SNOW / RAIN」。只有 1/3–1/8 六天有 `.wxbox`，1/2 出发日 `#day00`（金边→香港→飞机上）刻意不放首尔天气。自检：`check-weather.mjs` 的 `[seoul]` 一段（2026-11-22 加：六天结构、坐标时区、预报抓 1/3–1/8 不含 1/2、晴／有雪／阵雪与零下温度「-8～-1°C」、≥60% 才标红且带「雨雪／SNOW / RAIN」字样、部分／挂掉／窗口外），`ci-decide.py` 的 weather 组已登记本页；用四种人工变异（时区、拿掉雪、拿掉标红、读错格）验过会红。
- **航班实时框**：4 张 `.bpass` 各有一个 `.flive`（CX608／CX426 `data-date=2027-01-02`、CX417／CX605 `2027-01-08`），页尾 `FLIGHT-LIVE` 段与 `boss/index.html`、新加坡／雅加达两本一字不差（段内注释还写「三处」，首尔是第四处）。**4 段航班已在 butler 追踪**（2026-11-22，butler-bot 682b9b0 登记进 `data/flights.json`，线上 `/flight-status` 四段都回 `tracked:true`）：现在框里显示「起飞前 2 天开始显示实时状态」，起飞前 48 小时起由 AeroDataBox 真数据覆盖。自检：`check-flight-live.mjs` 已加首尔（版面、四处一字不差、+08:00 落地／+09:00 跨午夜到达 00:44／+09:00 延误／+08:00 准点、接口 500 整框隐藏），`ci-decide.py` 的 flightlive 组已登记。
- **第三轮（2026-11-20）：韩国以 Naver 为准**。评分门槛看 Google（≥4.2，电玩 ≥3.8），营业时间／营业状态／照片／菜单看 Naver。**每张地点卡两颗地图按钮**：Google `class="btn-map"`（`check-seoul-trip` 靠它对快照）＋Naver `class="btn-map btn-map-naver"`（链接 `https://map.naver.com/p/entry/place/<id>`，石绿图标）；Naver 抓不到的（G-Plex（已删，2026-12-08，Naver 查无此店）、南杨州草莓农场）只有 Google 那颗，卡上时间标「来源 Google」。营业时间由 Naver 的周表（含 브레이크→午休、라스트오더→最后点餐、정기휴무→公休）换算成 1/3–1/8；Naver 没有时间字段的（Starfield 水原图书馆、NANTA、酒店）沿用 Google 并注明。**Galaxy Robot Park 在 Naver 只周一休馆，但注明机器人表演只在周五六日**，所以置顶第 2 条改成「1/5（二）没有表演」，调法不变。Gametopia 的 Naver 另写了未成年人可进入时间 09:00–22:00。照片优先 Naver（`urls`，ldb-phinf 店家图优先），逐张看缩图挑（访客照常有菜单、人像、海报，要剔）。快照 `tools/lib/seoul-place-status.json` 每条多了 `naver_id／naver_title／naver_status`（open；Naver 没有状态字段的写 unknown＋`naver_note`），`check-seoul-trip` 第 4 项核对页面上的 Naver 按钮与快照一致。**Naver 抓取可以并行开多个 run，但 fetch-photos 的提交没有 rebase，并行会互相挤掉：结果从 run 日志的 `RESULT {` 行取回（`gh run view <id> --log`）。**
- **Naver 按钮三件套（2026-11-21，用户原话「naver链接全部给我一键导航去店家菜单 不然点开一直看到韩文烦死了」）**：每张有 `naver_id` 的卡 = Google `btn-map`＋Naver「导航 NAVI」＋「中文菜单 MENU」（餐厅）／「中文介绍 INFO」（其余），**页面里不准再有 `map.naver.com`**。原因（CI 手机模拟实测，报告在 session 记录）：`map.naver.com/p/entry/place/<id>` 带任何 `lang/locale` 参数都会被丢掉——iPhone 跳到 `m.place.naver.com/restaurant/<id>/home` 全韩文，Android 落到「请安装 NAVER Maps App」中转页；`?lang=en|zh` 对 m.place 也无效。有效的是 **`?locale=zh_CN` / `?locale=en`**（会写进 cookie `PLACE_LANGUAGE`，之后同浏览器沿用）。格式：①导航 `https://nmap.place.naver.com/launchApp/route?path=route&type=place&dlat=<纬>&dlng=<经>&did=<id>&dname=<编码店名原文>&appname=<编码 https://jarixhew-bit.github.io/skills-github-pages/seoul-trip/>`（Naver 自家「길찾기」按钮同款；装了 App 直接开路线，iPhone 没装 → 网页路线图、终点已填，Android 没装 → 转 Play 商店；`appname` 官方要求移动网页填网页 URL）；②餐厅菜单 `https://m.place.naver.com/restaurant/<id>/menu/list?locale=zh_CN`；③非餐厅 `https://m.place.naver.com/place/<id>/home?locale=zh_CN`（20 家景点／电玩／酒店实测全能开并翻成中文，酒店会自动转 `/accommodation/`）。②③带 `data-naver-locale`，页尾 `applyLang()` 在切英文时把 `locale=zh_CN` 换成 `en`。坐标、类别来自 Naver 抓取器 RESULT 的 `coord{x=经,y=纬}`／`category`，存在状态快照 `tools/lib/seoul-place-status.json` 的 `naver_lat/naver_lng/naver_category`；dname 用快照的 `naver_title`。按钮版式：`.links:has(> .btn-map-naver)` 两列，Google 与官网整行，导航＋菜单并排。**新增带 Naver 的地点要在快照补 `naver_id/naver_title/naver_category/naver_lat/naver_lng`，`check-seoul-trip` 第 4 项逐项对。**
- **餐厅分组以 Naver 业态类别为准（2026-11-21，用户抓到「日本料理组混了居酒屋、居酒屋组混了烤鸡串」）**：现为 韩式烤肉 28（`육류,고기요리`／`돼지고기구이`／`정육식당`；아내의휴일 的 `한식` 太宽，靠快照 `group_override_note` 放行）／日本料理 11（Jyo Jyo 删后；2026-12-05 加 28 家时曾到 22，同日删 12 家面食／炸猪排／大阪烧；对照表已拿掉 `돈가스`／`일본식라면`／`우동,소바`；同日 用户再定「日本料理统一成一组」：`일식당`／`이자카야`／`꼬치`·`야키토리` 都归这组；顺序 Haemok、Bogil、TAWA、Tokyo Saikabo、Nihonbashi Tamai、Hamru、Teien，接 Namu、Sakaba Dandan、Hikarimono、Hibari）。分组只准 `<div class="grp" id="grp-bbq|jp">`（自检会拦 `grp-izakaya`／`grp-yakitori` 复活），快照每家记 `food_group`。要偏离一律先改快照对照表 `CAT_GROUP`（check-seoul-trip.py）或写 `group_override_note` 再动页面。组标题的数字要等于卡片数（自检第 6 项）。
- **行程期间活动区 `#events`（06，`.evt` id `ev-*`，10 张；资讯区顺延为 07；导航加了「活动」）**：10 项都是官方原文证实的日期（光化门灯光秀与圣诞市集 12/11–1/10、灯笼节 12/11–1/31、首尔广场溜冰场 12/18–2/9、天空展望台夜间 12/11–2/9、新世界外墙影片 11/6–1/31、石村湖 10/30–2/28、MMCA 徐道濩展 8/27–2/9、DDP 365 常设、乐天塔圣诞市集 11/19–1/3 只碰得上 1/3），查证原文与来源在 session 的 seoul-events-verified 记录。每张卡 Google `?cid=`＋Naver 导航＋中文介绍＋官网（或报道）按钮，4 张照片（Naver 为主，缺的用 Google 补，逐张看过）。**DDP「首尔之光 DDP 冬季」主秀官方没公布结束日、两处雪橇场（汉江汝矣岛、爱宝）官方至 11/21 没公布本季日期**——只在卡上／区末一句话写事实，不当活动列出；官方公布后再补。首尔广场溜冰场的 Google 状态是 `temporarily_closed`（淡季），快照用 `seasonal_note` 放行（check_status 只认这一种例外）。
- **酒店楼层与 Club Millésime 酒廊（2026-12-10，用户上传三份酒店确认信）**：三间都在 29 楼；Opera／Prestige 两间套房含 Club Millésime 行政酒廊（早餐 07:00–10:00、全天点心 12:00–17:00、下午茶 14:00–16:00、傍晚酒水 17:30–19:30 最晚到 21:30、酒廊办入住退房 07:00–22:00、会议室 1 小时；小孩 17:00 前任何年龄可进、17:00 后限 12 岁以下），Luxury 那间不含；酒廊在几楼确认信没写，页面不写楼层。**房号与确认号只放老板 App（私有），公开手册只写楼层**——自检第 35 项 `check_hotel_club` 守：整页可见文字里不准有 29 开头的 4 位数、52078 开头的 9 位数，酒店一节不准回退 Deluxe。**早餐地点（2026-12-10，Sofitel 官网）**：早餐餐厅 Fait Maison 在 4 楼（周一到周五 06:30–10:30；周末分场次，最晚一场 09:30–10:45，前两场时间没抓到不写）；页面在入住那句后单独一个 `.note green` 写这句，`check_hotel_club` 要求中文「4 楼」＋Fait Maison、英文 Fait Maison＋「4th floor」（对改前的页面红 2 处）；sw `seoul-v58`。
- 离线：`seoul-trip/sw.js`（照 `sg-jkt-trip/sw.js`，scope 只到本文件夹，`VERSION` 目前 `seoul-v57`（2026-12-10），预缓存 index.html＋背景预抓全部照片）。**改了 `index.html` 要把 `VERSION` 加一**（`check-sw-version.py` 已登记）。**照片两个图床都要认**（2026-11-22 补；之前只认 Google，233 张里 213 张 Naver 图在韩国没网时会整片空白）：`IMG_HOSTS` = `lh3.googleusercontent.com`＋`search.pstatic.net`。CI 实测 search.pstatic.net **不给跨域读取**（没有 Access-Control-Allow-Origin），只能存不透明响应：Chrome 每张按 0～14MB 随机计配额（实测 233 张全存≈1.5GB），所以①「给不给跨域」每个图床各记各的（`noCors`，Naver 先填上），Google 仍存正常响应；②跨域那次拿到错误码（503）就照实回、不改走不透明硬存（不然坏图永久缓存）；③预抓先抓每张卡的第 1 张再第 2 张…（`warmOrder`），配额满（QuotaExceeded）就停，不再用漫游流量白下载。无痕模式的照片缓存在内存里、约 1GB 就满（存得下约 137 张 Naver 图）。自检 `tools/check-trip-offline.mjs` 的首尔段（真浏览器正式设定档、配额用 CDP 钉 4GB／600MB），`ci-decide.py` 的 tripoffline 组已登记 `seoul-trip/**`。
- **破图体检与自动补**：每周一 `check-images.yml` 本来就收 `<img>` 不分图床，Naver 图在体检范围里（2026-11-22 CI 实测：原图不在了 search.pstatic.net 回 404，会被判失效；失效有 Naver 图时 issue 里会写「重抓用 fetch-photos.yml 选 source=naver」）。02:00 的 `refresh-photos.py` 跟死图同一个图床重抓：Naver 图用卡上 Naver 按钮的地点编号走 `fetch-photos-naver.mjs`，Google 图照旧走 Google（Namu、G-Plex（已删，2026-12-08，Naver 查无此店）、草莓农场等几张卡当初就是用 Google 图）；被 Naver 验证码挡住的那几家这轮补不了，PR／日志会写，要手动跑 source=naver。
- **照片：每张卡（含酒店、逐日 `.stop`、餐厅、玩乐）恰好 4 张**（2026-11-20 起）。不能按网址顺序取前 4 张：每个地点从 CI 抓图 JSON 的 `urls`（通常 8 张）里，用 `photo-preview.yml` 把缩图拉回来**逐张看**再挑。要剔：360 全景（一整条横幅）、同一张换网址（grass-cs／gps-cs-s 常是同一张）、近似重复、人像、菜单／海报／说明卡、别处（街景、别家、商场外观充数）。alt 写成「名称 照片 N · Name photo N」。`photo-preview` 每次覆盖 `.photos/preview/NN.jpg`，一次最多约 160 个网址（输入框上限约 65k 字符），分批跑、每批跑完先把缩图取走再开下一批；用完 `.photos/preview/` 要删。
- **餐厅规则（2026-11-20 用户）**：定位中上等级；**炸鸡专门店不要**；团里两位不吃牛，每张卡用 chip 标主打肉类（猪／海鲜／混合；含牛的写「也有猪肉」），牛肉专门店不收（Yoonseul 用户去过、有猪肉，保留并标「韩牛为主，也有国产猪」）；不再推荐酒店内餐厅（酒店未定）。要补「菜单里有炸鸡」的正餐店另行通知。
- **任何 RESULT 的 `status` 不是 `open` 的地点都不能进页面**（The Sic-ddang、TANI、Mongjungheon 安国都是 permanently_closed，首尔广场溜冰场 temporarily_closed）。快照在 `tools/lib/seoul-place-status.json`（place_url → status），新增地点要先抓 RESULT 并入快照。
- 查不到营业时间的店（Google 没列：Yoonseul、Mutan、Tawa、大物岛）写「1/3–1/8 的时段…未公布」；`check-trip-hours` 对带日期的「未公布」放行（2026-11-20 改）。
- **只排午餐（2026-11-20 用户原话：「吃饭一般我们都只吃午餐 晚餐不必放 这个你要记得 6人团他们都只吃午餐的」）**：这 6 人团（Tan Chin Hooi 一行）只吃午餐，不排晚餐。逐日只写午餐（`.dayfoot` 或 `.note`），不写晚餐；餐厅区每家 1/3–1/7 至少 3 天有午餐时段（开门 ≤12:30 且午休／打烊 ≥13:30），只开晚上的店不收（2026-11-20 已移除 7 家：南道猪村、月花食堂、Ppasam、Uohana、乙支路 Las Vegas、OSA 汉南、Robata Kami），部分日子（多为 1/3 周日公休）不开的保留并加 chip「1/3（日）午餐不营业」。餐厅区现为 49 家（Jyo Jyo 删后）：烤肉 28／日本料理 22。以后新增餐厅也要过这条。
- **每张卡显示 Google＋Naver 两种评分（用户 2026-11-21 原话：「你把所有景点Google和naver的评论评分都加下去 这样他们看了就不会懵了」）**：酒店、逐日站点、餐厅、玩乐、活动共 58 张地点卡（登机牌除外），在标题（`.orig` 之后、`.desc` 之前；酒店在 `.addr` 之前）下各有一行 `<div class="rate"><span class="cn">…</span><span class="en">…</span></div>`。中文「Google 4.5（64,280 则）· Naver 4.37（40,700 则评论）」，英文「Google 4.5 (64,280) · Naver 4.37 (40,700 reviews)」；Naver 隐藏星级的店（`visitorReviewsScore` 为 null，酒店、Hyundai、许多餐厅都是）写「Naver 未显示星级（N 则评论）」／「Naver rating not shown (N reviews)」；快照写了 `naver_missing_note` 的卡（2026-12-08 起一张都没有；G-Plex 当天先补了 Naver、随后整张删掉，见下）写「Naver 无收录」／「Not listed on Naver」。数字来源是快照 `tools/lib/seoul-place-status.json` 每条新增的 `google_rating／google_reviews／naver_rating／naver_reviews`；旧的 `.desc` 开头「4.4（Google N 条评价）。」已删（只留评分行一处，免得两处数字不一致）。`.ed` 金色小标仍是 Google 评分。**新增地点：快照要补这四个字段，页面写评分行，自检第 12 项逐项对。**
- **老板 App 跟着这本走（2026-11-21 用户：「先把手册跟上次一样上传老板app 行程照手册排 以后有更变再跟着一起动」）**：butler `data/boss-app/trips.json` 的 `trip-seoul-2027-01`（`guideSync:true`）由 `tools/sync-boss-trip.mjs` 用老板 App 的 `parseGuideHtml` 解析本手册产出。**这本手册每次上线后要同步老板 App**：butler-bot 的 workflow「老板 App 跟着手册同步行程」（`boss-guide-sync.yml`）每天金边 08:41／20:41 自动跑、不一样就改写；急的话本地跑 `node tools/sync-boss-trip.mjs --trips ../butler-bot/data/boss-app/trips.json --write`、推 butler main。解析认得的结构（改版时别破坏，破坏了 `check-boss-2` 场景三十九c 会红）：`.bpass` 登机牌＋`.bp-group-label` 里的「1月2日」、`.tl .ev`（`.t` 钟点、`h4`、`.s` 说明进备注——「见下方／见页首／机票卡」那几句会被拿掉）、`.stop` 的第一颗 Google `btn-map`、`.hotel` 的 `.stay`「1月3–8日」与「待确认」字样、D1 的「到酒店」那条（并进酒店条目）。酒店定下来后把 `#hotel` 的「待确认」拿掉，老板 App 的「（待确认 TBC）」就会跟着消失。
- **餐厅筛选加四项（2026-12-04，用户：「全部用已查实的资料，不准手填猜测」）**：`#lunchFilter` 现为 日期／种类／筛选 三行。种类＝全部／韩式烤肉／日本料理（单选，依据卡所在分组）；开关＝当天中午有开、离酒店 1 公里内、**离当天行程近**（按所选日期当天主要地点的直线距离，基准与上限同 `check-seoul-trip.py` 的 `MEAL_REF`：2026-12-05 起五天上限一律直线 12 km（用户：「请你放大距离，有包车不怕」；原 3／5／5／5／3）：1/3 Sofitel Ambassador Seoul、1/4 Everland、1/5 Galaxy Robot Park、1/6 Sports Monster Goyang、1/7 The Hyundai Seoul，基准与上限也写在日期钮 `data-ref-cn/en/km`；五天都有基准，「离当天行程近」默认打开）、**高评分**（Google ≥4.5）、**评论多的排前面**（排序不是筛选，各组内按 Naver 评论数降序重排，关掉恢复原顺序）。每张餐厅卡新增 `data-cat`／`data-trip-km`（"3:0.2,4:25.9,5:6.7,6:24.0,7:16.0" 五天，快照 Naver 坐标 haversine，一位小数）／`data-g`／`data-nrev`；开「离当天行程近」时 JS 在评分行下生成「离今天行程直线约 X 公里」（`.lf-trip`）。**新增餐厅卡要补这四个属性**（`check-seoul-trip` 第 14 项逐项重算，数据不准手填）；MEAL_REF 的基准点若改，日期钮 `data-ref-*` 与每张卡 `data-trip-km` 要一起改。
- **1/4 加两家日料、爱宝日改「双基准」、筛选说明改大白话（2026-12-05，sw `seoul-v36`）**：①用户从 1/4 爱宝周边日料候选里挑 **Yangsando 盆唐亭子店**（`food-yangsando`，鳗鱼饭三吃；Naver 没抓到本店菜单，价位借同品牌光教店、卡上写明「同品牌光教店」，chip 标 verify）与 **Mike 光教 Avenue France 本店**（`food-mike`，日式料理；寿喜烧用牛肉，卡上写清不吃牛可点的是鳗鱼饭三吃／海鲜盖饭／姜烧猪肉套餐），插在日本料理组 Bogil 之后、TAWA 之前（新卡按日期排）；周一都营业，Mike 周一～五午休 15:00–17:00、午休前最后点餐 14:30（周日 15:30–17:00），Yangsando 每天 11:20–21:00 午休 15:00–17:30。「离酒店」车程 25／40 分钟：OSRM 走 CI `fetch-url.yml`（秒数 1067／1744，`seoul-drive-times.json` 的 places 新增两条，minutes＝seconds×1.3 取整 5 分钟）。照片走 `photo-preview.yml` 缩图亲眼挑（店面＋食物、无菜单照）。快照 `seoul-place-status.json` 补两条（`food_group:jp`），所有 `data-*` 由快照算。②**`MEAL_REF` 结构改了**：每天的基准点从单个 title 变成**一组 title 的元组**，`min_km()` 取最近的一个；1/4 ＝ `("Everland", "별마당 도서관 수원 스타필드")`（后者是 `#d2-suwon` 在快照里的 Google 韩文名，坐标取自它）；上限仍 12 公里。第 14 项重算 `data-trip-km` 的 1/4 值时取较近者（所以**全部 51 张卡的 `data-trip-km` 4 号值都重算了**），日期钮 1/4 写 `data-ref-cn="爱宝或 Starfield 水原" data-ref-en="Everland or Starfield Suwon"`（`REF_LABEL`），逐日吃饭栏 `check_meals` 对一组基准点取最小；前端 JS 双基准那天，每张卡的「离今天行程」行改成「离爱宝或 Starfield 水原较近的一处直线约 X 公里」（英文 nearer of … and …），动态说明行加「（哪边近算哪边）」。这一天筛选后剩 Yukpanjang 3.9／Yangsando 11.3／Mike 5.2 三家（Mike 离爱宝 13.4、超过 12，是靠 Starfield 水原进来的）。证明过：改完检查、页面未动时跑红 30 项（29 张 `data-trip-km`＋日期钮）。③1/4 的 12:30 午餐站点与 `.dayfoot`「吃饭」栏补「日本料理」两家（中英），`check_rv1` 点名数 5／3／6／9／9，合计 26 家；D2 提示改成「outside the park」（不再是 just outside，Mike 在水原那边）。④**筛选区说明小字改大白话**（用户问「距离按酒店…计算（直线距离）这句话是什么意思」）：改成「「离酒店 1 公里内」按酒店算；「离当天行程近」按当天要去的地方算（1/4 按爱宝或 Starfield 水原，哪边近算哪边）。两种都是地图上的直线距离，不是开车时间。」中英文字在 `check-seoul-trip.py` 的 `LF_NOTE_CN`／`LF_NOTE_EN`，第 14 项要求页面一字不差；旧说法「距离按酒店」「Distances are measured in a straight line from the hotel」进了第 13 项大白话禁用清单（改前跑红）。这行是静态 HTML，JS 不改写它；JS 动态写的是它下面那条 `.lf-tn`（现在写「按 1/N 要去的地方 …」）。
- **午餐范围放大到 12 公里、拿掉玩乐区乐天世界卡、体感运动改白话（2026-12-05，sw `seoul-v35`）**：①`MEAL_REF` 五天上限全改 12.0，日期钮 `data-ref-km` 同改 12，JS 说明行自动写「直线 12 公里内」；**只写直线，不写车程分钟**（`seoul-drive-times.json` 只算了酒店出发的车程，没有各天基准点出发的数据，写「约 20–30 分钟」没有依据）；每天吃饭栏与 12:30 站点在烤肉后补「日本料理」（1/4 爱宝 12 公里内没有日料，不变）；一天日料超过 6 家时只列最近 6 家并写「其余在日期筛选里选 1/N 就能看到」；`check_rv1` ⑦ 点名数改 5／1／6／9／9＝24。②`fun-lotte` 整张删（组标题「其他室内玩乐」10→9；`check_fun_ratings` 门槛 26→25 张）；快照与车程表里乐天世界那条**不能删**——逐日 `d1-lotte` 站点共用同一个 place_url（车程表 id 已由 fun-lotte 改 d1-lotte）。新自检第 21 项 `check_fun_not_itinerary`：#fun 卡的 Google 链接不准与逐日 .stop 相同，对 99c9d42 跑红 2 项、改完绿。③「体感运动」改「大屏幕运动游戏」（玩乐区导语、Legend 卡类型标签与 chips，英文 screen-based sports games；Legend 说明写「对着大屏幕跑跳、投球玩游戏」），第 13 项大白话清单加 `体感运动`／`Motion sports`；**未动**：fun-strike 卡类型标签的「体感电玩」与 fun-pump 卡 chips 的「体感游戏」，不在这次三处范围内。
- **第二轮验收修补（2026-12-05，分支 seoul-fix14，sw `seoul-v34`）**：①**Jyo Jyo（`food-jyojyo`）整张删**（类型标签「炒面 · 大阪烧」、招牌大阪烧，用户说过大阪烧不要）：卡片、1/7 午餐站点与吃饭栏点名、快照与 `seoul-drive-times.json` 条目、组标题 12→11、筛选初始 50→49；1/7 剩 Bangdon／Smile／Choeseondo 三家烤肉，`check_rv1` 点名数 5／1／3／3／3＝15。**第 17 项漏洞**：以前只扫 `.et`，Jyo Jyo 的 `.et` 是「日式铁板料理」没中；现在连 `<h3>`、`.orig`、`.chips` 一起扫（描述 `.desc` 里的单道菜不扫，Migang 午餐自助／Teien 什锦炸猪排／Dandan 炒面是菜单一项、等用户另行定夺）。②**车程／公里写法统一**（第 13 项扩）：不准「车程只要／仅 N 分钟」，公里一律「直线约」（英文要有 straight line）；Ppyong 卡与另两处英文已改。③**雪橇场**：爱宝卡写「去年（2025 季）12 月 12 日开放，今年的开放日期还没公布」，与页尾一致。④电玩卡：Zzangguri「电玩城里离 Galaxy 最近的一家」、营业 12:00–21:00（营业到 21:00；另有说法到次日 01:00，以 21:00 为准——所以 `ASK_READER` 的「以…为准」正则改成放行「以 数字」开头）；Fun City 高阳「宝可梦街机」「里面还有保龄球道」；Zzanggu 删「周日休」句。⑤南营豚英文删「带孩子 11:30 开门就到」（无依据、与 12:30 午餐冲突）。⑥**大白话**：全页不准出现 rv.1（改「旅行社行程单」）、定食（改套餐）、第三方报价（票务网站报价）、室内放养馆、体感运动乐园、明洞二街、准备中；星鳗＝海鳗／蒲烧＝刷酱烤／白烧＝只撒盐烤／散寿司＝寿司饭上铺海鲜第一次出现就括号注明；爱宝总览改成「设施种类」＋「身高」两句（餐厅／商店／便利设施数量不写、110–120 厘米那档不写），第 19 项对应改了正则。以上全部进了 `check-seoul-trip`（②d 大白话清单、②c 雪橇、②a 车程公里），对 e39471a 跑红、现版绿。
- **快速通道（2026-12-09，用户：「那些快速票的你要写进去哦，已经在安排了，动物的换去 pass 了」；旅行社回复：用在哪几项当天现场选，sw `seoul-v52`）**：①爱宝（1/4）：旅行社把原本 Dream Tour 的动物区优先入场换成游乐设施 **Q-Pass**（Everland App、每人一部手机、App 会先帮大家装好、设施当天现场选）。`#d2-everland-guide` 里原「旅行社已含的优先入场」整段换成 h5「快速通道（Q-Pass）」＋一句；**「优先入场」「Dream Tour」两个说法 D2 全天不再写**（D2 10:00 出发那行也改了；团体合照／冲印照／专人陪同那几句一并拿掉，用户没说还在）；动物区事实搬到「五个园区」的动物乐园那一条（Panda World 10:00–17:00、Tiger Valley 10:00–17:00、Safari World 10:00–16:00＋不到 100 厘米要大人陪、Lost Valley 11:00–16:00、Amazon Express 冬季停开），停运名单、室内段原样。②乐天世界（1/5）：`#d3-lotte` 卡说明里加一行「快速通道：旅行社安排了 Magic Pass，每人可快速搭 5 项设施，5 项设施当天在现场选」，**不写价格、不写哪几项、不写怎么买**。③**Q-Pass 能用在哪几项设施没定，不写、也不写「待确认」**（读者视角规则）。④自检第 33 项 `check_fast_pass`（对改前红 17 处）；第 19 项的 Dream Tour 五项断言拿掉，时间表改读动物乐园那一条；`seoul-everland.json` 的 `dream_tour` 换成 `fast_pass`（官网事实不动）。
- **孩子身高（2026-12-09，用户给的：两个孩子身高约 140 和 158 厘米；并说「小孩子不玩过山车」，sw `seoul-v53`）**：`#d2-everland-guide` 里「适合两个孩子（身高约 140、158 厘米）」一段**按身高讲、不再按年龄讲**（标题与正文不写 10 岁／13 岁／年龄；封面同行人名单里的年龄不动）。内容：①所有设施下限最高 140 厘米，两个都够；Let’s Twist、Double Rock Spin 下限正好 140，写「刚好够」。②过山车不推荐、段里**不写任何过山车设施名**（Rolling X-Train、Dragon Coaster、Racing Coaster、monimo-RUSH 都不出现；泛称「过山车」可以）；总览与五园区那几条是介绍设施、不是推荐，名字照留。③推荐只收 1/4 有开、≤140、不是过山车的：Let’s Twist、Double Rock Spin、Hurricane、Championship Rodeo、Columbus Adventure、Top Jet，加 Space Tour 4D、Lenny’s Magic School、Shooting Ghost、电玩厅；停开的五项不准进。④上限：Robot Car、Boong Boong Car、Ball House（125）两个都超过；**Magic Cookie House 上限 150，140 的孩子还在范围内、只有 158 的超过**（交办稿写「两个都超过」是错的，已照实写）。事实正本 `seoul-everland.json` 的 `kids`（身高、recommended、coasters_excluded、unsure_type）；自检第 ⑲ 项 `check_everland_guide` 的孩子段已改：过山车名单 `COASTERS`、必须写 140／158 与标题、不准再有「N 岁／N-year-old」、刚好等于 140 的要写「刚好够」、上限介于两个身高之间要写成「一个在范围内一个超过」、推荐清单对着 JSON（对改前页面红 18 处）。**页面与官网数据都没写设施类型**的（Hurricane、Championship Rodeo、Columbus Adventure、Top Jet、Let’s Twist、Double Rock Spin、Magic Swing）无法证明不是过山车，前六个照用户点名列入。乐天世界这一段同日晚补上，见下一条。
- **乐天世界孩子段＋1/3／1/6／1/7 推荐玩乐框（2026-12-09 晚，用户：「除了乐园的两天，每天你都给我放推荐的玩乐地点下去」，授权做好就上线，sw `seoul-v54`，自检第 34 项 `check_lotte_fun_picks`）**：
  ①**乐天世界 `#d3-lotte-guide`**（`#d3-lotte` 卡的 links 之后、同爱宝那段的写法与同字标题「适合两个孩子（身高约 140、158 厘米）」）：室内 8 项（4D 射击影院、Wild Tour、Flume Ride、西班牙海盗船、辛巴达历险、Dragon Wild Shooting、荒野无法者 2、法老之怒，各带身高下限）＋户外 Magic Island 5 项（Gyro Drop／Gyro Swing／Gyro Spin／Eos Tower／Arcana Ride，写「比较刺激」）＋一句「冬天遇到雨雪、气温 −5 度以下或风大，户外设施会停开」。事实正本 `tools/lib/seoul-lotte.json`（推荐清单＋三份禁名单）。**数据全是第三方**（itwiki.kr 2026-11-22、carcarinfo 2024、goodinfo 2026-10；官网 adventure.lotteworld.com 被 Imperva 挡、CI 只抓到拦截页），**页面一律不写来源／第三方／请确认**。**取舍规则**：只写两个来源一致、或单一来源没冲突的；来源矛盾的不写（Bumper Car 140 对 125、Eureka、햇님달님、키즈토리아、어린이 범퍼카、매직붕붕카）；过山车不推荐（French Revolution、Comet Express、Stone Express，类型有争议的 Atlantis 也不放）；已关闭的不准写（Bungee Drop、旋转飞椅、Murking 旋转木马、5G Atlantis、Under Sea Kingdom，以 itwiki 年表为准）。**没有写「有身高上限、两个孩子都玩不了」那一段**：交办稿举的 스윙팡팡／쁘띠빵빵 查下来只有 itwiki 一个来源写「140 以上不可」、carcarinfo 没写上限，跟 유레카 同一种状况（已被列为矛盾），所以整段不放；以后找到第二个来源再补。Flume 的下限 itwiki／carcarinfo 都写 110、只有 Klook 摘要写 140，按多数写 110。乐天世界卡 `.desc` 原来的「适合 13 岁以下孩子玩的设施比较多」改成按身高的说法（不再按年龄）。
  ②**推荐玩乐框**：D1／D4／D5 各一个 `.note.amber`，放在午餐站点之后、傍晚超市之前；**框直接挂在 `.db` 下、前后各是一段 `.tl`**（所以午餐＋下午那段 `.tl` 要先收掉、傍晚超市另开一段 `.tl`；塞在 `.tl` 里面不会有时间轴小圆点）。D0／D2／D3／D6 不放（乐园两天不加）。规则：只连手册现有的 `#fun-*` 卡（不新增地点）、3–5 家、电玩城排前面；每家写「离当天行程直线约 X 公里」（自检对着 `seoul-place-status.json` 的 Naver 坐标算，一位小数）＋当天营业时间（对着卡上「营业时间」）；卡上没写当天营业时间的不放（`fun-zzangguri` 只有 1/5，所以 1/3 没放）。锚点：D1 Galaxy；D4 离 Starfield 高阳（SMOB）的两家（Fun City、Zzanggu）、离明洞街的两家（Zzang Games 钟路、NANTA）；D5 The Hyundai Seoul。D1 与旧的「不去采草莓的话」框**合并**成「推荐玩乐（不去采草莓也可以改去这些）」（Ppyong、Legend、光之剧场；旧框里的乐天世界水族馆随之拿掉——水族馆 12-05 被用户否掉过）；D4 旧的「晚上可选」NANTA 框也并进来（NANTA 周三 17:00／20:00 两场，由第 34 项对着卡上场次查）。标题开头必须是「推荐玩乐」：**老板 App 的 `parseGuideHtml` 会读 `.note` 开头的「上午／下午／中午…」来定时段**，推荐框开头不能是这些词。已用老板 App 自己的解析器把改前（origin/main）与改后的页面各解析一次，42 条行程逐字相同，所以推荐框不影响 `.tl .ev` 的排序。
  ③**踩到的旧检查**：第 26 项 `check_d1_berry` 原来要求「不去采草莓的话」框连 ppyong／lumieres／legend／laqua，已改成认合并后的框（依序 ppyong／legend／lumieres）；`check_rv1` 里「D4 无弘大」那条的 `Zzang` 正则太宽，会把钟路 Zzang Games 和 Zzanggu 误判成弘大，已收窄成 `Zzang Games 弘大`／`#fun-zzang(?![a-z])`。第 34 项对改前页面红 5 处、改后绿；另外手动做过 8 种破坏（写进过山车名、已关闭设施、「第三方」、拿掉 158、距离改错、营业时间改错、放进 1/3 没营业时间的 Zzang 九里、D2 多放一个框）都会红。
- **离园时间与午餐午休（2026-12-09 晚，用户：「在园内也不会待那么久，正常 1–2 点就走了，最高 3 点」＋「那个餐厅推荐你也要看一下午休时间」，同一个 PR，sw `seoul-v53`）**：①爱宝（D2）、乐天世界（D3）都改成 **13:00–14:00 离开、最晚 15:00**。D2 时间轴：10:00 出发 → 爱宝 → 「中午」午餐（离园后在附近吃，也可以先在园内吃；只点名 4 家烤肉）→ 「约 13:00–14:00」离开 Everland → Starfield 水原（车程约 35 分钟，**约 15:35 到**＝14:00 离园＋午餐 60 分钟＋35 分钟车程，写在 `seoul-drive-times.json` 的 `arrivals.d2_everland_leave`：`from 14:00、extra_min 60`）→ 傍晚超市。在园约 2–3 小时（交办稿写 3–4 小时，但 11:00 入园＋13–14 点离园＝2–3 小时，按算术写）。午餐时间栏仍写「中午」（check_lunch_slot 只认「中午」；老板 App 的「中午」排序规则要求它夹在景点与钟点条目之间，所以**午餐条放在「离开」条前面**，已用 `sync-boss-trip.mjs` 对页面与 main 各跑一遍，顺序同 main：早餐→出发→爱宝→午餐→离开→超市）。D3：10:00 出发条写「玩到 13:00–14:00 离开，最晚 15:00」，午餐条改「离开乐天世界后在附近吃」。②**午餐点名的店按当天 Naver 营业时间重筛（13:00–16:00 不进午休、最后点餐不早于 15:30）**：D2 6→4（剔 Yangsando 午休 15:00、Mike 午休 15:00，剩 Yukpanjang、Jinjja、Buyeon、Jjipbul 四家烤肉）；D3 5→3（剔 Migang 午休 15:00–16:30、Pyohyeon 午休 14:00–16:00，剩 Hong-Gyojib、Haemok、Bogil；**Bogil 午休 16:00 起，卡上没写最后点餐，按午休起点算刚好够**）；五天合计 27→23。被剔的店卡片留在餐厅区。③`lunch_days_from_hours()` 窗口按日期：1/4、1/5 用 13:00–15:30（开门 ≤13:00、午休起点或收档或最后点餐 ≥15:30），其余日子照旧 12:30–13:00；`legacy=True` 保留旧窗口给 `check_lunch_only`（「午餐不营业」标注是店本身的属性，不能因此把午休 15:00 的店标成不营业）。全部餐厅卡 `data-lunch-days` 重算（18 张变了，1/4、1/5 在筛选里会少几家）。④新检查第 38 项 `check_lunch_window_d2d3`：D2、D3 要写 13:00–14:00 与「最晚 15:00」（中英）、不准留旧的 17:30／6 个半小时、D2 在园 2–3 小时、点名的每家 13:00–16:00 不午休且最后点餐 ≥15:30（对 main 页面红 59 处，其中本项 13 处）；第 ⑦ 项点名数 4／4／3 合计 23。
- **D2 午餐可列有午休的店，但须标「15:00 前点餐」且午休不早于 15:00（2026-12-09 夜，用户要求，sw `seoul-v55`）**：Yangsando、Mike 两家 1/4 午休正好 15:00，放回 D2 午餐站点（名字链接后紧跟「（15:00 前点餐）」／" (order before 15:00)"），两张卡 `data-lunch-days` 加 4。自检：`early_order_ids()` 认标注（中英都要有）；标了的店 `lunch_days_from_hours(early_days=…)` 窗口放宽到 13:00–15:00，`check_lunch_window_d2d3` 对标了的店放行午休起点 ≥15:00、最后点餐 ≥15:00，午休早于 15:00 标了也红；没标的店仍照 13:00–16:00／15:30 严格线。D2 点名 4→6、五天合计 23→25。同次：乐天世界孩子清单撤下西班牙海盗船（2026-11-22 起停运翻新、重开日未公布；`seoul-lotte.json` 新增 `suspended` 并从 recommended 拿掉；自检第 34 项直接写死「海盗船／Pirate Ship 不准出现」），室内清单加 Kong × Godzilla 3 层室内乘坐（110 厘米，监护人同行 100 只存 JSON `guardian_cm`、页面不写；JSON 的 `cn_note／en_note` 接在身高后面，自检按此拼期望文字）。
- 自检 `tools/check-seoul-trip.py`（只管这一本，已进 check-all 与 checks.yml 的 `seoultrip`）：①每个 `.gal` 恰 4 张 `<img>` ②`--changsal` 含右端竖棂层且竖棂／格心层 `round` ③每个 `btn-map` 的 place_url 在状态快照里且是 open（淡季暂停有 `seasonal_note` 放行）④Naver 导航＋中文菜单／介绍按钮与快照一致、页面零 `map.naver.com`、applyLang 会切 locale ⑤只排午餐 ⑥餐厅分组与 Naver 类别一致、组标题数字对 ⑦`#events` 活动区与导航入口齐全 ⑧1/2 出发日 `#day00` 与 D0 chip ⑨D1–D5 每天 10:00 出发 ⑩D1–D5 每天 12:30 午餐站点、饭前先排景点（D1 也一样，不再有「上午休息」例外） ⑪每张登机牌 `.seats` 文字与同卡座位图 `.st.on` 一一对应（改座位两处一起改：2026-11-21 CX417 Tan Chin Hooi 40D、Tan Kuan Ze 40E，CX605 仍 41A／41C）。 ⑫每张地点卡的 Google＋Naver 评分行与快照一致（见下条）。 ⑬（2026-11-22）读者视角＋包车＋分享＋逐日站点地图：不准写 打车／地铁／T-money／交通卡／taxi／subway；不准有叫读者自己查／问／打电话／订位的句式（`ASK_READER` 清单；页首确认框已于 2026-12-04 拿掉，不再放行）；「离酒店」只准「车程约 X 分钟」或「直线约 X 公里」；每张餐厅卡要有 `data-share` 按钮、页面要有 `shareCard`＋`navigator.share`＋剪贴板退路＋「已复制，可贴给导游」，不准 `tel:` 与 `callnote`；每个逐日 `.stop` 要有 Google `btn-map`，写着「逛／stroll」却没链到任何地点卡的备注也要自带地图按钮；活动区每颗 `btn-map web` 要在 `EVENT_WEB_OK`（CI 实测 200 的清单）里。对修改前的 origin/main 跑红 139 项、改完绿。⑭⑮见各自条目（2026-12-05 随 rv.1 改：MEAL_REF 五天、Galaxy 搬到 `#d3-galaxy`、`CAT_GROUP` 加 `정육식당`／`우동,소바`、类别太宽的店可用快照 `group_override_note` 放行）。⑰（2026-12-05，用户：「拉面 拌面 荞麦面 炸猪排这些 不要」）`check_no_cheap_noodles`：餐厅卡类型标签（`.et`）中文不准有 拉面／拌面／荞麦面／炸猪排、英文不准有 ramen／noodles／buckwheat／pork cutlet／tonkatsu／okonomiyaki／Osaka-style pancake，中文还禁「大阪烧」（用户追加「大阪烧也不要」），快照餐厅条目的 `naver_category` 不准含 라멘／라면／돈가스／소바／오코노미야키；对删除前的页面（HEAD）跑红 35 处、删完绿。同日追加「自助烤肉不要」：全页禁 自助烤肉／self-service barbecue／self-serve／self-grill／self BBQ／셀프，快照餐厅条目 naver_category／title 不准含「셀프」。⑱（2026-12-05）`check_drive_times`：每张「离酒店」车程＝`seoul-drive-times.json`、直线 <1 公里才准写直线、机场与逐日各段＝legs（minutes＝seconds×`_meta.factor`）、由车程推出的到达时刻（`_meta.arrivals`）、旧酒店老数字（1 小时 15 分钟等）与没乘系数的老值不准回来、「再多留三成时间」声明只一处且「不含塞车」不准复活。⑲（2026-12-05）`check_everland_guide`：D2 爱宝乐园详细介绍（见上面「D2 爱宝乐园详细介绍」条）的事实全部对着 `tools/lib/seoul-everland.json`。⑯（2026-12-05）`check_rv1`：旅行社名、Sofitel 与三间分房、D1／D3／D4／D5／D6 事实、五天点名 5／1／3／3／3＝15 家、快照无 Westin；对修改前的页面跑红 129 项、改完绿。
- **餐厅卡说明要短（2026-12-06，用户：「新放的那几家餐厅按照旧的说明就好，你新放的几家太长了」，分支 seoul-izk，未上线、sw 还没升）**：`#food` 每张 `.desc` 照旧卡写法——地址（分享按钮读它）、店型一句、招牌两三样加价位、有牛肉的点名「不点即可」、营业时间、离酒店；资料来源的解释（「Naver 上没抓到」「同品牌光教店」）不进说明，借价只写「价位参考同品牌分店」，「顺路」整段也拿掉（距离已在 D2 吃饭栏）。17 张新卡（hongkyo～mike）全部改到中文 ≤220 字（算法：去标签与 `<br>` 后整段，含营业时间与离酒店；旧卡中位约 190、最长 302）。自检第 22 项 `check_food_desc_length`：中文 ≤302、英文 ≤646（＝最长旧卡 food-dandan），对 origin/main 红 3 张（mike／yangsando／bogil），改完绿。mike／bogil 的营业时间为省字删了「午休前最后点餐」「晚间最后点餐」（bogil 的午餐最后点餐 14:30 改写进说明）。上线时 sw 要一起升版本。
- **1/4 再加 5 家（2026-12-06，用户从 1/4（周一）候选里挑，sw `seoul-v37`）**：烤肉 4 家 `food-jjipbulsuji`（짚불태백 용인수지점）／`food-buyeon`（부연고을 성복 본점）／`food-jinjja`（진짜돼지 광교상현점）／`food-jjipbuldongtan`（짚불태백 동탄본점，菜单没有单点白饭、只有炒饭，卡上照实写）接在 Yukpanjang 之后，日料 1 家 `food-aino`（아이노쇼텐，居酒屋）接在 Mike 之后（**同日已拿掉，见下一条**）；组标题 烤肉 30／日本料理 14，筛选初始「56 家符合」。**Aino 卡照实写**：午餐饭类是生海鲜盖饭与牛肉杂炊（不吃牛别点杂炊、海鲜盖饭是生的），南蛮炸鸡等下酒菜在晚上的菜单上、中午能否点**没核实，不写成能点**；1/3（日）15:00 才开门，chip「1/3（日）午餐不营业」，`data-lunch-days="4,5,6,7"`。（卡内不准写「晚市／午市」——第 ⑤、⑬ 项拦，用「晚上的菜单」「午餐饭类」。）说明中文 ≤220 字（用户要求，比第 22 项的 302 更严；Aino 219 字所以省了房号、最后点餐）。生成脚本不进仓库（沿用 session scratchpad 的 `gen5.py` 套路：读候选 JSON → 填卡 → 快照／车程表同步写）。照片 `photo-preview.yml` 缩图逐张看过（店面＋食物、无菜单）；离酒店 OSRM 走 `fetch-url.yml`（秒数 1417／1516／1676／2106／1053 → ×1.3 取整 5 分钟 = 30／35／35／45／25）。**1/4 午餐站点与吃饭栏**：烤肉列 4 家（Yukpanjang、Jinjja、Buyeon、Jjipbul Suji）＋日料 3 家（Yangsando、Mike、Aino），点名 3 → 7、合计 26 → 30（`check_rv1` 的 `want_n[2]`＝7、总数 30）；**东滩店离爱宝直线 12.4 公里、超过 12 公里上限，不点名、也不进 `<a href>`（否则 `check_meals` 判超距），只在文字里提一句；它在默认打开的「离当天行程近」下被隐藏，关掉才显示**。距离分两个基准写：Yukpanjang／Yangsando／Aino 离爱宝，其余离 Starfield 水原。新自检第 23 项 `check_0104_more`：5 张卡俱在且中文 ≤220、Aino 与东滩关键事实、1/4 午餐栏点名，对 HEAD 页面红 11 项、改完绿。
- **1/4 拿掉 Aino Shoten（2026-12-06，sw `seoul-v39`）**：用户：「아이노쇼텐 拿掉，选择太少了」——中午能吃的饭只有生海鲜盖饭与牛肉杂炊，其余是意面和沙拉，对「不吃生、不吃牛、要有饭」的人不够。删了：`food-aino` 整张卡、1/4 午餐站点与吃饭栏里的点名（中英两侧；「园外也有 7 家」→ 6 家，距离基准句改成只剩 Yukpanjang／Yangsando 离爱宝）、组标题 日本料理 14 → 13、筛选初始「56 → 55 家符合」、快照 `seoul-place-status.json` 与 `seoul-drive-times.json` 的条目；`check_rv1` 的 `want_n[2]` 7 → 6、合计 30 → 29；第 23 项 `check_0104_more` 的 Aino 断言改成「页面／快照／车程表里都**不准再有** Aino」（对旧页面红 22 项、改完绿）。**没写成「午餐饭类」自检**：页面上没有完整午餐菜单，机器判不了「饭类是不是只有生食或牛肉」；做成快照里手填的 `lunch_rice_ok` 字段只是把人工判断换个地方存，且现有 13 张日料卡里 Namu／Dandan／Hibari／Saikabo 卡面没写出明确的熟食非牛饭类，字段只能全填 true＝假绿灯。所以靠上面选店标准那句，找日料店时人工看午餐菜单。
- **读者视角清理（2026-12-06，用户：「读者视角看一下，不该出现的别出现」，分支 seoul-reader，sw `seoul-v41`）**：手册是给读者用的，**资料来源、比对痕迹、编辑理由一律不进页面**：「资料来源（…）」整块（爱宝介绍里的 `<div class="src">`）、「来源 Google／Naver 没有列出」、「博客称」、「另有说法」、「价位参考同品牌」、「官网原话／官网目前」（改成直述：「1/4 没有表演时间表」「Amazon Express 冬季停开」）、「只列离得最近的 6 家」「范围放大到 12 公里」（改成一句「更多午餐店见餐厅区」）、K-ETA 卡的「来源：…」括号、汇率月份、天气条何时出预报。卡上 `（Naver）` 标注一并拿掉（评分行的两种评分照旧保留，那是用户要的）。其余：爱宝雪橇场只写「冬季有免费雪橇场 Snow Buster（往年 12 月中开放）」，页尾汝矣岛汉江雪橇场那条删掉；爱宝「适合两个孩子」改成按身高分两档（100–110／120–130 厘米以上，数字沿用页面已有的）；国泰柜台写「J 区或 K 区，到了看航站楼指示牌」；钟路 Zzang「离酒店最近」说法与标签删掉（它车程 20 分钟）；Galaxy 参考价补「周二只有互动体验，价格可能不同」；烤肉组标题去掉「猪肉为主」；紧急电话只留一处（韩文卡区 112／119／1330，实用资讯那行删掉）。**同日追加（用户：「食物多少钱不必放下去」）**：`#food` 35 张餐厅卡说明里的菜价全部删除（Yangsando「价位可能略有不同」也不写）；玩乐门票、Galaxy／SEOULDAL／NANTA 票价、汇率、电玩游戏币价不动。自检：第 13 项 ASK_READER 加禁用清单（对 c842086 红 82 处）、第 24 项 `check_food_no_price`（红 125 处），爱宝介绍的检查改成不要求来源块。
- **有冷面的餐厅在说明里注明（2026-12-06，用户：「你把里面餐厅里有冷面的也写在说明里」，sw `seoul-v42`）**：43 张 `#food` 卡的 Naver 菜单页（`fetch-url.yml` 抓 `m.place.naver.com/restaurant/<id>/menu/list`，mode=html、limit=800000，从日志里按 `"__typename":"PlaceMenuItem"…"name":"…"` 取品项；一次 dispatch 一家、43 个 run 并行约 1.5 分钟）逐家查，**只认品项名含 냉면**（막국수／냉소면／냉쫄면／김치말이국수 不算）。15 家有：hongkyo（蛋丝冷面）／migang／yukpanjang（另有半干明太鱼冷面）／jjipbulsuji（烤肉加冷面套餐）／jjipbuldongtan（荞麦）／smile／mido（午餐套餐含冷面）／daol／yoonseul／sukseongdo（泡菜汤底冷面＋加生鱼片的拌冷面，没有水冷面字样）／jeju／sancheong（葛根）／yuktong／dutum／dookupsam（葛根）。**yangsando 菜单页只有图片、没有文字品项，未查证**（快照 `naengmyeon_note`）。写法：招牌那句之后加「也有冷面（水冷面／拌冷面）」，英文 "It also serves naengmyeon cold noodles (mul / bibim)"，按实际品项增减；不写价钱。快照字段：`naengmyeon`（有冷面的卡，品项名列表）、`naengmyeon_checked`（查过的日期）、`naengmyeon_note`（未查证）。顺手改了两处：sancheong／dutum 原来已写「冷面」，挪成统一句式；**namyeongdon 原写「辣拌冷面」其实是 쫄면（非 냉면），改成「辣拌劲道面」**。自检第 25 项 `check_food_naengmyeon`：有 `naengmyeon` 的卡说明必须写冷面（中「冷面」、英 naengmyeon／cold noodles），品项有 물 才准写「水冷面」／mul、有 비빔／반반 才准写「拌冷面」／bibim；没有的卡说明不准写冷面；每张餐厅卡的快照条目都要有 `naengmyeon_checked` 或 `naengmyeon_note`（**新放餐厅卡要先抓菜单页查冷面，再写进快照**）。对旧页面（快照已带字段、说明还没改）红 53 处，改完绿。
- **第四轮（2026-11-22，用户原话：「我不要里面有什么让他们自己去查证、去做的东西」「每个餐厅旁都有一键分享地点 方便他们决定了我发给导游」「我们都包车了 你就别再写打车 地铁」「明洞街没有地图链接吗」「乐天城圣诞市集 2026 的官网打不开」「建议插头麻烦你画出来」）**：①**读者视角**：全页不写「去查证／去做」——没有官方资料的写现况事实（「熊猫世界冬季是否开放，乐园没有公布」），不写「请自行查」；页首「出发前要确认」框保留（标题与引用它的链接放行），里面写事实（「1/2 晚不在 Westin Josun 的订单内」「柬埔寨护照需另办签证，不适用 K-ETA（依据：韩国驻柬埔寨大使馆公告）」）。②**电话／订位那套整个拿掉**（用户没批准）：餐厅卡不再有「电话」「Naver 订位／拨打」按钮与订位电话说明，「建议订位」chip 与句子删掉（只剩有依据的事实「不接受订位，要排队」）；餐厅卡 `.acts` 现在只有「给店员看：不吃牛」＋「分享 SHARE」。③**分享**：22 张餐厅卡的 `data-share` 按钮调 `shareCard(this)`：`navigator.share`（标题＝店名中英＋韩文原名，文字＝店名＋地址＋Google 精准链接＋Naver 导航链接，标签随页面语言），不支援就复制到剪贴板并弹 `#toast`「已复制，可贴给导游」；地址从该卡 `.desc .cn` 开头的「地址：…。」取，所以**餐厅卡说明必须以「地址：」开头**。景点卡与活动卡没加。④**包车**：全页不写 打车／地铁／T-money／交通卡；「离酒店」只准「车程约 X 分钟」（原打车时间沿用）或「直线约 X 公里」（原步行／地铁卡，用快照 Naver 坐标对酒店算；G-Plex（已删，2026-12-08，Naver 查无此店）无 Naver，用同街 Strike Pang 坐标近似，写整数公里）；资讯区交通改成「全程包车」。⑤**明洞街**：D4 傍晚那条原来只是个 `.note` 没有地图，现在是 `.stop#d4-myeongdong`（Google `?cid=10082373807167163503`「Myeondong Shopping Street」4.3/1,198 则，Naver 地点 18694135「명동거리」4.96/82 则，坐标 37.562948,126.9846769；Naver 是街道类、没有营业状态字段，快照 `naver_status: unknown`＋`naver_note`；Google 链接由 `fetch-url.yml` 请求 `google.com/search?tbm=map&q=…&pb=…`（带首尔坐标）解析出 `0x…:0x…` 再把后半转十进制得到 cid；照片用 Naver 该地点页 `cp_*`（Naver 代表照）4 张，沙盒看不到图、没有逐张亲眼看过）。⑥**插座图**：资讯区「插座」下 `.plug-row` 内联 SVG（C／F／G 的插座正面与插头插脚面，F 型两侧金色接地片），文字写「需要转换插头：G → C／F」＋韩国 220V、60Hz。⑦**活动区外链实测**：10 颗里 8 颗 CI 实测 200 保留；乐天城圣诞市集官网（lotteshopping.com，JS 页、用户反映打不开）改链 2026-11-19 的 consumernews 原文，DDP（`www.ddp.or.kr` https 证书验证失败）改链首尔市 mediahub 报道，按钮都改「报道」。以后新增活动外链先用 `web-lookup.yml` 测，写进 `check-seoul-trip.py` 的 `EVENT_WEB_OK`。
- **删掉逐日「吃饭」栏、1/3 与 1/4 午餐不写 12:30（2026-12-08，sw `seoul-v48`，用户：「吃饭和午餐两个太多余，只留一个就好」「在乐天和 everland 可能孩子会玩得较久，时间估计不会是 12 点半的，你把 12:30 拿走吧」）**：①D1–D5 的 `.dayfoot` 整块删掉（CSS 三条与 `.day .db > .dayfoot` 选择器一并删），午餐只剩时间轴那一条 `.ev`，店名照旧连 `#food-*` 卡，结尾「更多午餐店见餐厅区。」，营业时间／距离不再重写（餐厅卡上有）；原吃饭栏里除吃饭外没有别的内容（NANTA 晚间可选是独立的 `.note.amber`、不在吃饭栏里，没动）。②D1、D2 午餐 `.t` 写 `<span class="cn">中午</span><span class="en">Midday</span>`，说明改成「玩到中午饿了再吃」、不写 12:30／12:30–13:00；D3–D5 仍 12:30（**2026-12-09 起 D1、D2、D3 都写「中午」，只剩 D4、D5 是 12:30**）。D2 说明里园外 6 家去掉距离，只留名字与「日本料理（要多开一段路）」。③自检：第 8 项 `check_meals`、第 16 项 `check_rv1` ⑦ 与 1/4 点名数、`check_lunch_slot` 都改查时间轴午餐站点（`lunch_events()`；D1／D2 `MIDDAY_LUNCH_DAYS` 允许「中午」，D3–D5 要 12:30；不再核对页面上写的「直线约 X 公里」，只核对算出的距离在上限内）；新增第 30 项 `check_no_mealbar_midday`（不准有 dayfoot／「吃饭」「Meals」标签、D1／D2 午餐不准有 12:30），对旧页面跑红 38 处。④**老板 App 解析器**（`boss/index.html` 的 `parseGuideHtml`）：原来「中午」被当成「下午」时段，D2 后面有「约 17:30 离开」钟点条目时，午餐会被「时段排不进去」的逻辑甩到当天最前面。现在「中午／Midday」在上午之后出现时记成上午时段（排在上午站点之后、任何钟点之前）、原话「中午」进备注、后面的卡再进下午；`check-boss-2` 加了一条锁住，`boss-sw.js` 升 v77。
- **每张卡都要有 Naver 按钮与离酒店（2026-12-08，用户：「G-Plex 新村卡片是不是少了 Naver 和介绍？怎么会出现这种情况？距离也没写」，sw `seoul-v49`）**：成因是 2026-11-20 建卡时 Naver 搜不到 G-Plex，只放 Google 按钮、评分行写「Naver 无收录」，快照没 Naver 坐标于是「离酒店」整行也省了；原有检查只查「有 naver_id 的卡」和「有离酒店的卡」，缺的没人点名。修法：重搜 Naver（12 种写法：지플렉스／G플렉스／G-PLEX／지플렉스 신촌／신촌 오락실／게임센터…，列表页 `m.place.naver.com/place/list` 走 `fetch-url.yml`）找不到同名店，但 Google 的加码 8Q98HW5Q+42J（37.5578,126.9375）与地址 31-32 Changcheon-dong 正好对上 Naver 的「대빵오락실 신촌점」（id 2098394713，창천동 31-32／명물길 17，坐标 37.5579004,126.9375343，8 则评论、无星级无营业时间）——同一地址、同一栋，名字不同，卡上 `.orig` 写「지플렉스 게임센터 · 대빵오락실 신촌점」、Naver 评分行写「未显示星级（8 则评论）」、营业时间仍用 Google 的；OSRM 1226.1 秒×1.3＝车程约 25 分钟（写进 `seoul-drive-times.json`）。同时补了活动区 10 张卡与 SEOULDAL 的「离酒店」（数据早就在 JSON 里，卡上漏写；乐天世界塔、石村湖步行可达写直线 0.2／0.6 公里）。自检第 31 项 `check_card_completeness`：每张卡（`.evt`／`.stop`／酒店）要有 Naver 导航＋介绍／菜单按钮和「离酒店」（超市「开回酒店」）；Naver 真查不到的只准靠快照 `naver_missing_note` 放行且评分行写「Naver 无收录」；逐日站点 d2-everland／d2-suwon／d4-smob／d5-hyundai 的距离写在时间轴车程段上，列进 `STOP_LEG_EXEMPT`（对应 JSON legs 段不在就红）。对修改前的 main 跑红 16 处，改完绿，另用手改页面（删 Naver 按钮、删离酒店）各验过会红。
- **G-Plex 新村卡整张已删（2026-12-08，用户：「G-Plex 没有就拿走」，sw `seoul-v50`）**：Naver 搜不到 G-Plex，同一地址（창천동 31-32／명물길 17）上 Naver 只有另一家「대빵오락실 신촌점」，确认不了 G-Plex 还在营业。删了 `fun-gplex` 卡、两份快照（`seoul-place-status.json`／`seoul-drive-times.json`）里它的条目与 `added_gplex` 说明，电玩城组标题 16→15 处。`check-seoul-trip.py` 第 20 项 `check_fun_ratings` 里的 `gone_re` 守着：页面与两份 JSON 出现 G-Plex／fun-gplex／지플렉스／대빵오락실 就红（对删之前的 main 红 24 处，删后绿）；上面那条「第 31 项」里提到的 G-Plex 例子是历史成因，卡本身已不存在。
- **1/3（日）与 1/5（二）行程对调（2026-12-09，老板同意；用户：「3 号睡够了再去，当天轻松一点」，sw `seoul-v51`）**：日期、天气条、D 线路色、`daystrip` 都跟日期走没动，换的是每天的内容。**D1（1/3 周日）**＝00:40 抵达→02:50 到酒店→上午休息早餐→「睡饱后」（时间栏写 `睡饱后／After a good sleep`，不写死 10:00；`check_depart_time` 对 D1 改查这个）出发 Galaxy（`#d1-galaxy`，周日 10:00–21:00；机器人表演只周五六日、1/3 是周日有机会看到，**1 月具体场次没公布**，照实写）→「中午」Galaxy 附近午餐（只点周日有开的 4 家：Jejudon／Jirisan／Haemok／Bogil，Soenamu 与 Saikabo 周日不开所以拿掉）→下午可选草莓（`#d1-berry`，周六日才开，Naver 11:00–17:00／Google 11:00–15:00 并列写，需要预约由导游安排，离 Galaxy 车程 65 分钟）→傍晚超市连 `#mart-myeongil`／`#mart-songpa`；「不想去 Galaxy 的话」备用框拿掉（周日有表演），「不去采草莓的话」备用框留着、改成 1/3 并去掉 `fun-zzangguri`（只查到周二营业时间，周日没依据）：现为 ppyong→lumieres→乐天世界购物中心（legend／laqua）。**D3（1/5 周二）**＝10:00 出发整天乐天世界（`#d3-lotte`，周二 10:00–21:00，Naver 周表日至四 10:00–21:00）→「中午」蚕室午餐（原 D1 那 5 家）→下午 Seoul Sky（`#d3-seoulsky`，周二 10:30–22:00）→傍晚超市连松坡／Hanaro；徽章「乐天世界日」（原「郊外一天」），天气条的 rainplan 跟着内容走（D1 雪天路滑、D3 寒冷备用）。午餐筛选 `MEAL_REF` 变成 `{1:(3,Galaxy…,12), 3:(5,酒店,12)}`，日期钮 `data-ref-*` 与每张餐厅卡 `data-trip-km` 的 3、5 两个值互换（同两个基准点，值直接对调，检查脚本照快照坐标重算过）；`MIDDAY_LUNCH_DAYS=(1,2,3)`；玩乐卡 ppyong／zzangguri／legend／lumieres 的「1/5 顺路／备用」字样改 1/3，Emart 明逸店改「顺路 · 1/3」；`seoul-drive-times.json` 四个站点 id 换名（没有新增 legs：酒店→Galaxy 是 places 里的 10 分钟、Galaxy→草莓是 `galaxy_berry` 65 分钟，本来就有）。圣诞市集卡原本就只写「1/3 最后一天」，没动。**自检**：第 32 项 `check_swap_d1_d3`（骨架顺序、h3 与总览同字、徽章、日期钮基准、旧 id／旧「1/5 顺路」说法不准回来、营业日写对），对 8780f45 的页面跑红、改完绿，7 种人工变异验过会红；`check_d3_berry` 改名 `check_d1_berry`（第 26 项），`check_rv1` ④⑤、`check_precheck_moved` ④、第 8／14／28／30 项相关常量都跟着改。老板 App 不用动，下次自动同步会照手册（实测解析正常、D3「中午」午餐排在乐天世界之后）。

## penang-trip/index.html（约 1500 行；2026-10-05 起**没有总地图**，见下方「总地图」一节）
槟城家庭手册，2026-10-09~17 九天八夜，6 人（老板一家），双语。
2026-08-21 用户重新整理内容后重上传，本页**内容整批换成那一版**、设计沿用娘惹瓷砖那套；
同时按用户要求**拿掉右下角浮动圆钮**（`.fab` ＋ `.sheet` 快速跳转面板，CSS/HTML/JS 全删），
章节跳转只剩顶部吸顶 navstrip。
URL: .../penang-trip/
风格：娘惹瓷砖版面（**配色自 2026-09-30 起改用 v3 的蓝屋靛蓝，变量名不变**——下面的 teal/coral 色值是旧的，现值看 `:root`；
提示条那句改成「深蓝实心按钮开地图、浅蓝底按钮开官网」），`.tiles` 是纯 CSS 菱格纹
（给 `.band` / `.sec-head .rule` / brand 小方块用，无外部资源）。手机优先：正文 16px。
结构（四个区块，编号 01–04，navstrip 四项与之一一对应）：
`header.topbar`(:339) → `nav.navstrip`(:343，4 个 a) → `.cover`(:350，含 `#countdown`
倒数，JS 算) → `.tip`(:366) → `#flights`(01,:375，4 张 `.bpass` ＋ 2 个 `.transit` ＋行李表)
→ `#dining`(02,:462，**12 张** `.rcard`) → `#places`(03,:720，`.pfilter` 筛选:727
＋ 4 个 `.pgroup` ＋ **9 张** `.rcard`) → `#weather`(04,:955) → footer(:979)
→ lightbox(:986) → `<script>`(:994)。
**已删除且不要加回**（2026-08-21 用户明确删的）：`#stay` 住宿区块、`#checklist` 必办事项
区块（连同 `.ck` 打勾 JS、`renderProgress()`、CSS）、`.fab`/`.sheet` 浮动圆钮与其 JS。
卡片统一形态（`.rcard`，餐厅与去处同一套）：`.galwrap`（`.gal` **每张卡 5 张图**，
`.gal-hint` 浮标，`.idx` 序号由 JS 加）→ `.rb`（`h3`+`.star` / `.addr` / `.desc` /
`.chips` / `.acts` 放 `.btn-map`＋`.btn-web`）。
高频操作：
1. **加去处卡片**：塞进对应 `.pgroup`（`data-cat="arcade|culture|outdoor|mall"`）里，
   卡片上写 `data-cat` 与所属组相同即可；漏写也不会坏（JS :1023 会从父 `.pgroup` 补）。
   现况：arcade 6（Neo Akedo／Pado Fantasyland／Tech Dome／2026-09-30 用户指定的 K.B. Fun @ 1st Avenue⭐1.5、East Sound Arcade⭐2.9、Big Monster Ball @ 1st Avenue⭐4.9——前两家低于游艺门槛 3.8，用户亲自指定照加，卡上有「评分偏低/评价很少」chip）、culture 2（极乐寺／升旗山缆车）、
   outdoor 1（The TOP Penang）、mall 3（Gurney／Queensbay／Sunway Carnival）。
2. **一切数字都是 JS 现算，页面里没有写死的计数**：navstrip 徽章 `[data-count]`、
   筛选 chip `[data-catcount]`、组标题 `[data-groupcount]`、卡片序号 `.idx`
   （`numberCards()`，按组从 01 顺延）、`#pcount` 显示条数。**加卡片不要去改任何数字**，
   改了反而错。**空分类的 chip 会自动 `hidden`**（JS 填完 catcount 后判 0 隐藏，
   配 CSS `.pchip[hidden]{display:none}`），所以不会出现「0」的按钮；加新分类要同时
   新增 `.pgroup` 与一颗 `.pchip`（两边 `data-cat` 字符串必须一模一样，用 === 比对）。
牵一发：`applyLang/toggleLang/initLang`(:996-1016，siteLangUser ＋ storage 事件同步)；
`spy()` 靠 navstrip href 与 section id 一致（现在只有 4 个 section，删区块必须同步删导航项）；
lightbox 从 `.gal>img` 的 src/alt 取图，`#lbImg` 的 alt 会跟着换（所以每张图的 alt
写成「名称 照片 N / Name photo N」，别写空 alt）。
天气区块（04,:955起）跟 singapore-trip 共用同一套「前端现抓 open-meteo」机制，但落地方式
不同——singapore 是挂在每天行程卡上的 `.wx[data-wx]`，penang **没有逐日行程列**，改成
`#weather` 区块里 `#wxNote`（状态/倒数提示，JS 现算「距出发还有 N 天」）+ `#wxdaily`
（默认 `hidden`，只有「进入16天预报窗口且抓到数据」才显示，内含 9 张
`.wxd[data-wx="2026-10-0X"]` 逐日卡，横向可滑动）。三态：①整趟在窗口外（现在就是，距10/9
约49天）→ 不发请求，只显示倒数 ＋ 下方 `.wx-grid` 历史气候平均；②进窗口抓到→渲染9卡，
个别天若API没给就用历史平均「常态」垫底（不留空卡）；③API失败→静默退回倒数提示+一句
「暂时取不到实时预报」，`#wxdaily`仍hidden。坐标
`latitude=5.4141&longitude=100.3288&timezone=Asia/Kuala_Lumpur`。改这段必跑
`node tools/check-weather.mjs`（该脚本已扩充为同时验 singapore + penang 两页，先起
`python3 -m http.server 8899`）。
**实时空气质量条**（2026-09-18 加，用户要求「槟城那本也要有 haze 提示」）：`#weather`
标题下第一条 `.airbox`＋`#air`，跟天气**分开抓**、也不受 16 天窗口那套逻辑影响——烟霾
只有实时值没有预报，任何时候打开都抓一次。接口是 open-meteo 的空气质量
（`air-quality-api.open-meteo.com/v1/air-quality?...&current=us_aqi,pm2_5`，跟天气同一家、
免钥匙、允许浏览器直抓；马来西亚官方的 API 指数没有这种接口，所以文案写明是美国 AQI
口径并给了 APIMS 链接）。两条行动线：>100 标 `.warn`（老人小孩少户外）、>150 标 `.bad`
（整团改室内）。这两条线是 check-weather.mjs 里验的，别随手改数字。
2026-09-19 再加**当天那块** `.airplan`（实时读数底下，预设 hidden）：这本没有逐日
行程卡，所以落点是天气区块。只有**行程期间（10/9–10/17）当天**抓到读数才露出来，
≤100 只报数字说照常、`.airact` 收着；>100 摊开「改去哪」；>150 才标红；抓不到数字
也摊开备用。跟新加坡那本同一套行为（用户：「别写死的，只在当天抓完数据写」）。
双语：siteLangUser，新页无旧 key 兜底。PWA：不适用。
已知坑：
- 单行最长约 750 字符（图片外链）；地址等**卡片外壳文字也必须包 cn/en**（如七廊粿條湯的
  「（总店）／(flagship branch)」），否则英文模式下会露出中文。
- 沙盒抓不到 lh3.googleusercontent.com（403），截图自查时图片一律是空框、只显示 alt，属正常。
- 上传原稿里 Tech Dome 地址的 `&` 没转义（`Level 4 & 5`），搬内容时要改成 `&amp;`。
内容决定（勿擅自回退）：
- 外语行话已本地化：唐揚げ→日式炸鸡 / karaage→fried chicken、丼饭→盖饭、
  lor bak→braised pork rolls、Wagyu→和牛、Pizza→披萨、à la carte（中文侧）→单点、
  Amiyaki→网烤 / grilled meat sets。**用户重上传的稿子会把这些改回去，每次搬内容都要重扫一遍。**
- 「笼的传人」是用户 2026-08-21 改的店名（原「龙依北京烤鸭」），Queensbay Mall 描述里也引用了
  这个名字，别改回去。
- 「前2家是你发来的」那句留在 `#places` 的 amber note 里，是用户原稿的话。
- 2026-08-20 那版加过的 11 个电玩城／亲子地点（Games4Life、Timezone、CYC、Penang Bowl、
  Kart Hauz、UFOREA、Jungle Jumpscape、Adventure Zone、Wonderfood、Entopia、Molly Fantasy
  以及壁画街／海滩／ESCAPE／倒立博物馆）**用户 2026-08-21 全部删掉了，不要加回来**。
- 航班区块只有登机牌＋转机条＋行李表，用户重上传时把之前的三条 note（6人名单确认、
  末段座位分开、订位代号 EC966J）都拿掉了，别自己补回去。
- 2026-09-29 起去程／回程 `.bp-group-label` 下各有一条 `.note.amber` 出发时间提示（10/9 07:00 金边家里、10/17 09:00 槟城住处，
  用户原话的解读），复用现有 class，别删。
  **2026-10-01 更新**：这两条 `.note.amber` 已删，改成每段 `.bp-group-label` 下一条静态竖线时间轴 `.ftl`／`.fstop`（照 v3 样式，
  CSS 在 `.track` 之后；4 站：出发去机场→航班→转机→航班，转机站用 `.fstop.fxfer`——**不能叫 `.transit`**，会吃到登机牌转机条的样式；
  航班站链到登机牌卡 `#bp-sq153/#bp-sq8500/#bp-sq133/#bp-sq158`）。时刻是登机牌卡的复写，改航班要两处一起改，
  `tools/check-flight-times.py` 会逐站核对（对不上点名报错）。

### penang-trip/v2.html（2026-09-29 建，新设计版，旧版 index.html 原样保留）
用户要看新设计、不满意可退回旧版，所以**两份并存**：v2 由 index.html 复制后只改外观——植物园配色
（蕨绿 #4a7c59／万寿菊黄 #f9a620／陶土红 #b7472a／奶油底，全定义在 `:root`，旧变量名映射过去）、
杂志封面、航班改竖线时间轴（`.tl > .tl-item`，转机条夹在两站之间）、底部固定四标签导航
（`nav#navstrip.tabbar`：行程→#flights／美食→#dining／景点→#places／实用→#weather；宽屏 >820px 变顶部横条）。
内容与 id/class/data-* 钩子和旧版逐项相同。**index.html 里不加任何回链**，
v2 顶部有「回旧版 / Classic」链到 index.html。
- **原页没有「逐日行程」**，所以时间轴只落在航班区块；别为了凑「每天一条时间轴」去编行程。
- 改内容时**两份都要改**（各自独立，改一份不会同步到另一份）；`tools/check-weather.mjs`
  已对 index.html 与 v2.html 各跑一遍，`tools/lib/trips.py` 也登记了 v2。
- 提示条里「顶部的章节条」在 v2 已改成「导航栏」（手机上导航在底部，原句不再成立）。

### penang-trip/v3.html（2026-09-29 建，第三个设计版；index.html 与 v2.html 原样保留，**不加任何回链**）
以 v2.html 为底本复制，配色换成「蓝屋靛蓝」（乔治市 Cheong Fatt Tze 外墙：主色 #2b5d8f／浅底 #e4edf6／纸底
#f6f3ea／墨色 #1c2733／深色 #1b3f66；万寿菊黄 #f9a620 只做小点缀且配深字；警示仍陶土红 #b7472a。全在 `:root`，
`--fern*` 改名 `--indigo*`，旧变量名照旧映射）。顶部有「旧版 / Classic」→index.html、「上一版 / v2」→v2.html。
内容（11 家餐厅、9 个景点、4 张航班卡、图片与地图链接、原有 id/data-*）与 index.html 逐项相同，只**新增**下面这些。
- **原页没有逐日行程 ⇒ 不编行程**。用真实日期 10/9–10/17 搭 9 天骨架。**数据全在文末 `<script id="days-data">` 的
  `DAYS` 数组**（唯一要手改的地方）：现况 D1（07:00 从金边家里出发去机场，再接去程 SQ153／SIN 转机／SQ8500，取自航班卡＝4 站）与 D9（09:00
  从槟城住处出发去机场，再接回程 SQ133／转机／SQ158＝4 站；两个「出发去机场」是用户原话「9号早上7点金边家里出发 17号早上9点出发」的解读，
  `kind:'stop'`，只写时刻与「去机场」，没编交通方式／路程／地址；今日「距出发」摘要只列 `kind==='flight'` 所以不含它）
  有站；D2–D8 `stops: []`＝自由日，显示天气＋「还没排，去看美食／景点」按钮。**用户给了逐日安排就往对应那天的 `stops`
  填**，格式在数组上方注释里：`{ time:'12:00', card:'Tsukiji Sushi Bar', cn:{d:'…'}, en:{d:'…'} }`——`card` 填页面上某张餐厅/景点卡
  的**英文名**，名称／地址／地图钮／「给司机看」自动从那张卡取，不用重抄；没有 `card` 的站用 `cn:{t,d}`／`en:{t,d}` 纯文本。
  日子可加 `tag:'out'|'ret'`（去程日／回程日标签）与 `open:{cn,en}`（有站但留空档时底下的「挑美食/景点」提示）。日期只写 `date`，
  月/日/星期由程序算。填完不用改别处；有空日就不要为了好看补假行程。
- **8 种版面 ↔ DOM 锚点**：①杂志封面＝`.cover`（沿用 v2）；②时间轴＝面板里 `.dtl > .dstop`（空日 `.dempty`）；③底部四标签＝
  `nav#navstrip.tabbar`（行程→`#trip`，其余同 v2，链接带 `data-go`，JS 滚动**不改 hash**）；④票券＝`#tickets > .tkt[data-day]`
  （右侧大字月/日/星期，程序算）；⑤今日模式＝`#today`（在封面正下方，负边距压在封面上；行程内 `.today-card.in`，行程外 `.pre`
  ＝距出发 N 天＋去程航班摘要，行程后＝已结束；用本机**本地日期字符串**跟行程日期比，不比时间戳）；⑥一页一天＝`#daytabs .dtab`
  ＋`#daypanels .daypanel#day-N`，选中写 URL hash `#d1`–`#d9`（`history.replaceState`，不触发跳动；`hashchange` 也听），
  默认 hash＞今天＞D1；⑦滑卡＝`#dining` 里的 `.viewbar`（列表/滑卡，默认列表）＋`#swipe`（`#swStage` 由 JS 读现有 `.rcard`
  生成，✕`#swSkip`／♥`#swWant`／撤销`#swUndo`／拖动阈值 80px／←→ 键，结束页 `#swEnd` 列想吃的）；⑨给司机看＝JS 给每张有
  `.addr` 的卡在 `.acts` 里注入 `.btn-driver[data-driver-key]`，全屏层 `#drv`（inert 背景、Tab 循环、ESC／点背景关、关闭后焦点还原；
  复制走 `navigator.clipboard`，失败提示长按并选中地址）。**「老板自宅」不加此钮、页面不写任何住宅地址。**
- **每日天气不重写**：面板里 `.daywx[data-dwx=日期]` 由 `syncDayWx()` 从 `#wxdaily .wxd[data-wx]` 复制那一格（不另抓、
  `#wxdaily` 仍是 9 张）；`weather()` 里两处加了 `window.syncDayWx()` 钩子。
- **localStorage key**：`siteLangUser`（语言）、`penangV3Wish`（滑卡「想吃的」，JSON 数组，元素＝餐厅英文名小写）。存取都包 try/catch，
  无存储时退回内存。
- 坑：JS 生成的元素别用 class `today`（它是 `#today` 块的样式，撞名会让标签/票券错位——已踩过，标记类叫 `istoday`）；
  `.airplan/.airact/.airnow` 是 check-weather 用 `querySelector` 取第一个的，别在它们前面再加同名元素。
- 自检：`node tools/check-weather.mjs` 已含 v3；行为测试 `node tools/check-penang-v3.mjs`（156 项：标签/hash/票券/今日两种模式与时区边界/
  滑卡按钮＋拖动＋结束清单＋无存储/司机层开关与复制降级/中英/400px 不横滚与 ≥44px；`SHOT_DIR=…` 顺便截图）。
  已挂进 check-all（`penangv3`）与 checks.yml 的 `penangv3` job，`ci-decide.py` 按 v3.html／该脚本改动触发。
- 三份并存（index／v2／v3），改内容要三份都改；`tools/lib/trips.py`、`tools/ci-decide.py` 的 weather 清单也都登记了 v3。

### penang-trip/v4.html（2026-09-29 建，第四个设计版「当地招牌风」；index／v2／v3 原样保留，**不加任何回链**）
以 v3.html 为底本复制，**功能与 DOM 锚点／id／data-* 钩子一字不动**（票券、今日模式、`#d1–#d9`、滑卡、给司机看、四标签导航、
天气与空气质量条、`DAYS` 数组、siteLangUser、`penangV3Wish` 都同 v3；和 v3 逐项对过：餐厅卡 11、景点卡 9、航班卡 4、图片 101、
地图链接 20、id 49、data-* 48，全部相等），**只换外观**。内容与事实不动、不编行程（D2–D8 仍是自由日空态）；公开仓库无住宅地址、
「老板自宅」不加「给司机看」。三份文字改动仅限：封面标题「槟城之行」→「槟城」、提示条里颜色说法（v3 的「绿色/蓝色按钮」在 v4 已不成立）
与「v3 新增」→「本版功能」、删掉章节 01/02 编号。顶部两个链接：「旧版」→index.html、「上一版 / v3」→v3.html（v2 没链，窄屏放不下）。
- **设计语言**：黑褐漆木 #17110c 底、金 #c9a13a／#d9b24a、朱红 #a4161a／#9e1b1b、乳白搪瓷 #f5efdd、正文乳白 #efe3c2、深字 #20160d。
  **有意的深色单一风格，不做浅色版**（`html`/`body` 背景与全部颜色显式设置，`color-scheme: dark`）。封面＝木牌匾（金色双线外框、超大金色「槟城」、
  两侧红底竖排对联条「九天八夜」「十月出行」）；天数＝红色方形印章（中文数字一～九，英文界面阿拉伯数字，选中态金色描边）；内容卡＝搪瓷招牌
  （乳白底、3px 朱红粗边＋2px 内缩 1px 细线（`::after`）、圆角 7px）；自由日卡（`.dempty`、非飞行日的票券）＝深褐 #2a2016 底灰金 #b9a97f 字；
  章节标题居中、字距拉开（`letter-spacing: .5em`）、两侧金线（`.sec-head::before/::after`），**不用 01/02 编号、不用 emoji 当标记**
  （分组小标题开头的 emoji 包在 `.em` 里 CSS 隐藏；`.tabbar a .ic` 与 `.de-ico`、`.tip .ico` 同样隐藏）；小标签＝红框细字（`.chip`／`.star`／`.sw-type`），
  按钮＝朱红实心（地图）／红框（官网）／金底（给司机看）；底部四标签＝黑漆底金字牌匾条（选中＝朱红底浅金字），宽屏（>820px）变顶部横条。
- **CSS 变量**（全在 `:root`）：`--wood/--wood-2/--wood-3/--wood-4`（漆木、牌匾内底、自由日卡、更黑的顶栏）、`--gold/--gold-b/--gold-l`（金线、金字、朱红底上的浅金字）、
  `--red/--red-2/--red-ink/--red-on-wood`（朱红、对联条、搪瓷上的红字、漆木上的红框）、`--enamel/--enamel-2`、`--text/--ink/--ink-2/--muted/--muted-d/--faint`。
  v3 的旧变量名（`--indigo*`/`--marigold*`/`--terracotta*`/`--cream`/`--paper`/`--card`）都映射到新盘，别删。
  **朱红底上的字一律用 `--gold-l`**（`--gold-b` 放朱红底只有 4.0:1，过不了 4.5）。对比度实算：正文/漆木 14.7、金字/漆木 9.3、深字/搪瓷 15.5、
  次级字/搪瓷 7.4、浅金/朱红 5.9、灰金/深褐 6.9；另用浏览器逐文字节点扫过（列表态/滑卡态/司机层/D1，中英各一遍）全部 ≥4.5，且注入坏色验证过扫描会报。
- **字体**：Google Fonts 的 Noto Serif SC（400/700/900）、Noto Sans SC（400/500/700）、IBM Plex Mono（400/500，**只给数字/航班号/时刻/印章英文数字**），
  `display=swap`，用 `media="print" onload="this.media='all'"` **非阻塞**加载（被墙也不卡首屏）＋`<noscript>` 兜底；`--serif/--sans/--mono` 带完整系统回退栈
  （Songti SC／STSong／Noto Serif CJK SC…；PingFang SC／Hiragino Sans GB／Microsoft YaHei…；ui-monospace／Menlo／Consolas）。
- **竖排对联条（`.strip`）的两个坑，都踩过**：① 竖排文字当 flex 子项时，交叉轴尺寸被算成一个字高，字叠成一团——条内用块级＋`height:100%`＋`text-align:center`，
  **别用 flex 折行**；② 有些字体（沙盒里的文泉驿）没有竖排字高，竖向 advance＝0，`letter-spacing` 也救不了——所以中文每个字包一个 `<i>`（`inline-block`、`height:1.35em`），
  字距与字体无关（英文界面是旋转的拉丁字，没这问题）。条宽 32px（≥30），`.board` 两侧 margin 40px 给条留位；改条上文字前先想清楚长度别超过牌匾高度（约 230px）。
- **印章渲染**（唯一动过的 JS）：`sealNum(n)` 给票券 `.tk-seal`、日标签 `.dtab .seal`、日面板头 `.dp-n.seal` 生成 `<span class="cn">一</span><span class="en">1</span>`。
  票券里 `.tk-l b` 仍是「D1」（自检读它）；日标签的可读名靠 `.sr-only` 的「D1」。
- **自检**：`tools/check-penang-v3.mjs` 现在 v3、v4 各跑一遍（讯息带 `[v3]`/`[v4]`，v3 的 156 项断言一项没减，共 323 项）；v4 另有 11 项（印章数字中英、
  对联条宽≥30／竖排单列／逐字间距不挤压／不出条、body 底色显式、选中标签金边、字体请求全失败时仍有回退栈且不横滚）。`tools/check-weather.mjs` 也含 v4。
  已登记 `tools/lib/trips.py`（2026-10-17）与 `tools/ci-decide.py`（weather、penangv3 两条规则）。降速复现：`CPU_THROTTLE=6`／`20` 都全绿。
- 四份并存（index／v2／v3／v4），改内容要四份都改。

### 总地图（**2026-10-05 已从 index.html 整块移除**，用户原话「那个地图移除掉，等有行程时再放」；以下是移除前的做法，留档供日后放回）
**现况**：index.html 已删 `#map` 区块、navstrip「🗺 地图」、Leaflet `<link>`／`<script>`、地图 CSS、`MAP_COORDS` 与整段地图 JS（约 255 行，没留死代码）。
`penang-trip/coords.json` **保留**（以后有行程再放地图要用）；`tools/check-map-coords.py` 在 index.html 没有 `<section id="map">` 时印
「槟城手册目前未放地图，跳过」并通过，放回地图区块后四项检查自动恢复；`with-map.html` 改成跳转到 `index.html`（仍勿删，旧网址）。
同日「发出前检查」顺手清掉：提示条里指向已不存在的「⚠ 需确认」标注的那句、Tono 描述里的日语行话「烧物」→「烧烤类」。
放回地图的做法：从 git 历史取回（`git log -S'id="map"' -- penang-trip/index.html`，删除前一个 commit 就是完整版）。
并入时去掉了试装页的顶栏「回旧版」链接与其 CSS，其余照搬：navstrip「🗺 地图」、`#map` 区块（在 `#dining` 之前）、
`</head>` 前 Leaflet CSS＋`<style>`、`</body>` 前一段 `<script>`。图钉 24 个（餐厅 12／亲子电玩 6／景点 3／商场 3；岛上 15、大陆 9，都由程序算）。
2026-09-30 用户指定新增餐厅「膳户」＝Google 上的 Sushi Zento Seberang Jaya（⭐4.1/697 则、日本料理、Jalan Todak 6，离 Sunway Carnival 约 300 米，cid 18172314537448883100），放 `#dining` 最后；低于 4.2 照加，卡上标「评分偏低」＋「牛肉品项需到店确认」chip（查不到菜单有无牛肉）。
**同坐标图钉错开**：同一栋商场的店 Google 常给完全相同的坐标（Big Monster Ball 与 Pado Fantasyland 都是 5.413203,100.3313709），
JS 把重复的画图位置挪约 17 米（`p.dlat/p.dlng`，数据坐标不改），否则上面那个会盖住下面那个点不到。
**长期自检** `tools/check-map-coords.py`（静态）：每张带地图链接的卡片在 coords.json 与 `MAP_COORDS` 都有坐标且一致、都在槟城州、
coords.json 无孤儿、有 `#map` 与 OSM 署名；挂在 check-all（`mapcoords`）、checks.yml `mapcoords` job、ci-decide。
`tools/fetch-coords.mjs` 2026-09-30 起多读 `name/rating/reviews/address/category`，输入短链时从最终网址 `!1s0x…:0x…` 换算 cid。
- **坐标来源**：`penang-trip/coords.json`（`[{cid, lat, lng, source, title, reason}]`），由 CI 的
  `.github/workflows/fetch-coords.yml`（workflow_dispatch，输入 `queries`＝cid 或地图链接用 `|` 分隔、`out`＝结果档，
  预设 `penang-trip/coords.json`）跑 `tools/fetch-coords.mjs` 抓：打开 `maps.google.com/?cid=` 地点页，从最终网址读
  `!3d纬度!4d经度`（优先）／`@纬度,经度`／meta，读不到写 null＋原因，**不猜**；结果 commit 回触发分支，空结果不 commit。
  用 MCP `actions_run_trigger` 对工作分支触发，完成后 `git pull` 拿档。2026-09-30 首跑 20/20 都是 `url-3d4d`。
- 页面里的坐标是 **`MAP_COORDS`（`<script>` 开头的 `{cid:{lat,lng}}`）**，由 coords.json 核对后写入：必须在槟城州
  （纬 5.1–5.6、经 100.15–100.6）且岛上/大陆与地址对得上，不合格的不写（页面会列成「坐标待核对，暂不上图」）。
  **加/换卡片时**：跑一次 fetch-coords 拿新 cid 的坐标、核对后补进 `MAP_COORDS`；店名／评分／地址／链接都从卡片 DOM 读，不用重抄。
- 类型：`#dining` 卡＝餐厅；去处 `data-cat` arcade→亲子电玩、culture/outdoor→景点、mall→商场。颜色取现有变量
  （陶土红／万寿菊黄／靛蓝／`--ink-2`）。芯片数量、「岛上 N · 大陆 M」都由坐标现算（岛/陆分界 `ISLAND_MAX_LNG=100.355`）。
- 行为：`scrollWheelZoom:false`，拖动/双指缩放默认关，点「点一下启用地图」遮罩 `#mapGate` 才开（手指滑过不卡页面）；
  弹窗「导航」＝`/maps/dir/?api=1&destination=英文名, 英文地址`（不带 origin、去掉括注），「看卡片」跳 `#card-<cid>`
  （id 由 JS 给卡片补，去处被筛掉时先 `filterPlaces('all')`）。Leaflet 载入失败 → 收起地图框/芯片/署名，显示
  `#mapFallback` 清单（每个地点的 cid 链接）；只有底图瓦片失败 → 地图保留，清单也露出。`.mapbox` 用 `isolation:isolate`
  把 Leaflet 的 z-index 关住，不压吸顶栏。不放「老板自宅」、不申请定位。
- `with-map.html` 仍登记在 `tools/lib/trips.py`（跳转页，保留旧网址）。

## xiamen-trip/index.html（约 830 行）
厦门自由行手册，2026-08-24~27 三晚四天，2 人（HEW/CHERN YANG ＋ TAN/CHIN HOOI），双语。
2026-08-22 新建，**CSS 与 JS 整套复制自 singapore-trip/index.html**（同一套 `.day`／`.stop`／
`.bpass`／`.tl`／lightbox／天气条），改动只有坐标与常态文案。
URL: .../xiamen-trip/
结构：topbar → `nav#daystrip`（FLT/STAY/INFO ＋ D1–D4）→ cover → tip → `#flights`(01，
去程 MF896 金边→厦门、续程 MF8705 厦门→槟城 ＋ 行李表 ＋ 槟城段说明) → `#hotel`(02，安达仕) → `#tips`(03，4 张 `.stop`：包车／上网／天气／入境) → `#itinerary`(04) → `.day#day01`~`#day04`（`data-date="2026-08-24"`…）→ `#eats`(05，晚餐备选三家，**不排进行程**)→ footer。
高频操作：
1. 每天开头一组 `.wxbox`（`.wx[data-wx]` ＋ `.rainplan` cn/en），加一天就配一组。
   坐标 `latitude=24.4798&longitude=118.0894&timezone=Asia/Shanghai`。
   ⚠ `tools/check-weather.mjs` **目前只验 singapore 与 penang 两页，没有涵盖本页**——
   改天气逻辑时要嘛手动用浏览器验，要嘛顺手把本页加进那个脚本。
2. D1–D3 用 `.stop` 卡，**D4 用时间线** `.tl > .ev`（`.ev.hot` 强调、`.ev.fin` 收尾），
   时间线底下接两个方案：A 乌糖（`.stop`）／B 安达仕早餐（`.stop`）。
3. 餐厅（乌糖沙茶面／第稻／闽和南／宴遇／上青本港海鲜／海海人生）与
   南普陀寺、万象城、SM 三个地点是**用户指定**的，地图按钮用用户给的**高德短链**
   （`surl.amap.com/...`）；其余地点用 `https://uri.amap.com/search?keyword=<编码>`。
   **本页不准出现 Google 地图链接**（2026-08-22 用户明确要求全部走高德）。
   **2026-08-23 起再加一条：地图链接一律用用户给的 `surl.amap.com` 短链，
   不准自己拼 `uri.amap.com/search?keyword=`**（用户：「你自己搞的链接有时候会打不开」）。
   页面上 13 个按钮现已全部是用户给的短链（含酒店 `95GGLlQd91o`、高崎T3 `984FvTM139uf`）。
   遇到用户没给链接的新地点：**跟他要**，不要自己生成。
双语：siteLangUser，新页无旧 key 兜底。PWA：不适用。
已知坑：
- 沙盒连不上 lh3.googleusercontent.com 与 google.com（curl 与 `tools/check-images.py` 一律
  URLError，singapore-trip 这种已知好页也一样），**图片有没有失效只能靠 CI**
  （`check-images.yml` 支持 workflow_dispatch，`file` 输入填单一页面）。
- 第稻客家菜馆在 Google 地图上查无照片（换过四组关键字，抓回来的都是别家同名店：
  台湾的稻鄉村、海沧的另一家）。曾用「所在商场 SM 三期」的照片顶替，**用户 2026-08-22
  说「照片不是食物的呢」，已整个拿掉**，卡上只留一段说明请他给图。
  拿到用户的菜色照片前，别再拿商场照或同名店照片填进去。
内容决定（勿擅自回退，均为 2026-08-22 用户第二轮反馈后定案）：
- 乌糖沙茶面的 ⭐4.4 是**大众点评**分数（Google 只有 4.1／48 则），卡片上已标明出处。
- **D2、D3 都是中午 12:00 才出门**（用户：「我们没用那么早出门 估计12点后」）。
  别再把早上的行程加回去。D2 第一站必须是乌糖沙茶面——它 14:30 打烊，是唯一有时限的一站。
- **鼓浪屿与轮渡码头已全部删除**（用户：「那些鼓浪屿码头这些不必」），
  tips 里的船票那条、天气条里「台风停航」的说法也一并改掉了，别加回来。
  封面图因此从鼓浪屿换成白城沙滩／环岛路（行程里真的会去的地方）。
- 酒店是**厦门安达仕（湖滨东路101号）**，就在万象城（99号）隔壁——D3 晚餐闽和南
  在万象城 3 楼，走路即到，这是 D3 把万象城排在最后的原因。
- D4 排同安饭店（金尚店）不是随便选的：它 10:30 开门、离高崎机场 15 分钟，
  是唯一能塞进 14:05 起飞前的一餐；11:45 离席是硬时间。因为跟「12点后出门」冲突，
  卡片下面配了一张「不想早起就跳过、11:15 直接去机场」的 `.backup`。

### 2026-08-22 第三轮反馈（用户口径，勿擅自回退）
- **晚餐一律不排**：「晚餐不必安排 一般我们都跟朋友出去一起」。好食来／闽和南／宴遇
  三张卡从 D2、D3 的行程里拿掉，搬进新的 `#eats`(05)「餐厅清单」当备选；
  D2、D3 的 dayfoot 各留一条「晚餐不排，跟朋友出去」。别再把晚餐塞回逐日行程。
- **全程包车**：tips 的交通那条整条改写成包车（列各段车程），**地铁、打车费、叫车 App 全部删掉**。
- **手机支付那条已删**：用户「有现金」，不要再加回「支付宝绑外卡」那套。
- **南普陀寺不必预约**：用户「我们去很多次了 说是外国人没用微信就行」。tips 的预约卡已删，
  D2 卡片改成「不用预约，外籍旅客现场说一声就能进」，D2 dayfoot 的预约提醒也删了。
  （厦大入校要预约是另一回事，那条保留。）
- **乌糖沙茶面是「第一天必吃」的惯例**（用户原话），所以固定在 D2 第一站；
  用户问「上机前又要去吃需要预留多少」→ 页面 D4 方案 A 写死：从酒店出发算 **1小时30分**
  （酒店→民族路20分＋吃40分＋民族路→T3 25–30分＋缓冲10分），11:30 必须离席。
  方案 B 同安饭店只要 1小时10分（离机场15分钟）。这两个数字是回答用户提问的正本。

### 2026-08-22 第四轮反馈
- **离境日只给两个方案**（用户：「机场出发只给两个选项 乌糖沙茶面或者酒店早餐」）：
  D4 = A 乌糖（1小时30分，11:30 必须离席）／B 安达仕早餐（11:15 出发，11:35 到 T3）。
  **同安饭店已从 D4 移进 `#eats` 餐厅清单**，别再排回离境日。
- **餐厅清单增至六家**：上青本港海鲜（后江埭路，人均¥220，携程4.7/139）、
  海海人生·上青杰哥主理（上青对面，海鲜高定，人均与时间未查到）、好食来、闽和南、宴遇、同安饭店。
- **抓图：高德通道试过了，不通**（用户：「可以去高德还是大众点评上找 不必一定要 Google 吧」）。
  建了 `tools/fetch-photos-amap.mjs` ＋ workflow 的 `source` 输入，两次 CI 试跑结论：
  高德手机版与桌面版页面上都没有照片元素，照片只走 App 端接口；拦截网络回应也只有界面图。
  第一版还因为把 `img.alicdn.com` 放进白名单而**假成功**（回报抓满 5 张，全是 48x48 图标）——
  过滤已收紧。**别再拿这条通道烧 CI**。
- 目前**第稻客家菜馆**与**海海人生**两张卡没有照片，卡上写明请用户从高德／大众点评截图给。
  上青本港海鲜的照片是 Google 抓到的（4.8／5则，照片 8 张可用）。

### 2026-08-23 第五轮反馈（用户列出「移除这些」＋加一个地点，勿擅自回退）
- **加 D2 一站：厦门园林植物园（万石植物园）**，排 15:30，高德短链
  `https://surl.amap.com/5YleOGyNa3s`。查证结果（researcher，2026-08-23）：门票 ¥30／人、
  **现场售票处收现金**（用户没微信，这条是关键）、旺季 06:30–18:00、
  **雨林世界喷雾 14:30–16:30**（所以排 15:30）、观光车单程¥5/通票¥10、
  逛精华约 2 小时、携程 4.6。**能不能刷境外信用卡查不到**，卡上标了 ⚠。
  南普陀→植物园 直线 2 公里、车程 10–15 分钟。
- **删掉的卡（用户点名，别再加回来）**：D2 的「厦门大学·白城沙滩·环岛路」、
  「中山路步行街＋八市」；D3 的「沙坡尾夜逛」；D2/D3 底下的 `🌙 晚餐` dayfoot 两条；
  `#eats` 的**好食来大排档**与**同安饭店**两张卡。
- 连带改掉的（删卡后会自相矛盾的地方，改动理由记着）：D2 标题改「沙茶面·南普陀寺·植物园」、
  D2 rainplan 改成讲植物园露天、D2 路线 dayfoot 改成 酒店→民族路→南普陀→植物园、
  D3 rainplan 拿掉「可选夜逛」、D1 深夜那段不再推好食来、tips 里老城巷子那句拿掉中山路/八市、
  餐厅家数「三家」→「四家」（现存：闽和南／宴遇／上青本港／海海人生）。
- 封面大图仍是白城沙滩那张（当风景图用，不代表行程有排）。

### 2026-08-23 第六轮反馈（勿擅自回退）
- **D3 午餐：第稻客家菜馆 → 临家闽南菜（SM新生活广场店）**（用户：「我之前搞错了」）。
  高德短链 `https://surl.amap.com/8jxU2bk1m0yg`，Google 4.7，照片 4 张（CI 抓到）。
  D3 标题同步改「闽南菜 · SM · 万象城」。查证到的：厦门本地连锁、2004 年创、
  「老厦门宴客食堂」定位、2017 金砖会晤接待、人均约 ¥100（该分店确切数字查不到，
  同品牌 ¥88–125）。**没查到的（卡上已标 ⚠，别当成已知）**：该分店铺号
  （搜到「红宝石馆 5 楼 C500」，另一份资料写 SM 城市广场，互相矛盾）、
  本店营业时间与电话、点评平台评分、有没有英文菜单。
- **用词禁区**（用户点名要换掉的说法，别再写回去）：
  - 不要写「明天中午 12 点才出门，今晚就直接休息、睡饱」这类叫人睡觉的话。
  - 不要用「外籍旅客没有微信的…」「你们没有微信也进得去」这种把客人标成外国人／
    没微信的写法。要讲免预约就直接讲「不用预约、不用买票」「门口买票就好，收现金」。
  - 包车卡标题不要「不用叫车不用地铁」，就写「全程包车」。
- **MH 座位（用户指出写错了，已按电子机票改正）**：MH1145 与 MH762 两段都是
  **HEW/CHERN YANG 01F**、**TAN/CHIN HOOI 01C**（原本写成「两人座位 01F」）。
  MF 段的座位是对的：MF896 41K／41J，MF8705 12A／12C。
  电子机票渲染图在 scratchpad（`*_MF_0.png`／`*_MH_0.png`），要再核对时看那个。

### 2026-08-23 第七轮：文案口吻改「专业一点」（用户明确要求，勿回退）
用户原话：「我是说用词专业一点 什么睡到12点这些」。厦门页已整页过一遍，改掉的类型：
- **不写作息玩笑／揣测客人状态**：「睡饱」「睡到中午」「看你们落地后的精神」
  「前一天玩得晚」全部改成中性说法（「当晚不安排行程」「今天是全程唯一需要早起的一天」）。
- **不写对客人的私人称呼与旁白**：「你们跟朋友出去」「你们走过很多次了」「顺手就吃了」
  「翻这一页就有」「你截图发我，我补上去」——改成陈述句。照片缺失就写
  「本店暂无可用照片：Google 地图未收录，高德照片仅在其 App 内」。
- **不写口语评价**：「最出片」→「最适合拍照」、「像换了个星球」→「与其余部分截然不同」、
  「上得了台面」→「适合宴请」、「户外基本报废」→「户外行程基本无法进行」、
  「最省事」→「最稳妥」。
- 顶部提示的「晚餐都不排（你们跟朋友出去）」整句删除；临家那条 ⚠ 三点提醒整块删除
  （用户点名移除；铺号／时间待确认仍留在 chip 上）。
英文侧同步改（同一句的 cn/en 要一起改，别只改中文）。**这条口吻标准适用于以后所有手册。**

### 2026-08-23 槟城段：不做手册（用户决定）
用户口径：槟城那几天「没啥行程 可能都是在家里休息 有需要我再通知」。
- 厦门页里那条绿色「🇲🇾 接下来的槟城段」note **已整块删除**，D4 时间线那句
  「槟城段行程另出一本」也删了。**别再自动补回去。**
- 已知的槟城段资料（留档用，页面上不放）：9月1日 MH1145 槟城 13:30 → 吉隆坡 14:35，
  转 MH762 吉隆坡 16:30 → 金边 17:25，商务舱，座位 HEW 01F／TAN 01C（两段相同），
  行李 40K。电子机票渲染图在 scratchpad `*_MH_0.png`。
- 目前唯一已知安排是**去医院**，细节未给。用户问要不要直接排进去——已回覆：
  等他给医院名称、日期时间再做，而且做成一页「就诊信息」就够（地址、地图、几点到、
  带什么），不需要整本行程手册。

### 2026-08-23 照片两件事
- **海海人生的照片是用户拍的，直接放进仓库** `xiamen-trip/img/haihai-1~3.jpg`
  （门口招牌／龙虾刺身拼盘／海鲜配饭，已缩到长边 1000px、共约 280KB）。
  这是「图片一律用 Google 链接、不进仓库」那条规则的**例外**：Google 与高德都拿不到，
  用户自己给了照片。以后同样情形照办——**缩图再进仓库**，别放原图。
- **临家的 Google 照片用户说「貌似不对」**。两组关键字（含用户给的完整地址）抓回来
  指向同一个 Google 地点「临家闽南菜 4.7(18)」，照片集也几乎重叠，所以再换关键字没用。
  真正的问题是**沙盒看不到照片内容**（连不上 googleusercontent），只能凭网址交货。
  → 已建 `.github/workflows/photo-preview.yml`：喂它照片网址，它下载缩到 500px
  提交回触发分支，Claude 直接读图确认再决定用哪几张。**以后新地点的照片先过这一关**，
  别再把没看过的图放上页面。用完删掉 `.photos/preview/`。
- 临家地址已按用户给的改正：嘉禾路399号 **SM 二期购物广场黄宝石馆 4 层**
  （先前查到的「新生活广场红宝石 5 楼 C500」是错的）。

### 2026-08-23 临家照片：预览通道第一次实战
用 `photo-preview.yml` 把九张候选缩图拉回来逐张看过，证实用户说的「照片不对」：
Google 上「临家闽南菜」只有一个地点条目，**各分店照片混在一起**——先前卡上四张里
两张是海边独栋店（海景餐厅、气球壁画外观），一张是完全不像餐厅的大堂。
现用的四张（店招霓虹／上菜／大厅／店内）是看过之后挑的，卡上另加一句说明：
照片来自品牌条目、不保证就是 SM 二期这家。
**教训：抓回来的照片没看过就不要上页面。** 预览通道用完记得 `rm -rf .photos`。

### 2026-08-23 营业时间（用户手动提供，已确认，勿再标待查证）
- 临家闽南菜（SM 二期黄宝石 4 层）：**每天 10:00–14:00 · 17:00–21:00**（周一至周日相同）
- 海海人生：**11:00–14:00 · 17:00–21:00**（人均仍未知，卡上保留 ⚠）
大陆餐厅的营业时间在沙盒里查不到（点评/携程/高德全被出口代理挡），**别再花 CI 去试**，
直接问用户最快。

### 2026-08-23 上青／海海人生 的确定数据（用户从高德给的，勿再改成查来的数字）
- 上青本港海鲜：**人均 ¥233**，后江埭路29号-28，地图 `surl.amap.com/5dJPwV0jesL`
- 海海人生·上青杰哥主理：**人均 ¥1050**，后江埭路39-3号，地图 `surl.amap.com/9WYFrD078JF`
  （人均是上青的四五倍，卡上写明「最贵的一家」。两家在同一条街对面。）
两个旧短链（9aL5E7ov7Bg / 9fDXY6m1g76u）已被这两个新的取代。
用户这次的话是「再加一间 上青本港海鲜」，但清单里已经有这家、地址也对得上（跟海海人生
同街对门），所以按**更新既有卡片**处理，没有开重复卡；已在回覆里说明，若真是另一家分店
再补。

### 2026-08-23 临家照片换成用户实拍
`xiamen-trip/img/linjia-1~4.jpg`（SM 店面招牌／姜母鸭配油条／焖饭／汤），Google 那四张
与「照片来自品牌条目」的说明一并删除。至此本页两家没有 Google 照片的店（临家、海海人生）
都改用用户实拍，共 7 张、约 790KB。
另删：D1 抵达卡里「到达层 7 号门排队坐出租车／高德叫车、约 35–45 元」——有包车，用不到
（跟 2026-08-23「包车卡不要写不用叫车不用地铁」同一件事，当时漏了这处）。

### 2026-08-23 精简与三项确定（用户拍板，勿回退）
删掉：
- **所有评分标签**（乌糖 4.4 大众点评／上青 4.7 携程／植物园 4.6 携程／临家 4.7 Google／
  安达仕 4.7）——数字都来自搜索摘要或单一条目，用户认得这几家，评分没价值。
- **宴遇「周三 11:00–14:30 · 17:00–21:30」**（精确到分钟的摘要数据，风险最高）
- **上青「⚠ 旺季建议订位」**（是推的，不是查到的）
- D1 抵达卡的打车说明（见上一节）
改：
- 临家标题改成「临家闽南菜（SM 二期 · 黄宝石 4 层）」，跟地址对齐、现场好找
- **行李每件 23kg 已确定**（用户），⚠ 与「打 95557 确认」都拿掉
- **免签已确定**，「政策会调整、出发前看公告」那句拿掉
- **植物园用户有支付宝**，「刷外卡未确认／建议备足现金」拿掉，改成「收现金也收支付宝」
剩下唯一的 ⚠：安达仕早餐时间与是否含房价（入住时问前台）。

### xiamen-trip/v2.html（2026-09-29 建，新设计版，旧版 index.html 原样保留）
跟槟城 v2 同一套三合一，**两份并存**（改内容要两份都改），配色改「海洋」：深青 #1f7a7a／海沫 #dff0f0／
深海军蓝 #1a2332／奶白底 #f1f7f6，暖珊瑚 #d4573a **只给「需确认」「提醒」类**（`.chip.verify`、`.note.amber/.red`、
下雨的 `.wx.wet`），全定义在 `:root`，旧变量名映射过去；字体全无衬线，圆角 10px。**index.html 不加任何回链**，
v2 顶部「回旧版 / Classic」链到 index.html。行程日已过（9/27），`tools/lib/trips.py` 登记后体检与补图会跳过它。
- **区块顺序跟旧版不同**（为了页面先后＝底部四标签先后）：`#flights`(01，含 `#hotel` 酒店卡) → `#itinerary`(02) →
  `#eats`(03) → `#sights`(04) → `#tips`(05)。底栏 `nav#navstrip.tabbar`：行程→#flights、美食→#eats、景点→#sights、
  实用→#tips；「行程」标签从航班一路亮到逐日行程结束。旧版章节号是 01/03/04/05 缺 02，v2 顺手排成 01–05。
- **逐日时间轴**：每天 `.day` 头是深青横幅，其下 `.tl > .tl-item`（竖线＋圆点＋`.tl-when` 时间）→ 一张白卡 `.stop`。
  **时间从 h4 里拆出来放左侧**（旧版 h4 是「12:30 乌糖沙茶面…」，v2 的 h4 不再带钟点）；D4 的 `.ev` 同理，
  方案 A/B 两张卡仍接在时间线后面。航班两张登机牌也套了 `.tl`（时间＝起飞时刻）。
- **「景点」标签的目标是新加的 `#sights`「景点速览」**：旧版没有独立景点区块（景点散在 D2/D3 的行程里），
  为了四个标签都有落点，加了一个只含 4 条站内跳转的小区块（南普陀寺／植物园／SM／万象城，名称与时刻全取自已有卡片，
  链到那几张 `.stop` 上新加的 `id="stop-*"`）。**它不含任何新事实**；改那几站的名称或时刻时要同步这里。
- **旧版的 bug 顺手补了**：旧版顶部「住宿」chip 指向 `#hotel`，但页面上根本没这个 id（点了没反应）；v2 给酒店卡加了 `id="hotel"`。
- 顶部日期 chip 改成行程区里的 `nav.dayjump`（D1–D4，`data-date` 钩子保留，`markToday()` 改认 `.dayjump a`）。
- 提示条三处措辞随版面改了：「绿色按钮」→「青色按钮」、「最后一节」→「美食标签」（中英各一）。
- 画廊图加了 `loading="lazy" decoding="async"`（封面除外）；灯箱按钮加了 aria-label、灯箱图 alt 由 JS 随图更新；
  补了 `storage` 事件同步语言（旧版没有）。天气逻辑逐字沿用旧版；**`check-weather.mjs` 仍不覆盖厦门**（旧版也没有），
  行程已结束，没有为它扩脚本。


## penang-clinic/index.html（351 行，2026-08-23 建）
槟城 2026-08-28（五）就诊信息卡，双语，**不是行程手册**——用户明确说槟城段不做手册，
只有医院这一件事要落页面（决定见上一节「2026-08-23 槟城段：不做手册」）。
URL: .../penang-clinic/
样式：整段 CSS **从 xiamen-trip/index.html 复制**（同一套 paper/red/serif 系统），
末尾追加本页专用块：`.hero`（无图封面，取代 xiamen 的 `.cover`）、`.place`（地点卡）、
`.btn-tel`（蓝色拨号钮）、`.bring`（带什么清单）。
结构：topbar → `.wrap` → `.hero` → `.tip` → `#plan`(01，一张 `.day` 内含 `.tl` 三个 `.ev`
＋ `.dayfoot`) → `#places`(02，两张 `.place`) → `#bring`(03，五个 `.bring .it` ＋ 一条
`.note.amber`) → footer → `<script>`。
**没有** daystrip / 图片 / lightbox / 天气，所以脚本只有 applyLang/toggleLang/initLang
＋ storage 事件同步（siteLangUser）。别把 navSetup / markToday / galLightbox 抄过来，
页面里没有对应 DOM。
内容事实（2026-08-23 用户给＋网络查证）：
- 第一场 **Lim Skin Specialist Clinic**（Klinik Pakar Kulit Lim），111 Jalan Macalister,
  10400 George Town；电话 +604-226 3767 / +604-226 1355；周五 09:00–17:30。
  用户只给了「Afternoon」，**具体时间未定**，卡上留 `.chip.verify` ＋ 底部 amber 提示，
  拿到时间后改这两处。
- 第二场 **Island Hospital**，308 Macalister Road, 10450 George Town；总机 +604-238 3388，
  急诊 +604-226 8527；约诊 **17:00**（已确认），页面建议 16:45 到。
- 两地同在 Macalister 路，相距约 1.5 公里、车程 5 分钟——时间线里的 16:40 出发是据此推的。
- 用户口径是「两个约诊」（2026-08-23 用 AskUserQuestion 确认过，别再自己合并成一个）。
地图：马来西亚段用 **Google Maps** `search/?api=1&query=` 链接（高德只在厦门段用）。

### 2026-08-24 安达仕酒店卡片：五张图砍到两张
用户回报「安达酒店出现破图一张」。用 `photo-preview.yml` 把卡上五张全拉回来看，结果：
- 第 2 张 `gps-proxy/ALd4DhEhvw_shjbm…` **下载失败**（CI 也拉不到）＝ 用户看到的破图。
- 第 3 张是一栋四层小楼挂「酒店」招牌、第 5 张是带 Trip.com 水印的公寓房间——**都不是安达仕**。
- 保留第 1 张（泳池＋双塔）与第 4 张（塔楼门廊夜景），这两张查证过是本店。
重抓补图失败两次，**没有第三次**：Google 该条目照片池混进了鼓浪屿民宿/古厝（八张里只有
两张是安达仕，且与现有两张重复）；高德 CI 连不上（page.goto 60s 超时）。
结论：**卡上两张就两张，不放没查证过的图**。日后要补图，优先请用户给实拍。
- **1/5 草莓农场换成用户指定的 꽃보다딸기（2026-12-07，用户给 Naver 博客 https://blog.naver.com/flowerberry2015）**：旧的南杨州 Maeum 整张卡与快照条目已删。新农场＝**高阳市一山东区 장대들길 680**（不在南杨州，所以 D3 里的「南杨州」全改成「一山」），Naver id 37842586（`naver_rating` null、319 则评论）、Google 4.2（20 则）、Google 精准链接在快照里。来源：博客首页与公告「2026~2027 꽃보다딸기 체험일정 안내」（m.blog.naver.com/flowerberry2015/223676303330，CI fetch-url 抓）＋fetch-photos naver／google。**⚠️ 1/5 是周二，农场周一至周五休息**（Naver、Google 都写；公告：平日不开放，2 月再决定），只开周六、周日 11:00–17:00（Google 写 11:00–15:00）；预约制（Naver 预约，全部入场者都要）、整点场 11/13/15 点、每场 1 小时；价格 100 克 3,000 韩元、5–8 人档最低 75,000 韩元。卡上老实写「1/5（二）不开放」。车程（OSRM×1.3，JSON `places` 与 `legs.galaxy_berry`）：酒店 55 分钟、Galaxy 65 分钟（页面写「约 65 分钟」，不能写「1 小时 5 分钟」——它是 `stale_unscaled_phrases` 里的旧仁川说法）。中文标题用 Kkotboda Ddalgi 罗马字（check-html 不准 cn 侧出现韩文，韩文只放 `.orig`）。**同日用户加备用方案框**「不去采草莓的话／If you skip the strawberries」（用户：「以我对他们的了解估计是不去的」）：依序 #fun-ppyong（大型电玩城排第一，这家人最爱电玩城）／#fun-zzangguri／#fun-lumieres，另加「回酒店旁乐天世界购物中心逛逛、休息」（连 #fun-legend／#fun-laqua），每处写离 Galaxy 直线距离；自检第 26 项 `check_d3_berry` 守着（对旧页面红 35 项、4 种变异验过）。
- **超市独立成一节 #mart（2026-12-08，用户：「这个团晚餐都在超市买，带回酒店吃」→「换进手册，上线吧。别放在实用资讯，你多一个超市出来，底下的导航页要有超市」，sw `seoul-v45`）**：先前（sw v44）放在 `#info` 末尾的 4 家（世界塔店／百货食品馆／Zettaplex／Godeok，id `mart-worldtower`／`mart-jamsildept`／`mart-zettaplex`／`mart-godeok`）全部删掉。用户两条要求：①**只要独立一栋的大型超市**，不要开在购物中心或百货里的；②买完开回酒店车程 ≤30 分钟。现在 `<section id="mart">`（编号 07，夹在活动 `#events` 与实用资讯之间；实用资讯顺延成 08）里只有 3 张 `.evt` 卡：`mart-songpa`（Lotte Mart 松坡店，主推，约 6 分钟，10:00–23:00，Google 4.0）／`mart-hanaro`（农协 Hanaro Mart 良才店，约 14 分钟，24 小时营业、不公休，Google 4.4）／`mart-myeongil`（Emart 明逸店，1/5 顺路、离 Galaxy 直线约 1.3 公里，约 11 分钟，10:00–23:00）。**不放** Costco 两家、Emart 天户／驿三店、Lotte MAXX、清溪川店（候选清单与独栋证据在研究 JSON，未进仓库）。每张卡：4 张 Naver 照片（外观＋卖场，亲眼看过拼图）、Google＋Naver 评分行、Google＋Naver 导航＋中文介绍三颗按钮、分享；**不写价格、不写「请确认」；1/3 周日那格 Naver 被「12/13 休」占掉、按平日推定，卡上照 10:00–23:00 直写、不加「推定」**。导语两句：「回酒店的路上让司机停一下就好；以下都是独立一栋的大型超市，买完开回酒店都在 30 分钟内。」＋「1/4、1/6、1/7 回程直接去酒店附近的 Lotte Mart 松坡店最方便。」**车程写「开回酒店：车程约 N 分钟」（不用「离酒店」标签）**；N＝OSRM 秒数（272／653／517，CI）×1.3 取**整分钟**（用户指定 6／14／11，不像其余地点取整到 5 分钟），`seoul-drive-times.json` 里这三条带 `"rounding":"minute"`，第 18 项对这类条目按整分钟核对（只准 id 以 `mart-` 开头的用）。快照 `seoul-place-status.json` 三条超市条目带 `standalone:true`＋`standalone_evidence`（Naver 地址的建筑名、外观照、楼层指引，抄自研究 JSON）；Naver 评分／评论数来自 CI `fetch-photos.yml`（source=naver，run 48015706857）。**逐日末尾「傍晚 · 超市买晚餐 → 回酒店」（D1–D5）**连新卡：1/3、1/4、1/6、1/7 ＝「回酒店路上去Lotte Mart 松坡店（约 6 分钟，开到 23:00）；晚一点也可以去 24 小时的 Hanaro 良才店。」（`#mart-songpa`＋`#mart-hanaro`）；1/5 ＝「Galaxy 旁的Emart 明逸店顺路（开回酒店约 11 分钟），或回酒店附近的 Lotte Mart 松坡店。」（`#mart-myeongil`＋`#mart-songpa`）；1/3 原「乐天世界购物中心 B2 直接下楼」已改掉。`.ev` 不是 `.stop`，不需要自己的 Google 按钮；老板 App 解析 `.tl .ev`（「傍晚」认作 evening）；第 5 项「只排午餐」只放行「超市买晚餐／Supermarket for dinner」。**导航**：顶部目录 `#daystrip` 加「超市／Markets」（罗马 VII，资讯改 VIII）；**底部导航 `#botnav` 由 5 项改 6 项：总览／行程／餐厅／玩乐／超市／资讯**，超市用购物车 SVG，`botNav()` 的 `ORDER` 加 `['mart','mart']`（活动区 `events` 仍归「玩乐」）。6 项在 390／360／320 px 宽实测文字不折行（`.bn-l` 加 `white-space:nowrap`，英文标签 11.5→10px、≤359px 再缩，截图 `botnav6.png`），第 14 项改认 6 项并要求 `#mart`。**自检第 28 项 `check_dinner_mart` 重写**：超市在独立的 `#mart`（位置在 #events 之后、#info 之前、编号 07／08、顶部目录 VII／VIII）、实用资讯里不准有 `mart-*`／`dinner-mart`、只准这 3 张卡且各 4 张图、车程 ≤30 且对得上车程表、营业时间（Hanaro 写 24 小时营业，其余 10:00–23:00）、快照里每个超市条目（Naver 类别含 슈퍼／마트）恰 3 条且都有 `standalone:true`＋证据、全页不准出现Lotte Mart 世界塔店／食品馆／Zettaplex／Traders／Costco，#mart 里不准出现天户／驿三／MAXX／清溪川／价格／「请确认」／「推定」、逐日 5 行连到对的卡且文字对。对 main 的页面跑红 3 项（找不到 #mart 即提前返回，另 2 项是底部导航）；把 Hanaro 车程改 35 分钟、拿掉某条 `standalone` 两种变异验过会红。**离线测试配额**：`tools/check-trip-offline.mjs` 首尔配额 900MB（v44 起，原因见 checks.md），超市卡 4→3 张、照片 16→12 张，只会更宽松。
