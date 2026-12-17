# 旅游类页面结构笔记（给 AI 改页面用，不给游客看）

读者：要修改这六个页面的模型。行号会漂移，**以 id/class 锚点为准**。
改完必跑 `python3 tools/check-html.py 文件名.html`（标签平衡 + siteLangUser key 检查）。
背景规则：`skills/bilingual-pages.md`、`skills/media-files.md`、CLAUDE.md 双语/媒体规则。

## 选餐厅的口味规则（2026-12-13 用户定，做任何新手册都照做）

**Savry 同行的旅程，一律照首尔那团的整套选店规则**（原文在下面「seoul-trip」那节的「餐厅」「午餐时间」「只排午餐」条，首尔段落保持原样，别改）。提成通用规则如下：
- **只吃午餐 12:30–13:00，不排晚餐。** 只开晚上的店不收；开门要 ≤12:30、午休／打烊 ≥13:30。
- **中上等级。** Google ≥4.2（电玩城等游艺 ≥3.8）；韩国另以 Naver 为准（见首尔节）。
- **要**：烤肉（以猪肉为主、有人帮烤的正式店）；日料要鳗鱼饭、日式套餐、中午也开的居酒屋、釜饭这类档次。
- **不要**：中餐、炸鸡专门店、韩定食、生鱼片／寿司专门店、omakase、拉面、拌面、荞麦面、炸猪排、大阪烧、自助烤肉。
- **评论数下限（2026-12-13 用户拍板：「就照这个」；2026-12-14 改成一律 100：「评论100以上吧」）**：只看分数会让 2 则评论的 5.0（Genting Palace）排在 3,000 则评论的 4.4 前面。所以：城市、度假区一样，Google **至少 100 则评论**。找店时**先按评论数从多到少挑，再看分数**，别只按距离或关键字排。**用户自己挑的店不受这条限制。** 已有的手册页面不用回头改。候选清单页（`tools/build-shortlist.py`）自动照这条排序、标红。
- **日料店要看午餐菜单**：中午能点的饭类不能只有生食或牛肉。
- **日料店的菜单里一定要有**：炸鸡块、白饭、生鱼片，**还有牛肉饭套餐（给女佣的）**。选店时逐家看菜单确认，缺一样就不收；查不到菜单的标「未查证」。候选 JSON 的 `jp_menu` 栏位与清单页四格见 `tools/build-shortlist.py`。
- **不吃牛的两位是 Chin Hooi 和 Savry**：纯牛肉店不要，菜单要有猪肉／鳗鱼等非牛选项；每张卡用 chip 标主打肉类。
- 只有 Chin Hooi 同行（没有 Savry）时：不吃牛，其他都行，马来西亚地道菜也可以。谁同行不用问用户：`tools/trip-taste.py` 读老板 app 行程的航班乘客自动判（找不到才问）。
- 这是用户本人的口味，不是别的团的；用户另有指示（如「不要清真」）时以用户为准。
- 注意区分：「不要生鱼片／寿司专门店」是指整家店只卖那个；日料店菜单里要**有**生鱼片这一项，两条不冲突。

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
- 自检 `tools/check-seoul-trip.py`（只管这一本，已进 check-all 与 checks.yml 的 `seoultrip`）：①每个 `.gal` 恰 4 张 `<img>` ②`--changsal` 含右端竖棂层且竖棂／格心层 `round` ③每个 `btn-map` 的 place_url 在状态快照里且是 open（淡季暂停有 `seasonal_note` 放行）④Naver 导航＋中文菜单／介绍按钮与快照一致、页面零 `map.naver.com`、applyLang 会切 locale ⑤只排午餐 ⑥餐厅分组与 Naver 类别一致、组标题数字对 ⑦`#events` 活动区与导航入口齐全 ⑧1/2 出发日 `#day00` 与 D0 chip ⑨D1–D5 每天 10:00 出发 ⑩D1–D5 每天 12:30 午餐站点、饭前先排景点（D1 也一样，不再有「上午休息」例外） ⑪每张登机牌 `.seats` 文字与同卡座位图 `.st.on` 一一对应（改座位两处一起改：2026-11-21 CX417 Tan Chin Hooi 40D、Tan Kuan Ze 40E，CX605 仍 41A／41C）。 ⑫每张地点卡的 Google＋Naver 评分行与快照一致（见下条）。 ⑬（2026-11-22）读者视角＋包车＋分享＋逐日站点地图：不准写 打车／地铁／T-money／交通卡／taxi／subway；不准有叫读者自己查／问／打电话／订位的句式（`ASK_READER` 清单；页首确认框已于 2026-12-04 拿掉，不再放行）；「离酒店」只准「车程约 X 分钟」或「直线约 X 公里」；每张餐厅卡要有 `data-share` 按钮、页面要有 `shareCard`＋`navigator.share`＋剪贴板退路＋「已复制，可贴给导游」，不准 `tel:` 与 `callnote`；每个逐日 `.stop` 要有 Google `btn-map`，写着「逛／stroll」却没链到任何地点卡的备注也要自带地图按钮；活动区每颗 `btn-map web` 要在 `EVENT_WEB_OK`（CI 实测 200 的清单）里。对修改前的 origin/main 跑红 139 项、改完绿。⑭⑮见各自条目（2026-12-05 随 rv.1 改：MEAL_REF 五天、Galaxy 搬到 `#d3-galaxy`、`CAT_GROUP` 加 `정육식당`／`우동,소바`、类别太宽的店可用快照 `group_override_note` 放行）。⑰（2026-12-05，用户：「拉面 拌面 荞麦面 炸猪排这些 不要」）`check_no_cheap_noodles`：餐厅卡类型标签（`.et`）中文不准有 拉面／拌面／荞麦面／炸猪排、英文不准有 ramen／noodles／buckwheat／pork cutlet／tonkatsu／okonomiyaki／Osaka-style pancake，中文还禁「大阪烧」（用户追加「大阪烧也不要」），快照餐厅条目的 `naver_category` 不准含 라멘／라면／돈가스／소바／오코노미야키；对删除前的页面（HEAD）跑红 35 处、删完绿。同日追加「自助烤肉不要」：全页禁 自助烤肉／self-service barbecue／self-serve／self-grill／self BBQ／셀프，快照餐厅条目 naver_category／title 不准含「셀프」。⑱（2026-12-05）`check_drive_times`：每张「离酒店」车程＝`seoul-drive-times.json`、直线 <1 公里才准写直线、机场与逐日各段＝legs（minutes＝seconds×`_meta.factor`）、由车程推出的到达时刻（`_meta.arrivals`）、旧酒店老数字（1 小时 15 分钟等）与没乘系数的老值不准回来、「再多留三成时间」声明只一处且「不含塞车」不准复活。⑲（2026-12-05）`check_everland_guide`：D2 爱宝乐园详细介绍（见上面「D2 爱宝乐园详细介绍」条）的事实全部对着 `tools/lib/seoul-everland.json`。⑯（2026-12-05）`check_rv1`：旅行社名、Sofitel 与三间分房、D1／D3／D4／D5／D6 事实、五天点名 5／1／3／3／3＝15 家、快照无 Westin；对修改前的页面跑红 129 项、改完绿。
- **逐轮修改记录**（rv.1、车程、爱宝、电玩卡、1/4 加店、快速通道、孩子身高、离园午休、读者视角清理、G-Plex 删卡、1/3↔1/5 对调等）已搬到 `.claude/notes/seoul-trip-changes.md`。仍然有效、勿回退；改到哪一块就 `grep -n` 那份的关键词读那一条，不必通读。多数已由 `check-seoul-trip.py` 守着。

