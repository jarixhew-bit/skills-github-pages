# 自检清单（正本）

从 CLAUDE.md 铁律 4 搬出来的明细（2026-11-18）：CLAUDE.md 每个 session 都整份载入，
这份清单占了它将近一半却只在「加/改/查某个 check」时才用得上，所以按 maintenance.md
「CLAUDE.md 只放铁律与路由」下沉到这里。原则（建东西必配自检、被用户抓到的错变自检）
仍在 CLAUDE.md 铁律 4；实际有哪些检查以 `ls tools/check-*` 为准，下面的说明可能落后。

总跑器：`python3 tools/check-all.py`（`--list` 看项目、`--only 名字` 单跑、
`--with-network` 连外链体检）。并发下浏览器类偶有超时，单独重跑能过就是偶发。

## 用户定的检查规则（2026-12-13 从 CLAUDE.md 搬来，原意不变）
- **被用户抓到的错一律变成一条自检**（2026-11-02）：修完补一条能抓住它的检查（加进现有 `check-*`；butler-bot
  的 AI 认错加进 `tests/ai-eval.mjs`），确认修之前红、修之后绿；写不成脚本的（纯审美、纯判断）在回复里说明为什么没补。
- **手册照片不要菜单照**（2026-09-19：「图片我要求店＋食物的，不要出现菜单的」）：抓图器取 Google「Food & drink」，
  `photo-filter` 用 OCR 数字（满屏文字＋一排价格＝菜单），命中的排到候选最后而不是删掉。`check-photo-filter`
  只能在 CI 跑（要 tesseract 与 pillow），自己画一张菜单当阳性样本。
- **走完的行程不再体检也不再补图**（2026-09-19：「行程过了的就不用再跑了，只跑还没到的」）：正本是
  `tools/lib/trips.py` 的日期表，新手册建好要加一行（漏登记会被自检点名）。
- **改完 `expense-tracker.html` 跑全部自检**（2026-08-07 踩过：同一文件被两份浏览器自检覆盖）：`check-all.py`
  约 3~4 分钟，默认不跑 `check-images`（CI 每周一跑）与 `check-live`（合并后单独跑）。

## 清单与各项来由（原文照搬，按加入时间流水记录）