- **旅行社推荐餐厅专页 `seoul-trip/agency.html`（2026-12-15，用户原话：「做成一个页面给我让老板自己看 我的跟他们的不要混」）**：旅行社 PDF 推荐的 7 家（Samgang、Marusim、Muwol、Hwahongmun Galbi、Aseul Cheongdam、MOWa、Piyangok），**独立页、不混入手册**——这 7 家不准出现在 `index.html` 的餐厅区、筛选、逐日午餐行，手册只在 `#food` 开头放一行入口「旅行社推荐的餐厅（另一页）」。版型与 CSS 整段复制自 `index.html`（卡片 markup 同，只留 Google＋Naver 导航＋中文菜单＋分享按钮，无「不吃牛」出示卡）；顶部「← 回手册」指向 `index.html#food`。每卡 4 张 Naver 照片（店＋食物逐张看过，Muwol 抓到的 31 张里没有店面照）、Google＋Naver 两种评分、营业时间以 Naver 为准、与旅行社时间不同就并列写（Marusim／Aseul 周末无午休、MOWa 周一只列 12/21 且周六日休、Google 另写只开 17:00–22:00）、「适合哪天」写离行程站点的直线公里；不写价钱／来源／订位／请确认。事实正本 `tools/lib/seoul-agency.json`（Naver id、坐标、评分）。`sw.js` 的 `BOOKS` 含它，VERSION `seoul-v59`；`trips.py`、`check-sw-version.py` 已登记。自检：并进 `tools/check-seoul-trip.py` 第 36 项 `check_agency`（`ci-decide.py` 的 seoultrip 组已加 agency.html）。