现有四十二个，全部挂 CI（2026-12-31 加 `check-log-privacy`：trading-daily 把账户净值与现金印在公开的 Actions 日志里，用 AST 拦 `trading/*.py` 印敏感变量，跟 `check-secrets` 同一个 job；2026-12-06 `check-allocation` 改成比特币累积期规则（目标 75/25；未满一个比特币只在比特币一边低于下限时提醒、超上限不提醒，满一个后不再提醒；比特币数＝IBIT 股数×每股比例，按年费递减；规则只放 `allocation-policy.json`），`check-drawdown` 顺带管补仓价位提醒（IBIT 收盘≤政策价位开 issue，回到以上自动关）——两者都在原脚本内加 `--selftest` 用例，不新增检查文件、计数不变；2026-11-22 首尔手册补进三项浏览器自检——`check-weather.mjs`、`check-flight-live.mjs`、`check-trip-offline.mjs` 原本只验新加坡／雅加达，`ci-decide.py` 的 weather／tripoffline／flightlive 组也登记了 `seoul-trip/`；离线那项抓到真问题：sw.js 只认 Google 图床，首尔 213 张 Naver 照片在韩国没网会整片空白；同日 `check-refresh-photos.py` 加首尔版型与 Naver 补图、`check-images.py` 失效清单有 Naver 图时提示 source=naver；2026-11-10 加 `check-home.mjs`：总入口首页的倒数天数用固定假日期对手算答案、每个链接的文件都在、行程最后一天与 `trips.py` 一致、还没走完的手册都上了首页；2026-11-08 加 `check-trip-hours`：雅加达手册五家店写「营业时间请订位时确认」等于没查，被用户抓到；2026-11-05 加 `check-flight-live`：新加坡／雅加达机票卡与老板 App 航班项的实时状态框，浏览器故意设成洛杉矶时区，验时刻按出发机场当地显示、没网退缓存、没缓存整框隐藏；同日加 `check-photo-dupes`：同一张卡里不准有重复照片——Jewel 卡 1、2 号网址不同却是同一张图，被用户看出来，所以要下载比感知哈希、只能在 CI 跑；同日加 `check-map-links`：还没走完的手册不准用 Google 地图搜索链接／短链，一律用地点页——搜索链接会落到停车场、私人飞机点；2026-11-04 加 `check-trip-offline`：新加坡／雅加达手册的离线缓存，断网后两本都要打得开；2026-11-03 退订删掉每日 Telegram 新闻摘要，连带删掉只服务它的 `check-morning-positions`——每日新闻对 80/20 二十年持有不可操作，用户原话「其实这个我也没啥看」，而且它挂了两次都没人发现；改由 butler-bot 的管线看门狗负责「停更就推你」；2026-10-30 加 `check-flight-probe`：查航班工具 `flight-probe.yml` 的解析器，fixture 是真实 Google Flights 页面文字，验航班号切分与跨时区全程；该 workflow 每周三实跑一次，抓不到就开 issue；2026-10-29 `check-allocation` 同脚本再管美国资产遗产税提醒（≥$5万，保守：非白名单代码与现金都算，不新增检查文件）；同日加 `check-drawdown`：VOO 大跌开枪提醒（≥20% 一级、≥30% 二级、<15% 才解除，上一状态取自「有没有开着的同名 issue」不提交状态文件），由 `drawdown-check.yml` 周一至五 UTC 22:30 实跑，`--selftest` 手算阈值／滞后／窗口／文案无持仓数字；同日 `check-allocation` 改成标普一边 = VOO+CSPX+VUAA 合计；2026-10-29 加 `check-allocation`：VOO/IBIT 占比偏离政策的纯函数＋`--selftest`，由 `allocation-check.yml` 每月 1、15 号实跑；2026-10-26 加 `check-flex-stale`，并把一直漏在 `check-all.py` 外面的 `check-decision-log` 收进去；2026-10-07 加 `check-board`；2026-09-30 同日再加 `check-fitness`；按 `tools/check-*` 实数重数：原写二十四个已与实际脱节，成对的 boss/boss-2、gamebot/gamebot-logic 各算一个、`check-all` 是总跑器不算；同日加了 `check-map-coords`）：
静态类 `check-html` / `check-secrets` / `check-rules` / `check-rule-homes`（查同一条规则
有没有被复述进第二个档案）/ `check-images`（每周一外链体检；`<img>` 不分图床，首尔的 Naver 图也在内——原图不在了 search.pstatic.net 回 404；失效清单有 Naver 图时提示重抓用 source=naver）/ `check-ai-note` /
`check-pwa-scopes` / `check-workflows` / `check-ci-notify` /
`check-generated`（查「生成又提交进仓库」的产物有没有跟源文件脱节）/
`check-map-links`（查还没走完的手册有没有 `google.com/maps/search`／`maps.app.goo.gl`，只认地点页；真找不到地点页的进脚本里的白名单、附原因）/
`check-seoul-trip`（2026-11-20，只管首尔手册：每张地点卡恰好 4 张照片；窗棂纹带 `--changsal` 含右端竖棂层且用 `round`；每个地图链接的地点状态快照 `tools/lib/seoul-place-status.json` 必须是 open——永久／暂时停业或没核对过的都红；三条都是用户抓到的错，修前用旧版页面验过会红；2026-11-21 起另管：Naver 导航＋中文菜单／介绍按钮（页面零 `map.naver.com`、did／坐标对快照、切英文换 locale）、餐厅分组对 Naver 类别、限时活动区已于 2026-12-21 移除（反向检查）＋玩乐区宝可梦卡组 8 家（第 37 项），均已用旧页面／人工变异验证会红；2026-11-21 第 12 项：每张地点卡 Google＋Naver 评分行对快照 `google_*／naver_*`，无 Naver 的写「Naver 无收录」，并守 JUMP／VR Zone／果川三卡与 1/4 休标注，用旧页面验过 58 处红、改一个 Naver 数字验过会红）；2026-11-22 第 13 项：全页不叫读者自己查／问／订位（`ASK_READER`）、不写打车地铁 T-money（离酒店只准车程或直线公里）、22 张餐厅卡都有分享按钮与 `shareCard`、每个逐日站点有 Google 地图按钮（D4 明洞街曾漏）、活动区外链都在 CI 实测清单 `EVENT_WEB_OK`；对旧 origin/main 跑红 139 项/（2026-12-05 追加：第 17 项禁「自助烤肉」；第 18 项 `check_drive_times`——每张「离酒店」车程＝`tools/lib/seoul-drive-times.json`（OSRM 驾车时间）、直线 <1 公里才准写直线、机场与逐日各段＝legs、旧酒店老数字不准回来、「不含塞车」只写一处；对旧页面跑红、11 种人工变异验过会红） 第 36 项（2026-12-23 改）`check_agency`：旅行社推荐 7 家都在 `index.html` 餐厅区（鳗鱼两家日本料理组、其余韩式烤肉组）、标题上方有「旅行社推荐／Agency pick」标签、Google id／Naver did 指对店、只有这 7 家能带标签与快照 `agency_pick`、餐厅区开头有说明且页面不链 `agency.html`、`agency.html` 是跳到 `index.html#food` 的跳转页、sw 预缓存含它（取代 2026-12-15 的「不准混入」；对改前页面红 45 处、改完绿）。`agency_card_ids` 让这 7 张豁免第 17 项（拉面／荞麦类字样，Piyangok 写 cold noodles）；第 18 项在车程表还没有它们时改查直线公里，补进车程表后照常查车程。 第 22 项（2026-12-06）：#food 每张餐厅卡 .desc 中文 ≤302 字、英文 ≤646 字（＝最长旧卡），防新卡写成长篇；对 origin/main 红 3 张。 第 23 项（2026-12-06）`check_0104_more`：1/4 加的 5 张卡（4 烤肉＋Aino Shoten）俱在、中文 ≤220 字、Aino 照实写（生海鲜盖饭、牛肉杂炊含牛肉、南蛮炸鸡在晚上的菜单上且中午没核实、1/3 午餐不营业）、东滩店写「没有单点白饭」、1/4 午餐栏点名烤肉 4＋日料 3 而东滩（12.4 公里）不点名；对改前页面红 11 项。 第 13 项禁用清单加料（2026-12-06 读者视角清理）：「资料来源（」「来源 Google／Naver」「Naver 没有列出」「博客称」「另有说法」「价位参考同品牌」「官网原话／目前」「沿用原安排」「只列离得最近」「范围放大到」「有资料称」＋英文对应，爱宝介绍不准有 `<div class="src">`；对 c842086 红 82 处。第 24 项（2026-12-06）`check_food_no_price`：#food 每张卡 .desc 不准有 韩元／원／KRW／₩／人均／价位（用户：「食物多少钱不必放下去」；玩乐票价、汇率不管），对 c842086 红 125 处。 第 28 项（2026-12-08）`check_dinner_mart`：实用资讯有「晚餐超市」一条、4 张超市卡俱全，开回酒店车程 ≤30 分钟且对得上 `seoul-drive-times.json`，全页不准出现水原 Traders；超市不适用 Google ≥4.2 门槛（用户同意），只设保底 4.0；对改前页面红 7 项。（2026-12-22：超市改为 4 家，加用户选入的 Emart 千户店 `mart-cheonho`，评分低于 4.0 只凭快照 `rating_exception` 放行，1/3 超市行要连到它；对改前页面红 5 项。） 第 28 项同时守「D1–D5 每天时间轴最后一个 .ev 是『傍晚 · 超市买晚餐 → 回酒店』并连到对应超市卡」（对改前页面红 5 项）；第 5 项「只排午餐」只放行「超市买晚餐／Supermarket for dinner」这一种写法（用户 2026-12-08：「他们晚餐都会去超市买」），其余晚餐字样照拦。（2026-12-08 补：第 14 项底部导航改 6 项含 `#mart`；第 18 项认超市条目的整分钟车程；第 28 项 `check_dinner_mart` 重写为「超市独立成节、只准 3 家独栋大型超市、快照每个超市条目要有 `standalone:true`＋证据」，对 main 红。） 第 29 项（2026-12-08）`check_brand_signage`：全页（含 alt）不准出现音译品牌「乐天玛特／易买得／喜互惠／乐购」与单写「新世界百货」（要写 Lotte Mart／Emart／新世界百货（Shinsegae）；用户：乐天玛特读起来别扭，要现场招牌写法），对 main 红 26 处。地名（乐天世界、爱宝乐园、明洞、汝矣岛等）不在检查范围。 第 31 项（2026-12-08）`check_card_completeness`：每张地点卡（`.evt`／`.stop`／酒店）要有 Naver 导航＋介绍／菜单按钮与「离酒店」一行（超市「开回酒店」），Naver 真查不到的只准靠快照 `naver_missing_note` 放行；用户抓到 G-Plex 卡少 Naver 与距离，对 main 红 16 处。（G-Plex 卡随后 2026-12-08 整张删除：Naver 查无此店；第 20 项 `gone_re` 守着不准回来。）逐日站点距离写在时间轴车程段上的 4 张列在 `STOP_LEG_EXEMPT`。 第 39 项（2026-12-22）`check_agency_1218`：旅行社 12-18 版——1/3 无草莓、1/5 午餐后明洞＋Seoul Sky「晚上·可选」且不写门票已含、1/6 下午采草莓（500 克＝1 盒，`check_d4_berry`，原 `check_d1_berry`；农场周三定休是用户同意的例外，等旅行社回覆店名）且无明洞／CardGem、1/7 气球看天气、Opera 两张加床、中文导游＋Sprinter、seoul-trip/ 不准有导游姓名与手机号；对改前页面红 62 处。第 16、26、28、32、34 项同步改过。 第 40 项（2026-12-22）`check_d4_lunch`：1/6 午餐不准点名市区 6 家日料、要点名往草莓园方向的 4 家、食事周三两种时间并列；第 26 项同日改为守新草莓农场 아라딸기 체험농장、旧农场在页面／快照／车程表都不准出现（连同第 40 项对改前页面红 109 行、改完绿）。
`check-naver-parse`（2026-11-20，Naver 抓取器 `fetch-photos-naver.mjs` 的解析：place id、营业时间（정기휴무、缺列的那天要标出来）、休무≠歇业、照片排除 메뉴 分类／菜单板照／博客图、菜单前 20 项；fixture 是 CI 实抓的真实店家首页瘦身版加手写边界，放 `tools/fixtures/naver/`。首轮实跑六家全被误判成验证码——正常页面也引用 ncpt 脚本——这条也收进去了）/
`check-trip-hours`（还没走完的手册不准把查营业时间推给读者——「营业时间请…确认」「请出发前在 Google 地图上确认」这类中英写法都拦；每张餐厅卡要写出那几天的日期＋确切时刻；查营业时间走 `fetch-photos.yml`，RESULT 带 `hours`；2026-11-09 起也拦制作者交代工作的口吻，如「逐家查好的」「were looked up」——用户：「要写成读者看的角度」）/
`check-photo-dupes`（还没走完的手册，同一张卡任两张图的 dHash 距离 ≤6 就算重复；另有第二级「近似」——同一处、几乎同一个站位各拍一张，dHash 抓不到（乐城 1、2 号距离 23，用户第二次自己看出），改用 ORB 特征点对得上 ≥25 个就报红；被 Google 挡时整轮罢工不报红；PR 改到手册时跑，check-images.yml 每周一再扫一次）/
`check-map-coords`（查槟城手册总地图：每张带地图链接的卡片都有坐标、都在槟城州、`coords.json` 没孤儿、地图区块与 OSM 署名还在——卡片加了坐标没补，那一家会安静地不上图）/
`check-flight-times`（查旅游手册航班卡的飞行时长有没有把时差算进去——2026-09-18
新加坡手册两段都是拿两地当地时刻直接相减，各错一小时，是用户自己看出来的）/
`check-news`（把 requests/feedparser 打桩，验新闻的两处易错：译文分批时**位置不会
错位**——错位会把 A 公司的消息安到 B 公司头上；以及同一条新闻**跨区块去重**）/
`check-flex-stale`（验 `trading/index.html` 的「持仓底数过期」警告：Flex 天生落后
一个交易日属正常，判据必须数 `nav_series` 的交易日而不是日历天数——算日历的话每个
周一都误报一次，警告就没人看了）/
`check-gamebot`（＋`check-gamebot-logic.mjs`：把安卓 API 打桩，用假屏幕实跑手机脚本，
查语法查不出的行为问题）/ `check-boss-sw`（同一路子：把 self/registration 打桩，派发假的 push 事件，验老板 App
的 Service Worker 收到推送怎么弹——真浏览器发不出 push 事件，这段只能这么验）；浏览器类 `check-fitness.mjs`（减脂训练 App：用固定假历史验加重／减重／减量周建议是不是手算得出的数、备份导入不重复；第 21 段 4 组／加练手臂开关（默认关、三种器材、总时间手算）、第 22 段有氧时长 15／20（默认 15、三方案秒数与 kcal 手算）、第 23 段史密斯算片／每个动作各自的休息／体重卡每周平均与目标线、第 24 段页首总时长＝estMin（禁用写死的「每次约 30 分钟」）、第 25 段食物库＋称重记录（四神粥与两个早餐组合合计由脚本独立手算、每个内建食物有来源与 FDC／台湾编号、旧 log 相容、备份来回、星期几推荐、条码用 page.route 拦 Open Food Facts）、第 28 段健身房版课表（2026-12-08：一周 2 天周二 A／周四 B，逐项对用户给的动作身份／组数／次数／休息、卡片／跟练／Garmin／设置都照它，同名动作沿用旧身份与历史、旧课表没存 k 的组照样读得到，A 2520／B 2445 秒手算，4 组开关＝每个动作多 1 组、减量少 1 组，本机改过的休息不被课表覆盖，旧课表草稿作废，每个动作有动图／规格／分条要领；拿改版前的 index.html 跑整段红）、第 27 段每周饮食与体重（2026-11-27：四神粥小碗 207.08／大碗 323.75 kcal 与蛋白碳水脂肪纤维由脚本独立重算、星期三默认菜单合计手算、训练日／休息日目标 Mifflin×1.5／1.6−400 手算、少吃 >500 与脂肪 <20% 警告、16/8 窗口外警告、「照计划记入」写进当天记录不重复、快速记录体重写进原本的 fit.body、四条调整提示各造资料出现与不出现、备份来回、出处与禁用说法守门；false-red 验过：拿改版前的 index.html 跑，第 27 段整段红）、第 26 段拍照估算（AI）（page.route 拦 butler-bot `/food-photo`：模拟回应→显示→改数→记入后当天合计手算、失败／超时／没网／钥匙不对路径、**没按「记入」一笔都不写**、钥匙不进备份；2026-11-27 false-red 验过：改成估完就直接写入，第 26 段立刻红）——段落总表在脚本开头注释）/ `check-expense-company.mjs`（第【44】段守拍收据默认走 bot 的 AI：页面不得写死 `AI_SHARED_PROVIDER='mistral'`、下拉不得有 Mistral、没自带钥匙时送 `provider:'bot'`＋公司密钥且不送 apiKey、本机存的 mistral 自动清掉并提示一次、进阶自带钥匙照旧、bot 全挂要提示「稍后再试或手动输入」、没公司密钥不打 bot；2026-11-27 false-red 验过：放回旧页面红 10 项）/
`check-staff-page.mjs` / `check-inventory.mjs` / `check-board.mjs`（验 `trading/board.html` 自选股看板的涨跌%／损益／合计／排序／绿涨红跌／无密码不报错，固定 fixture 手算）/ `check-fund.mjs`（验 `trading/fund.html`
那些前端现算的钱的数字：夏普、回撤、VaR、再平衡差额，用手算得出答案的 fixture 去对；
两个数据档全用固定 fixture 拦掉，所以不随每天行情变动而误报）/ `check-weather.mjs`
（验新加坡、雅加达、首尔与槟城手册的天气条——首尔 2026-11-22 加：零下温度、雪、「雨雪」字样标签、1/2 出发日不放首尔天气、预报只抓 1/3–1/8；拦住 open-meteo 造出「有预报／超出预报窗口／API 挂掉」
三种情境，确认每天读的是自己那一格、不会错位，也不会开天窗；2026-09-18 起一并守
两本手册的**实时空气质量条**——新加坡拦 data.gov.sg（良好／中等／不健康／API 挂掉四种
读数，PSI 超过 100 一定标红，那是「户外改室内」的触发线）；槟城拦 open-meteo 的空气质量
接口（同样四种，美国 AQI 口径：超过 100 标提醒色＝老人小孩少户外，超过 150 标红＝整团改室内）/ `check-flight-live.mjs`（机票卡与老板 App 航班项的实时状态框：拦 butler-bot `/flight-status` 造出准点／延误／取消／落地／还没到起飞前 48 小时／接口 500／离线有缓存，四处页面（新加坡、雅加达、首尔、老板 App）那段 JS 必须一字不差；首尔四段横跨金边 +07／香港 +08／首尔 +09，验 +09:00 延误与跨午夜到达 00:44）/ `check-trip-offline.mjs`（新加坡／雅加达／首尔手册「没网也打得开」：在线只开一本，断网后整个文件夹的手册连同预抓的照片都要出来；恢复上网要拿到服务器新版——SW 不能把「改了刷新就同步」变成永远看旧版。首尔段另守两个图床：Naver 的 search.pstatic.net 不给跨域（CI 实测）只能存不透明响应，但不能连累 Google 也存成不透明（Chrome 每个不透明响应按 0～14MB 计配额）、503 不能进缓存、配额不够先抓每张卡第 1 张且满了就停。坑：Playwright 的 fulfill 会自动替跨域请求补 Access-Control-Allow-Origin，模拟「不给跨域」要对带 Origin 头的请求直接 abort；无痕 context 的照片缓存在内存、约 1GB 就满，所以用 launchPersistentContext＋CDP 钉配额）/ `check-penang-v3.mjs` `check-trip-offline` 的首尔「配额不够先抓每张卡第 1 张」那段，配额由 `SEOUL.quotaMB` 决定（2026-12-08 从 600 调到 900MB：加 4 张超市卡后首卡 93 张，Chrome 每张不透明响应随机记 0～14MB，600MB 已贴上限，实测 main 8/8 过、加卡后 3/8 随机红）；它测的是抓取顺序不是绝对容量，首卡再涨又随机红就同样调大，但「配额本该存不下全部照片」那条要仍成立（试过 4000MB 会红）。
（槟城 v3 版面：票券／今日模式／一页一天／滑卡／给司机看，用固定假日期实跑）/ `check-boss.mjs`
＋`check-boss-2.mjs`（同一份自检拆成前半／后半两个档并行跑，共用
`tools/lib/boss-check-kit.mjs`；守老板 App 的安全不变量：viewer 身份下写操作控件
必须一个都不进 DOM，**并带 admin 对照组**——没有对照组的话，整个管理功能坏掉也会
显示「通过」）（跑前要先起
`python3 -m http.server 8899`，沙盒里加 `CHROMIUM_PATH=/opt/pw-browsers/chromium`）；
线上类 `check-live`（每天验线上页面＋各 PWA 的 SW 档是不是 main 那一版，CI 每天定时跑；
网页版合并后也可直接本地跑来验上线，见 publish-pages 第 6 步）＋ `fetch-photos`（抓图通道，结果会写回触发分支）
＋ `refresh-photos`（2026-09-18 建，**检测之外还会动手**：每周一体检后自动把
死掉的图换成同一家店新抓的照片并开 PR，用户只要瞄一眼点合并。2026-11-22 起跟死图同一个图床重抓：韩国手册的 Naver 图用卡上 Naver 按钮的地点编号走 `fetch-photos-naver.mjs`（之前只会走 Google，且 `&amp;` 对不上、换不了还印「已换」），卡片边界只算到下一个相册（首尔标题在相册上面、Google 链接多是 /maps/place/ 没有 cid，旧写法会认到下一张卡）；自检 `check-refresh-photos.py` 第 8、9 段。它带对照组守门——
一次死掉过半时先抓一张新图来探，新图也打不开就判定是这台机器被 Google 挡了、
整轮罢工不动任何文件，否则一次误判会把整本好图换掉。补图＝机器的事，
挑图「哪张好看」仍然是人的事）。
- `check-seoul-trip.py` 第 41 项 `check_upgrade_1222`（2026-12-22）：首尔手册 AI Studio 升级版转正后的功能与用户抓到的错（沙盘写步行、Navigate 没写 Naver、地铁出口指路、搜索链接、CXCX）。2026-12-23 起加 `check_diorama`：3D 沙盘 `seoul-trip/diorama/` 的文件、地点链接、跳回锚点、中英、署名、超市车程都跟手册对账。同日加 `check_today_home`（「今天」首页的时刻／里程／车程跟沙盘一致、地点卡资料齐、首尾两天航线图时刻同飞机卡）；航线图跟实时状态走的九种情况在 `check-flight-live.mjs`与 `check_fun_chip_days`。
- `check-trip-offline.mjs` 的 `checkSeoulDiorama`（2026-12-23）：首尔 3D 沙盘从没打开过、断网也要打得开（背景预存要先于照片预抓，不然配额被占满）。
- `check-handbook-baseline.py`（2026-12-24）：行程在首尔那趟之后的新手册（`trips.py` 登记、最后一天晚于 2027-01-08）加首尔本身，要有首尔那套必做功能（今天首页、弹出卡、今日摘要、行程收起与玩乐清单、发亮、翻面登机牌、搜索、离线）；跳转页与写了 `<!-- handbook-baseline: skip 原因 -->` 的专页不查。`--selftest`：首尔要 0 处、新加坡旧版型要 ≥5 处。check-all 的 `baseline`，CI 跟在 triphours 那个 job 里跑。
- [2026-12-29] `refresh-photos` 两个坑：① 会把 `<script>` 里拼字串的 `'<img src="' + esc(x) + '"'` 当死图换成照片网址（12/28 差点把首尔「今天」首页 4 段 JS 换坏），现在跳过 script；`check-refresh-photos` 第 10 段锁着。② 仓库不让 Actions 开 PR，12/21、12/28 两周补好的图都卡在分支没合并；现在开不了 PR 就开 issue「自动补破图待合并」，看到就照 publish-pages 合并（只取卡片 `<img>` 那几行）。