## genting-kl-trip/index.html（2026-12-13 建；餐厅专页，无景点）
云顶 12/17–18＋吉隆坡 12/19–20，26 家餐厅（云顶 12、吉隆坡 14），只有餐厅（用户：「他们去赌博的」，不做景点）。由 Claude artifact 版搬进仓库，版式沿用首尔那套（CSS 取自 `seoul-trip` 只留用到的规则），主题换 songket 深梅红＋金。
- **用户拍板（2026-12-13）**：不要清真（已删 Jom Makan）；评分／评论少的店**全部保留**——宝香肉骨茶 3.9、大茶店 3.9、客家餐厅 4.0、马来西亚美食街 4.1、阿森鲍鱼（24 则）、Canton Court。这是对 ≥4.2 门槛的**用户明确放行**，别再拿它当违规删。
- 照片：Google，CI `fetch-photos`＋`photo-preview` 逐张看过挑。阿森鲍鱼 3 张（其余是海报／外观存疑），其余 4 张。离线：`genting-kl-trip/sw.js`（照首尔那份，只认 Google 图床；`check-sw-version` 已登记；本地断网测过页面能开，照片缓存沙盒测不了；`check-trip-offline.mjs` 没加这本）。没做航班／酒店／行程。
- 筛选器：城市、菜式、「夜宵」（云顶开到 0 点后：鼎泰丰、乐天皇朝、蒸时代、大福、美滋锅、老上海脆皮烤鱼，共 6 家）、高评分（≥4.5 且评论 ≥100）、评论数排序。
- **Genting Palace 已换成 Seasons**（2026-12-13 用户：「1 替换」）：Seasons 在 Highlands Hotel 大堂层，Google 4.3（56 则），11:00–22:00。落选的同档候选：Samtai YAMCH'A（4.6，门面照有清真标志，用户不要清真）、Grand Imperial（3.6，低于门槛）、Canton-i（已永久关闭）、Oversea（暂停营业）、Lao Di Fang（4.0）。Seasons 是否清真未查证（照片里没看到标志）。
- **2026-12-13 又加 4 家（用户「这些可以 让code加」，另一对话按新评论数规则选出，Chin Hooi 口味）**：老上海脆皮烤鱼（云顶 SkyAvenue，4.9／3,601 则，12:00–次日 01:00）、Hawker Chan（Lalaport BBCC，4.4／2,596）、鼎味轩烧腊（Pudu，4.7／1,443）、Malaysia Food Village by Yong Kee（Four Seasons B1，4.3／816）。照片逐张看过，没见清真标志（用户不要清真），但清真与否没有官方证明，属未查证。
- **新增「03 卡牌店」`#cards`**（2026-12-13 用户要「吉隆坡卖 pokemon 卡的地方、类似的足球卡」）：5 家（TCG Malaysia、KAADOYA、Ace Cards Mid Valley、Impulse Gaming、Cards & Hobbies［八打灵再也，唯一的球星卡店］），卡片不带 `data-city`，餐厅筛选器管不到它；评分 ≥4.2 的才收（除了用户放行的餐厅）。库存、Panini/Topps 品牌、Impulse 是否卖宝可梦卡、Ace Cards 的 Plaza Low Yat 分店都**未查证**；吉隆坡市内没找到专门卖球星卡的店。距离是到柏威年的直线估算。
- **新增「04 商场」`#malls`**（2026-12-13 用户：「再找几家 shopping mall，最新的，只要吉隆坡」「塑料 KLCC 也放下去」）：118 Mall（2026-11-01 开业，4.2／330）、Ombak KLCC（2026-08-21 开业，Google 4.0／804，**低于 4.2 但用户点名要放，属放行**）、The Exchange TRX（4.5／8,134；Apple 首店 2024-06-22 来自 Apple 官网；Seibu 与商场开业日期**未查证**，页面没写）、Suria KLCC（4.6／76,175）。Ombak 里的宝可梦中心＋任天堂快闪开到 12/31，9 月开幕周末要领票排队，12 月入场规则未查证；各商场现在开了多少店未查证。卡片不带 `data-city`。
- **Eonyang 韩式鸡汤面（Ombak KLCC 3 楼，4.8／923 则，11:00–21:30）是用户自己点名要的**（2026-12-13），所以不受「不要韩餐」「评论数」规则限制；餐厅筛选器因此多了「韩式」一项。紫菜包饭等馅料可能含牛肉、清真与否未查证。PUTIEN 莆田（柏威年）手册里本来就有（`food-pt`）。
- **云顶住的酒店改成 Genting Grand**（2026-12-17 用户：「云顶酒店麻烦改成 genting grand」，原来写 Crockfords）：封面标签＋云顶 4 家带数字的距离（蒸时代约 400 米、大福与 Seasons 约 200 米、老上海约 300 米）按 Genting Grand 大堂（Google 地图 The Bakery 的位置）重算，直线估算。

## 已走完的手册（在历史档里，按需查）

下面这些设计决定与踩坑记录已原样搬到 `.claude/notes/archive/travel-pages-history.md`。
**不必先读**；改到哪个功能，就在那份里 `grep -n` 对应标题或函数名，只读那一节。
标着「用户拍板／勿回退／⛔」的仍然有效，改之前要守。

- japan-trip-2026.html（1190 行）
- usj-disney-restaurants.html（823 行）
- restaurant-guide.html（673 行，旧页面，仅保网址不主动维护）
- boss-dinner.html（599 行）
- singapore-trip/index.html（约 1060 行）
- sg-jkt-trip/singapore.html（约 1300 行；2026-10-30 建，同日按用户要求大改）
- sg-jkt-trip/jakarta.html（约 900 行；2026-10-31 建）
- penang-trip/index.html（约 1500 行；2026-10-05 起**没有总地图**，见下方「总地图」一节）
- xiamen-trip/index.html（约 830 行）
- penang-clinic/index.html（351 行，2026-08-23 建）
