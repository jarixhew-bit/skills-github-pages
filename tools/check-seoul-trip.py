#!/usr/bin/env python3
"""首尔手册（seoul-trip/index.html）专属自检——只查这一本，别的手册历史不同，不要误伤。

三条都是用户在 2026-11-20 抓到的错，每条修完补一个能抓住它的检查：
  1. 每张地点卡（含酒店、逐日站点、餐厅、玩乐）的 <div class="gal"> 照片恰好 4 张。
     用户要求「每张卡 4 张相关照片」；上一轮「同卡重复照片」检查把重复图删掉后，多数卡只剩 3 张。
     （重复／不相关由 check-photo-dupes 与挑图时亲眼看图把关，这里只管数量。）
  2. 窗棂纹带 --changsal：必须含「最右端竖棂」那一层（100% 0 / 1.5px），且竖棂／格心两层用
     round（格子宽度自动取整，最后一格不被切半）。用户指出纹带右端不完整，修好后没有检查守着。
  3. 营业状态：页面里每个 btn-map 的 place_url，都要能在 tools/lib/seoul-place-status.json
     （抓图器 RESULT 的 status 快照）里查到，而且 status 必须是 open。永久／暂时停业（如 The Sic-ddang、
     TANI、Mongjungheon、首尔广场溜冰场）、或查不到的（没抓过状态就放进手册）都红。
     加新地点时：先用 fetch-photos.yml 抓，把 RESULT 的 place_url／place_title／status 并进这份快照。

  4. Naver 地图按钮（2026-11-20 起，韩国行程营业时间／状态以 Naver 为准）：每张卡的 Google 按钮 `btn-map` 之外，
     抓得到 Naver 的卡另有一颗 `btn-map btn-map-naver`，链接必须是 https://map.naver.com/p/entry/place/<数字>，
     且该 id 要和状态快照里同一地点的 naver_id 一致、naver_status 是 open（住宿／书店／剧场这类 Naver 页面没有状态字段的，
     快照标 unknown 并写 naver_note）。Naver 按钮不准出现在没有 Google 按钮的地方，也不准用搜索链接。

  5. 只排午餐（2026-11-20 用户原话：「吃饭一般我们都只吃午餐 晚餐不必放 这个你要记得 6人团他们都只吃午餐的」）：
     ① 逐日时间轴（#itinerary）和餐厅卡里不得出现晚餐建议（晚餐／晚饭／晚市／宵夜／Dinner／Supper；
        提到机上、航班餐食的行放行）；
     ② 餐厅区开头要有「只吃午餐」说明；
     ③ 每张餐厅卡的营业时间（卡上写的就是 Naver 时间）在 1/3–1/7 五天里，至少 3 天有午餐时段
        （开门 ≤12:30 且午休开始／打烊 ≥13:30）；只开晚上的店（如 17:00 才开的居酒屋）红；
        部分日子午餐不开的店要在卡上标「午餐不营业／No lunch」（chip），别让人白跑。

  6. 1/2（六）出发日（2026-11-21 用户：「2号要写早上9点金边家里出发」）：逐日要有 #day00
     （data-date=2027-01-02），时间轴含 09:00 金边家里出发站点、引用页内航班卡（#fl-cx608／#fl-cx426，且这两张卡真实存在），
     顶部导航有 D0 chip（data-date=2027-01-02 href=#day00）；#day00 里不得出现用餐建议（本团只吃午餐、1/2 不写用餐）。

  7. 每天出发时间（2026-11-21 用户：「出发时间一般是10点早上 时间我们自己定 我们私人团的」）：D1–D5 里
     「从酒店出发」的站点（时间轴 .ev 的标题含「出发」／Leave／Depart）时刻一律 10:00（D2–D5 各至少一个，别让检查空转），
     文字里的「XX:XX 出发／leave at XX:XX」也必须是 10:00；D0 维持 09:00（由第 6 项守）、D6 去机场是赶 10:00 航班（不在此列）；
     逐日区只准有一处「私人团，时间可自行调整／Private group: times are flexible」提示（中英各一）。

  8. 逐日午餐只准引用页面现有的餐厅（2026-12-08 起查时间轴上的午餐站点，「吃饭」栏已拿掉；2026-11-21 用户：「以目前的餐厅来做就行 别再找其他家了」，他们有包车，距离别太远就行）：
     ① D1–D5 每天的午餐站点里，每个 href="#food-…" 都必须是 #food 区里真实存在的餐厅卡，中英两侧引用的店要一致；
     ② 那家店在当天（D1=1/3 … D5=1/7，用日期推星期）卡上营业时间必须有午餐时段（开门 ≤12:30 且午休／打烊 ≥13:30）；
     ③ 距离：引用的店与当天主要地点的**直线**距离（快照 Naver 坐标，haversine）不得超过当天上限——
        （2026-12-05 rv.1 起）D1 酒店 Sofitel ≤3 公里、D2 爱宝乐园 ≤5 公里、D1（2026-12-09 起 1/3）Galaxy Robot Park、D3（1/5）酒店，MEAL_REF 为准 ≤12 公里；以下是 rv.1 当时的数字：D3 Galaxy Robot Park ≤5 公里、D4 Sports Monster 高阳 ≤5 公里、D5 The Hyundai Seoul ≤3 公里。
        页面写的「直线约 X 公里」要与算出来的差不超过 0.5；
     ④ D2 爱宝乐园当天仍在园内吃，但园外附近也点名 4 家，同样走上面的规则；
     ⑤ D0、D6 不放用餐栏。

 12. 每张地点卡同时写 Google 与 Naver 两种评分（2026-11-21 用户：「你把所有景点Google和naver的评论评分都加下去 这样他们看了就不会懵了」）：
     酒店、逐日站点、餐厅、玩乐、活动每张卡标题下有一行 `<div class="rate">`，中文「Google 4.5（64,280 则）· Naver 4.37（40,700 则评论）」、
     英文「Google 4.5 (64,280) · Naver 4.37 (40,700 reviews)」；Naver 隐藏星级的店写「Naver 未显示星级（N 则评论）」／「Naver rating not shown (N reviews)」；
     快照有 naver_missing_note（Naver 真的查不到）的卡写「Naver 无收录」／「Not listed on Naver」（目前没有这样的卡；G-Plex 2026-12-08 已整张删掉，见第 20／31 项）。
     数字一律与快照 google_rating／google_reviews／naver_rating／naver_reviews 逐项相同，快照缺这些字段也红。
     同时：JUMP、VR Zone COEX、国立果川科学馆三张玩乐卡在页面里（fun-jump／fun-vrzone／fun-gwacheon），
     JUMP 与果川科学馆（周一固定休）卡上有「1/4（一）休」／「Closed Mon 4 Jan」标注。

 13. 读者视角＋包车＋分享（2026-11-22 用户一次抓到的五件事）：
     ① 「不要里面有什么让他们自己去查证、去做的东西」——全页（中英两侧）不准出现叫读者自己查／问／打电话／订位的句式
        （「出发前看官网」「去前先打电话」「以…为准」「请向…确认」「建议订位」「海外多半拨不通」「check their websites」
        「booking is advised」「the ticket office has the final say」等，清单见 ASK_READER）；页首「出发前要确认」框已于 2026-12-04 拿掉（第 15 项），
        事实都要写成现况；
     ② 「我们都包车了，别再写打车、地铁」——不准出现 打车／地铁／T-money／交通卡／出租车／taxi／subway；
        「离酒店」只准写「车程约 X 分钟」或「直线约 X 公里」；
     ③ 「每个餐厅旁都有一键分享地点」——每张餐厅卡有 data-share 的「分享」按钮（onclick="shareCard(this)"），页面里有
        shareCard 函数、navigator.share 与复制到剪贴板的退路；不准再有 tel: 电话链接、「订位电话」说明；
     ④ 「明洞街没有地图链接吗」——每个逐日站点（.stop）都要有 Google 地图按钮；写着「逛／stroll」却没链到任何地点卡
        的备注（D4 傍晚逛明洞街当时就是这样漏掉的）也要自带 Google 地图按钮；
     ⑤ （已于 2026-12-21 随活动区移除；原「乐天城圣诞市集官网打不开」——活动区外链须在 EVENT_WEB_OK 清单里）

 14. 总览块＋手机底部导航＋餐厅午餐筛选（2026-12-04 用户看了别家 AI 做的版本，选方案 A：保留现有韩式风格，只把这三个功能用本手册自己的风格加进来）：
     ① 每张餐厅卡的 data-lunch-days（1/3–1/7 里中午有开的日子）用 lunch_days_from_hours() 从卡上营业时间重算、data-km 用快照 Naver 坐标对酒店
        （Sofitel Ambassador Seoul）的 haversine 重算（差 ≤0.1，且与卡上「直线约 X 公里」一致）——数据不准手填，这里对着源头核；
     ② 总览块夹在封面与航班之间：不放「待确认」清单（用户 2026-12-04 移除），「7 天一览」7 行指向 #day00…#day06 且标题／日期／星期同逐日卡（2026-12-23 拿掉过、当天用户要回来），快捷按钮指向 #flights／#hotel；
     ③ 底部导航恰 6 个（今天／行程／餐厅／玩乐／超市／资讯）都指向存在的 section，含 env(safe-area-inset-bottom)、宽屏与打印隐藏、body 底部留位；
     ④ 午餐筛选（五个日期钮、两个开关、N 家符合、大白话说明小字（两个开关各按哪里算、都是直线不是开车时间），「离当天行程近」默认打开）与 .lf-off 隐藏逻辑俱在。

 15. 页首「出发前要确认」框拿掉、事实搬家（2026-12-04 用户：「出发前要确认不用了」）：页面不得有 id="precheck"／href="#pc-…"／href="#precheck"；
     #info 有「入境」条（K-ETA、10 与 13 岁免办、e-Arrival、柬埔寨签证）、订房手续不写（VIP 团有人代办，禁用词仍守着）、D1 Galaxy 站点（#d1-galaxy；rv.1 时在 D3，2026-12-09 1/3、1/5 对调后搬回 D1）写全营业日与「1/3 是周日、有机会看到表演、1 月场次还没公布」、Sports Monster 120 cm 仍在。

 16. 旅行社确认版 rv.1（2026-12-05，旅行社改名 VE Elite Travel；酒店确定 Sofitel Ambassador Seoul）：总览旅行社、酒店与三间分房（名字不串房）、
     D3 乐天世界＋Seoul Sky、D1 Galaxy＋草莓（含顺序事实句与备用方案框；rv.1 时相反，2026-12-09 对调）、D4 无弘大、五天共 27 家午餐店点名一致、SEOULDAL 与简便早餐写法、快照无 Westin——详见 check_rv1。

 17. 不要平价面食／炸猪排店（2026-12-05 用户原话：「拉面 拌面 荞麦面 炸猪排这些 不要」，同日追加「大阪烧也不要」）：每张 #food 卡类型标签（.et）中文不准有 拉面／拌面／荞麦面／炸猪排／大阪烧、
     英文不准有 ramen／noodles／buckwheat／pork cutlet／okonomiyaki／Osaka-style pancake；快照餐厅条目的 naver_category 不准是 라멘／라면／돈가스／소바／오코노미야키 一类。对删除前的页面（HEAD）跑红，删完绿；详见 check_no_cheap_noodles。

 17c. 第二轮验收补洞（2026-12-05）：①17 项不只看 .et，餐厅卡的标题行／韩文原名／chips 小标签也扫（Jyo Jyo 的 .et 写「日式铁板料理」没中，
     chips 写「炒面 · 大阪烧」漏网）；②车程写法统一：不准「车程只要／仅 N 分钟」，公里一律「直线约 N 公里」（英文要有 straight line）；
     ③爱宝雪橇场 Snow Buster 要写「去年（2025 季）12 月 12 日开放，今年的开放日期还没公布」，与页尾说法一致；
     ④大白话清单（rv.1／定食／第三方报价／室内放养馆／体感运动乐园／明洞二街／Gaole 机 等不准回来，星鳗＝海鳗等白话注解必须在）；
     ⑤爱宝总览只写设施种类（游乐设施／动物／表演）与身高两句，不写餐厅／商店数量。

 17b. 自助烤肉不要（2026-12-05 用户原话：「自助烤肉不要」）：全页（去掉 script／style／注释）中文不准有「自助烤肉」，英文不准有
     self-service barbecue／self-serve／self-grill／self BBQ，餐厅卡的韩文原名（.orig）不准含「셀프」；快照餐厅条目的 naver_category 不准是
     「셀프바베큐」、店名（title／naver_title）也不准含「셀프」。（Yukpanjang 说明里的「自助小菜吧」是配菜，不算。）

 18. 车程按新酒店 Sofitel Ambassador Seoul 重算（2026-12-05 用户：「车程也要重新算」）：数据在 tools/lib/seoul-drive-times.json
     （OSRM 公共路线服务的驾车时间，place_url → 秒数／分钟数，另有机场与逐日各段）。页面上每个「离酒店：车程约 X 分钟」要等于那份 JSON 的
     minutes（中英一致）；直线不到 1 公里的地点（乐天世界一带，步行可达）才准写「直线约 X 公里」，其余都要写车程；
     机场↔酒店、D2 去 Everland、D2 去 Starfield 水原、D4 去高阳 Starfield、D5 去 The Hyundai Seoul 这几段逐日车程也要等于 JSON 的 legs；
     旧酒店（Westin）估的老数字（1 小时 15 分钟等）不准再出现；「车程按一般路况估算，不含塞车」只写一处（实用资讯「交通」行）。
 21. 玩乐区不重复行程站点（2026-12-05，用户：「1/3 行程已经整天在乐天世界」→ 拿掉玩乐区的乐天世界卡）：#fun 每张卡的 Google 地图链接
     不准跟逐日 .stop 的任何 Google 链接相同（同一个地点），且不再有 id=fun-lotte。快照与车程表里乐天世界那条留着——逐日的
     d1-lotte 站点还在用它（车程表里它的 id 已改成 d1-lotte）。
 午餐范围（2026-12-05，用户：「请你放大距离，有包车不怕」）：MEAL_REF 五天上限统一 12 公里；第 14 项对日期钮 data-ref-km、第 16 项对点名数量
     （5／3／6／9／9 ＝ 32 家的点名；去重后合计 26 家。2026-12-05 起 1/4 的基准是爱宝与 Starfield 水原两个、取较近的）、逐日吃饭栏的距离上限检查都跟着读 MEAL_REF。

 22. 餐厅卡说明不准写太长（2026-12-06 用户：「新放的那几家餐厅按照旧的说明就好，你新放的几家太长了」）：#food 每张卡 .desc 的中文
     （去掉标签与 <br>，含地址、营业时间、离酒店整段）不超过 302 字、英文不超过 646 字——就是最早那 22 张旧卡里最长一张（Dandan）的长度；
     新放的 mike 484／yangsando 372／bogil 346 等当时都超过，对 origin/main 跑红。写法照旧卡：地址、店型一句、招牌两三样加价位、
     有牛肉的点名不点即可、营业时间；资料来源的解释（「Naver 上没抓到」「同品牌光教店」）不进说明，借价只写「价位参考同品牌分店」。详见 check_food_desc_length。

 13b. 读者视角清理（2026-12-06 用户：「读者视角看一下，不该出现的别出现」）：第 13 项的禁用清单（ASK_READER）加了资料来源／比对痕迹／编辑理由的真实旧写法
     （「资料来源（」「来源 Google」「Naver 没有列出」「博客称」「另有说法」「价位参考同品牌」「官网原话」「对照官网」「官网目前」「沿用原安排」「只列离得最近」「范围放大到」
     「有资料称」及英文对应），爱宝介绍不准有 <div class="src"> 来源块，雪橇场只写「往年 12 月中开放」。每条都对 c842086 的页面跑红过。

 24. 食物不写价钱（2026-12-06 用户：「食物多少钱不必放下去」）：#food 每张卡 .desc（中英文）不准有 韩元／원／KRW／₩／人均／价位。玩乐门票与汇率不管。详见 check_food_no_price

 25. 有冷面的餐厅要在说明里写出来（2026-12-06 用户：「你把里面餐厅里有冷面的也写在说明里」）：对着 Naver 菜单页（fetch-url.yml 抓 m.place.naver.com/restaurant/<id>/menu/list，
     只认菜单品项名含 냉면，막국수／냉소면／냉쫄면 不算）的实证，状态快照里菜单有冷面的卡带 `naengmyeon`（品项名列表）、查过的带 `naengmyeon_checked`、
     菜单页只有图片没抓到文字的带 `naengmyeon_note`（未查证）。检查：有 naengmyeon 的卡，说明中文要写「冷面」、英文要写 naengmyeon／cold noodles，
     品项里有 물 才准写「水冷面」／mul、有 비빔（或 반반）才准写「拌冷面」／bibim（按实际品项写）；没有 naengmyeon 的卡，说明里不准写冷面／naengmyeon／cold noodles；
     每张餐厅卡的快照条目都要有 naengmyeon_checked 或 naengmyeon_note（新放的店要先查菜单）。详见 check_food_naengmyeon。
 30. 逐日不放「吃饭」栏、1/3 与 1/4 午餐不写死 12:30（2026-12-08，用户两句：「吃饭和午餐两个太多余，只留一个就好」「在乐天和 everland 可能孩子会玩得较久，时间估计不会是 12 点半的，你把 12:30 拿走吧」）：
     页面不准再有 .dayfoot（CSS 与 HTML 都不留）、不准再有「吃饭／Meals」栏标签与「见下方『吃饭』」这类指路；D1、D2、D3（2026-12-09 起 D3 也是，乐天世界搬到 1/5）午餐站点的时间栏写「中午／Midday」，
     站点说明里不准有 12:30（也不准有「12:30–13:00」「12:30 入座」这类写死的钟点）；D4–D5 仍写 12:30。原先依赖吃饭栏的第 8、16 项与 check_lunch_slot 都改查时间轴午餐站点。
     对修改前的页面（吃饭栏还在、D1／D2 写 12:30）跑红，改完绿。详见 check_no_mealbar_midday。
 26. 1/6 草莓农场（#d4-berry）是 성연딸기2농장（高阳一山，Naver 834069558，2026-12-30 用户换的）；导航不准指到这一季没开的 1 农场，
    时间写「农场会配合我们的时间」不写死，旧农场不准回来。详见 check_d4_berry。
    1/6 午餐（第 40 项 check_d4_lunch）：不准点名市区 6 家日料与黔丹 1 家，必须点名幸州万里、Una、一品；筛选基准是 SMOB 与草莓园取较近。
 31. 每张地点卡都要有 Naver 导航＋中文介绍／菜单按钮和「离酒店」一行（2026-12-08 用户抓到：「G-Plex 新村卡片是不是少了 Naver 和介绍？怎么会出现这种情况？距离也没写」）：
     G-Plex 当年 Naver 搜不到，建卡时只放了 Google 按钮、评分行写「Naver 无收录」，快照没有 Naver 坐标于是「离酒店」整行也被省掉；
     而原有检查只查「有 naver_id 的卡按钮对不对」「有『离酒店』的卡数字对不对」，缺的地方没人点名，一路绿灯。
     现在逐张查（餐厅／玩乐／活动／超市 `.evt`、逐日 `.stop`、酒店）：
     ① Naver 导航＋中文介绍／菜单按钮必须有；唯一例外是快照条目写了 `naver_missing_note`（说明换过哪几种搜法都查不到），这样的卡不准放 Naver 按钮、
        评分行要写「Naver 无收录／Not listed on Naver」，反过来有 naver_id 的卡不准写「无收录」；
     ② 快照里没有 naver_id 又没有 naver_missing_note 的卡，一律红（不准默默缺着）；
     ③ 「离酒店」一行（超市卡用「开回酒店」）每张都要有，中英各一；唯一例外是逐日站点里距离已写在时间轴车程段上的
        d2-everland／d2-suwon／d4-bounce／d5-hyundai（STOP_LEG_EXEMPT，各自对应 seoul-drive-times.json 的 legs 段，段不在就红）；
     ④ 评分行 Google／Naver 两边都要有。
     对修改前的页面（G-Plex 无 Naver 按钮、无离酒店；10 张活动卡与 SEOULDAL 无离酒店）跑红，改完绿。详见 check_card_completeness。
     （同日稍后用户决定「G-Plex 没有就拿走」：Naver 查无此店，卡已整张删掉，由第 20 项 check_fun_ratings 里的 gone_re 守着不准回来。）

 32. 1/3（日）与 1/5（二）行程对调（2026-12-09，老板同意；用户理由：「3 号睡够了再去，当天轻松一点」）：
     D1（1/3 周日）＝抵达 → 睡饱后出发 Galaxy（#d1-galaxy，周日 10:00–21:00 营业、周五六日有机器人表演）→ 中午 Galaxy 附近午餐 → 下午可选采草莓（#d1-berry，周日开放）→ 傍晚超市；
     D3（1/5 周二）＝10:00 出发 整天乐天世界（#d3-lotte）→ 中午蚕室午餐 → 下午 Seoul Sky（#d3-seoulsky）→ 傍晚超市。
     乐天世界、Seoul Sky 只准在 D3，Galaxy、草莓只准在 D1；两天的 h3 标题见 check_swap_d1_d3；旧 id（d1-lotte／d1-seoulsky／d3-galaxy／d3-berry）不准回来；
     午餐筛选基准 MEAL_REF：1/3＝Galaxy Robot Park、1/5＝酒店（日期钮 data-ref-* 与每张卡 data-trip-km 由第 14 项对着快照坐标重算）；
     全页「周二有 Galaxy／周日去乐天世界」的旧说法（1/5 顺路、Fits 1/5、5 Jan backup 等）不准回来。详见 check_swap_d1_d3。

 33. 快速通道（2026-12-09，用户：「那些快速票的你要写进去哦，已经在安排了，动物的换去 pass 了」；旅行社回复：用在哪几项当天现场选）：
     爱宝卡里（#d2-everland-guide 的「快速通道（Q-Pass）」一段）要写：旅行社安排的是游乐设施的 Q-Pass、在 Everland App 里、每人一部手机、要用在哪几项当天现场选；
     乐天世界卡（#d3-lotte）要写：旅行社安排了 Magic Pass、每人可快速搭 5 项设施、5 项当天现场选（中英都要）。
     D2 整天（含爱宝卡与时间轴）不准再有「优先入场／Priority entry」——动物区优先入场已换掉；Q-Pass／Magic Pass 的句子里不准有待确认／请确认，也不准列具体设施或价格。详见 check_fast_pass。
     2026-12-10 更正（旅行社 WhatsApp 核对）：1/4 是 Everland Dream Tour 的 Select Tour（不是 Private Tour）。爱宝卡的 h5 改为「Dream Tour 精选行程（Select Tour）」，要写：
     停近正门、Dream Tour 专用入口、休息室有人说明流程但没有人全程陪同、Q-Pass 可优先玩 5 项（当天现场选）、Everland App 每人一部手机；10:00 出发那条也要提 Select Tour。
     全页不准出现「全程陪同（除「没有人／不」后的否定句）／团体合照／冲印／Private Tour」（Private Tour 才有的服务）；不写价格、预约时段、旅行社人员名。
 34. 乐天世界按孩子身高推荐＋1/3、1/6、1/7 每天一个「推荐玩乐」框（2026-12-09，用户：「除了乐园的两天，每天你都给我放推荐的玩乐地点下去」）：
     #d3-lotte-guide（适合两个孩子（身高约 140、158 厘米））只写确定的室内设施与户外 Magic Island 几项（含身高下限，事实正本 tools/lib/seoul-lotte.json），
     不写过山车／已关闭／来源矛盾的设施，不写来源、不写「请确认」；D1／D4／D5 午餐之后、傍晚超市之前各一个 .note「推荐玩乐」框（放在两段 .tl 之间），
     只连现有 #fun-* 卡 3–5 家、电玩城排前面，距离对着快照坐标重算、营业时间对着卡片重算；D0／D2／D3／D6 不放。详见 check_lotte_fun_picks。
 35. 酒店一节（2026-12-10，用户上传三份酒店确认信）：③ 房型是 Luxury 不是 Deluxe（不准回退）、三间都在 29 楼；
     ①② 两间套房含 Club Millésime 行政酒廊（早餐／点心／下午茶／傍晚酒水时段、办入住退房、会议室 1 小时、小孩 17:00 前后规则），③ 写明不含；
     公开仓库里整页不准出现房号（29 开头的 4 位数）与确认号（52078 开头的 9 位数）——房号与确认号只放老板 App。详见 check_hotel_club。
 36. 旅行社推荐的 7 家并在餐厅区（2026-12-23 用户：「如果把旅行社的也整合进去我那边呢 但是标注旅行社找的」，混在各组里加标签；
     取代 2026-12-15 的独立页「我的跟他们的不要混」）。名单正本 `tools/lib/seoul-agency.json`。守：① 7 张卡都在 #food、标题上方有「旅行社推荐／Agency pick」
     标签、Google 地点 id 与 Naver did 指对店、鳗鱼两家在日本料理组其余在韩式烤肉组；② 只有这 7 张能带标签与快照 `agency_pick` 注记
     （两样齐全才豁免拉面／荞麦类字样与车程写法，见 agency_card_ids）；③ 餐厅区开头说明标签、页面不再链 agency.html；
     ④ agency.html 是跳到 index.html#food 的双语跳转页；⑤ sw.js 预缓存清单含 agency.html。详见 check_agency。
跑法：python3 tools/check-seoul-trip.py [页面.html]     退出码 0 = 全过；1 = 有不符

39. 旅行社 2026-12-18 确认版（check_agency_1218）：1/3 无草莓；1/5 午餐后明洞（旅行社行程）、Seoul Sky 改「晚上·可选」且不写门票已含；
    1/6 下午采草莓（500 克＝1 盒）、无明洞、推荐框无 CardGem；1/7 气球看天气可能停飞或调整；Opera Suite 另加两张床；
    中文导游＋Mercedes-Benz Sprinter；seoul-trip/ 公开文件里不准有导游姓名与手机号。第 16、26、28、32、34 项同步改过。
"""
import html as html_mod
import hashlib
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "seoul-trip/index.html"
SNAP = os.path.join(REPO, "tools", "lib", "seoul-place-status.json")


def line_of(src, pos):
    return src.count("\n", 0, pos) + 1


def check_photo_count(page, src):
    bad = []
    n = 0
    for m in re.finditer(r'<div class="gal">(.*?)</div>', src, re.S):
        n += 1
        k = len(re.findall(r"<img\b", m.group(1)))
        if k != 4:
            before = src[:m.start()]
            h = re.findall(r"<h[34]>(.*?)</h[34]>", before, re.S)
            name = re.sub(r"<[^>]+>", " ", h[-1]).split("  ")[0].strip() if h else "?"
            bad.append(f"{page}:{line_of(src, m.start())}  「{name}」照片 {k} 张（每张地点卡要恰好 4 张）")
    if n == 0:
        bad.append(f"{page}: 找不到任何照片组（<div class=\"gal\">），检查本身失效")
    return bad


def check_changsal(page, src):
    m = re.search(r"--changsal:(.*?);\s*(?:/\*|--|\})", src, re.S)
    if not m:
        return [f"{page}: 找不到 --changsal 定义"]
    css = m.group(1)
    layers = [l.strip() for l in re.split(r",\s*(?=linear-gradient|radial-gradient)", css) if l.strip()]
    bad = []
    if not any(re.search(r"100%\s+0\s*/\s*1\.5px\s+100%", l) for l in layers):
        bad.append(f"{page}:{line_of(src, m.start())}  --changsal 缺最右端竖棂层（100% 0 / 1.5px 100%），纹带右端会不完整")
    for l in layers:
        if ("90deg" in l or "radial-gradient" in l) and not re.search(r"/\s*14px\s+100%\s+round\b", l):
            bad.append(f"{page}:{line_of(src, m.start())}  --changsal 的竖棂／格心层没用 round：{l[:60]}…")
    return bad


def check_status(page, src):
    if not os.path.exists(SNAP):
        return [f"{page}: 缺 {os.path.relpath(SNAP, REPO)}，无法核对营业状态"]
    snap = json.load(open(SNAP, encoding="utf-8"))
    bad = []
    seen = 0
    for m in re.finditer(r'<a class="btn-map" href="([^"]+)"', src):
        seen += 1
        u = m.group(1)
        info = snap.get(u)
        if info is None:
            bad.append(f"{page}:{line_of(src, m.start())}  地图链接不在营业状态快照里（没核对过 status 就放进手册）：{u[:80]}")
        elif info["status"] != "open" and not (info["status"] == "temporarily_closed" and info.get("seasonal_note")):
            bad.append(f"{page}:{line_of(src, m.start())}  「{info['title']}」状态是 {info['status']}，不能放进手册")
    if seen == 0:
        bad.append(f"{page}: 找不到任何 btn-map，检查本身失效")
    return bad


D4_LUNCH_NEW = ("food-soenamu", "food-jejudon", "food-jirisan", "food-morak", "food-roi")   # 2027-01-01 换成 Super Park（河南市）＋两水里草莓园，用手册里离 Super Park 最近、周三中午有开的三家烤肉
D4_LUNCH_AWAY = ("food-shokuji", "food-haengju", "food-una", "food-ilpum", "food-neopttak", "food-oga", "food-anae")   # 都在首尔西边，方向相反，不点名；卡保留
D4_LUNCH_CITY = ("food-teien", "food-tamai", "food-hikarimono", "food-tawa", "food-hamru", "food-hibari")


def check_d4_lunch(page, src):
    """第 40 项（2027-01-01 用户：「smob换这家」「草莓换这家」后）：1/6 在首尔东边（河南市 → 两水里），午餐不准点名西边与市区的店，
    要点名离 Super Park 最近的 3 家烤肉＋用户挑的 Morak、Roi（「餐厅2,3加」）；没点名的卡保留。
    食事这家 Naver 与 Google 的周三时间不一样，卡上两种说法要并列。"""
    bad = []
    d = re.search(r'<div class="day" data-date="2027-01-06".*?(?=<div class="day" data-date="2027-01-07")', src, re.S)
    lunches = lunch_events(d.group(0)) if d else []
    if len(lunches) != 1:
        return [f"{page}: D4（1/6）找不到唯一的午餐站点，第 40 项检查失效"]
    l4 = line_of(src, d.start())
    sp = re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', lunches[0].group(3), re.S)
    for lang, text in (("中文", sp.group(1)), ("英文", sp.group(2))):
        ids = set(re.findall(r'href="#(food-[a-z]+)"', text))
        for cid in D4_LUNCH_CITY + D4_LUNCH_AWAY:
            if cid in ids:
                bad.append(f"{page}:{l4}  D4 午餐（{lang}）不准点名 #{cid}（跟 Super Park、两水里方向相反）")
        for cid in D4_LUNCH_NEW:
            if cid not in ids:
                bad.append(f"{page}:{l4}  D4 午餐（{lang}）要点名 #{cid}")
    for cid in D4_LUNCH_CITY + D4_LUNCH_AWAY:
        if f'<div class="evt" id="{cid}"' not in src:
            bad.append(f"{page}: {cid} 的餐厅卡要保留（别的日子还会用到）")
    m = re.search(r'<div class="evt" id="food-shokuji".*?\n</div>\n</div>', src, re.S)
    for need in ("Naver 写 11:00–21:00", "Google 写只开 17:00–21:00、23:00–00:00", "Naver says 11:00–21:00", "Google says it opens only 17:00–21:00 and 23:00–00:00"):
        if not m or need not in m.group(0):
            bad.append(f"{page}: food-shokuji 周三时间两种说法要并列，缺「{need}」")
    return bad


APP_URL = "https://jarixhew-bit.github.io/skills-github-pages/seoul-trip/"
# Naver 业态类别 → 餐厅分组 id（2026-11-21：用户指出分组混乱，分组一律以 Naver 店家页的类别为准）
CAT_GROUP = {
    "육류,고기요리": "bbq", "돼지고기구이": "bbq", "고기요리": "bbq", "소고기구이": "bbq",
    "일식당": "jp", "장어요리": "jp", "초밥,롤": "jp",
    # 2026-12-05 用户：「拉面 拌面 荞麦面 炸猪排这些 不要」——돈가스／일본식라면／우동,소바 从对照表拿掉，
    # 这类店再进快照会先在这里红（另见第 17 项 check_no_cheap_noodles）
    # 2026-11-21 用户：日本料理统一成一组——居酒屋、烤鸡串都归「日本料理」
    "이자카야": "jp",
    "꼬치": "jp", "닭꼬치": "jp", "야키토리": "jp",
    # 2026-12-05 rv.1 新增 28 家里出现的类别
    "정육식당": "bbq",
}


def card_blocks(src):
    """每个 .links 区块（Google 按钮在内）→ (在 src 里的位置, google href, 区块内容)。"""
    for m in re.finditer(r'<div class="links">(.*?)</div>', src, re.S):
        g = re.search(r'<a class="btn-map" href="([^"]+)"', m.group(1))
        if g:
            yield m, g.group(1), m.group(1)


def check_naver(page, src):
    """Naver 按钮（2026-11-21 改版）：每张有 naver_id 的卡 = 一颗「导航」launchApp/route ＋ 一颗中文菜单／介绍 m.place ?locale=zh_CN。
    旧写法 map.naver.com/p/entry/place/<id> 会丢掉语言参数（iPhone 跳 m.place 韩文页、Android 落到「请安装 App」页），页面里一处都不准再有。"""
    import html as H
    from urllib.parse import urlparse, parse_qs, unquote
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    bad = []
    seen = 0
    for m in re.finditer(r"map\.naver\.com/[^\"\s<>]*", src):
        bad.append(f"{page}:{line_of(src, m.start())}  不准再用 map.naver.com 链接（会丢语言参数、只显示韩文）：{m.group(0)[:70]}")
    food_a = src.find('<section id="food">')
    food_b = src.find('<section id="fun">')
    for m, g, blk in card_blocks(src):
        ln = line_of(src, m.start())
        info = snap.get(g) or {}
        navs = re.findall(r'<a class="btn-map btn-map-naver" href="(https://nmap\.place\.naver\.com/launchApp/route\?[^"]*)"', blk)
        menus = re.findall(r'<a class="btn-map btn-map-naver" href="(https://m\.place\.naver\.com/[^"]*)"([^>]*)>', blk)
        nid = info.get("naver_id")
        if not nid:
            if navs or menus or "btn-map-naver" in blk:
                bad.append(f"{page}:{ln}  快照里这个地点没有 naver_id，却放了 Naver 按钮")
            continue
        seen += 1
        title = info.get("title")
        if len(navs) != 1:
            bad.append(f"{page}:{ln}  「{title}」要恰好一颗 Naver 导航（launchApp/route），实际 {len(navs)} 颗")
        else:
            q = parse_qs(urlparse(H.unescape(navs[0])).query)
            one = lambda k: (q.get(k) or [""])[0]
            if one("did") != nid:
                bad.append(f"{page}:{ln}  「{title}」导航 did={one('did')} 与快照 naver_id {nid} 不一致")
            try:
                lat, lng = float(one("dlat")), float(one("dlng"))
                if not (36.5 <= lat <= 38.5 and 126.0 <= lng <= 128.0):
                    bad.append(f"{page}:{ln}  「{title}」导航坐标 {lat},{lng} 不在首尔一带")
                if str(lat) != str(float(info.get("naver_lat", "x") or 0)) or str(lng) != str(float(info.get("naver_lng", "x") or 0)):
                    bad.append(f"{page}:{ln}  「{title}」导航坐标 {lat},{lng} 与快照 {info.get('naver_lat')},{info.get('naver_lng')} 不一致")
            except ValueError:
                bad.append(f"{page}:{ln}  「{title}」导航缺 dlat/dlng 或不是数字：{navs[0][:90]}")
            if one("path") != "route" or one("type") != "place":
                bad.append(f"{page}:{ln}  「{title}」导航缺 path=route&type=place")
            if one("appname") != APP_URL:
                bad.append(f"{page}:{ln}  「{title}」导航 appname 不是本手册网址（官方要求移动网页填网页 URL）")
            if one("dname") != info.get("naver_title"):
                bad.append(f"{page}:{ln}  「{title}」导航 dname={one('dname')!r} 与 Naver 店名 {info.get('naver_title')!r} 不一致")
        if len(menus) != 1:
            bad.append(f"{page}:{ln}  「{title}」要恰好一颗 m.place 中文菜单／介绍，实际 {len(menus)} 颗")
        else:
            href, attrs = menus[0]
            in_food = food_a < m.start() < food_b
            want = (f"https://m.place.naver.com/restaurant/{nid}/menu/list?locale=zh_CN" if in_food
                    else f"https://m.place.naver.com/place/{nid}/home?locale=zh_CN")
            if href != want:
                bad.append(f"{page}:{ln}  「{title}」菜单／介绍链接应为 {want}，实际 {href}")
            if "data-naver-locale" not in attrs:
                bad.append(f"{page}:{ln}  「{title}」菜单／介绍链接缺 data-naver-locale（切英文时 locale 不会换）")
        if info.get("naver_status") == "open":
            pass
        elif info.get("naver_status") == "unknown" and info.get("naver_note"):
            pass
        else:
            bad.append(f"{page}:{ln}  「{title}」Naver 状态 {info.get('naver_status')} 不是 open")
    if seen == 0:
        bad.append(f"{page}: 找不到任何带 Naver 的卡，检查本身失效")
    # 语言切换要把 locale 在 zh_CN 与 en 之间换
    if not re.search(r"a\[data-naver-locale\][\s\S]{0,200}locale=[\s\S]{0,80}zh_CN[\s\S]{0,40}'en'|a\[data-naver-locale\][\s\S]{0,260}'en'[\s\S]{0,120}zh_CN", src):
        bad.append(f"{page}: applyLang 里没有切换 a[data-naver-locale] 的 locale（zh_CN ↔ en）")
    return bad


def check_groups(page, src):
    """餐厅分组以 Naver 店家页的业态类别为准（2026-11-21 用户抓到：日本料理组混了居酒屋、居酒屋组混了烤鸡串）。
    ① 每张餐厅卡所在分组 = 快照 food_group；② food_group 必须等于 Naver 类别对应的分组（CAT_GROUP），
    有 group_override_note（写明为什么偏离）才放行；③ 每组标题的数字 = 该组卡片数。"""
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    a = src.find('<section id="food">')
    b = src.find('<section id="fun">')
    if a < 0 or b < 0:
        return [f"{page}: 找不到 #food／#fun 区块"]
    fs = src[a:b]
    bad, count, head = [], {}, {}
    gid = None
    for m in re.finditer(r'<div class="grp" id="grp-([a-z]+)"><span class="cn">[^<]*?（(\d+) 家）</span><span class="en">[^<]*?\((\d+)\)</span>|'
                         r'<div class="evt" id="(food-[a-z]+)"[^>]*>.*?<a class="btn-map" href="([^"]+)"', fs, re.S):
        if m.group(1):
            gid = m.group(1)
            if gid not in set(CAT_GROUP.values()):
                bad.append(f"{page}:{line_of(src, a + m.start())}  分组 grp-{gid} 不在允许的分组里（{sorted(set(CAT_GROUP.values()))}；日料不再拆居酒屋／烤鸡串）")
            if gid in head:
                bad.append(f"{page}:{line_of(src, a + m.start())}  分组 grp-{gid} 重复出现")
            head[gid] = (int(m.group(2)), int(m.group(3)), a + m.start())
            count[gid] = 0
            continue
        ln = line_of(src, a + m.start())
        if gid is None:
            bad.append(f"{page}:{ln}  {m.group(4)} 不在任何分组下")
            continue
        count[gid] += 1
        info = snap.get(m.group(5)) or {}
        if info.get("food_group") != gid:
            bad.append(f"{page}:{ln}  「{info.get('title')}」放在分组 {gid}，快照记录应在 {info.get('food_group')}（Naver 类别 {info.get('naver_category')}）")
        want = CAT_GROUP.get(info.get("naver_category"))
        if want is None and info.get("group_override_note") and info.get("food_group") == gid:
            pass   # 类别太宽（如「한식」）没法进对照表：快照里写明理由（group_override_note）才放行
        elif want is None:
            bad.append(f"{page}:{ln}  「{info.get('title')}」Naver 类别 {info.get('naver_category')!r} 不在 CAT_GROUP 对照表里，先补表（或在快照写 group_override_note 说明为什么放这组）")
        elif want != info.get("food_group") and not info.get("group_override_note"):
            bad.append(f"{page}:{ln}  「{info.get('title')}」Naver 类别 {info.get('naver_category')} 属于 {want}，却放在 {info.get('food_group')}（要偏离就在快照写 group_override_note）")
    for g, (n_cn, n_en, pos) in head.items():
        if not (n_cn == n_en == count[g]):
            bad.append(f"{page}:{line_of(src, pos)}  分组 {g} 标题写 {n_cn}／{n_en} 家，实际 {count[g]} 张卡")
    if not head:
        bad.append(f"{page}: 找不到任何餐厅分组（<div class=\"grp\" id=\"grp-…\">），检查本身失效")
    return bad


EVENT_PLACE_URLS = (  # 已移除的 10 张限时活动卡的 Google 地点链接（乐天塔圣诞市集、MMCA、天空展望台、首尔广场溜冰场、光化门广场、清溪广场、石村湖、新世界、DDP）
    "https://maps.google.com/?cid=12388013674260724962", "https://maps.google.com/?cid=18118236120373634053",
    "https://maps.google.com/?cid=810020976584264516", "https://maps.google.com/?cid=9968758647177928202",
    "https://maps.google.com/?cid=16813526255109441016", "https://maps.google.com/?cid=11078085661269842013",
    "https://maps.google.com/?cid=12195782186001824878", "https://maps.google.com/?cid=15514116798790100068",
    "https://maps.google.com/?cid=6639054745590107100",
)


def check_events(page, src):
    """限时活动区已移除（2026-12-21，用户：「把限时活动都移除」）：整本不准再有 #events 区块、ev-* 卡、顶部目录的「活动」入口、
    指向 #ev-* 的链接；两份快照（seoul-place-status.json／seoul-drive-times.json）里也不准留那 10 张卡的条目。
    原来（2026-11-21）这里要求活动区齐全，现在反过来——对移除前的页面跑红、移除后绿。"""
    bad = []
    for m in re.finditer(r'<section id="events"|href="#events"|id="ev-[a-z]+"|href="#ev-[a-z]+"|data-sec="events"', src):
        bad.append(f"{page}:{line_of(src, m.start())}  限时活动区已移除，页面里不准再有：{m.group(0)}")
    for u in EVENT_PLACE_URLS:
        for m in re.finditer(re.escape(u) + r'(?!\d)', src):
            bad.append(f"{page}:{line_of(src, m.start())}  限时活动的地点链接不准留在页面里：{u}")
    for pth in (SNAP, DRIVE_JSON):
        if os.path.exists(pth):
            d = json.load(open(pth, encoding="utf-8"))
            d = d.get("places", d)
            for u in EVENT_PLACE_URLS:
                if u in d:
                    bad.append(f"{os.path.basename(pth)}  限时活动卡的快照条目要一并删掉：{u}")
            for k, v in d.items():
                if isinstance(v, dict) and str(v.get("id", "")).startswith("ev-"):
                    bad.append(f"{os.path.basename(pth)}  还有 ev-* 条目：{v.get('id')}")
    return bad


LUNCH_DAYS = range(3, 8)           # 1/3–1/7
MART_DINNER_OK = re.compile(r"超市买晚餐|[Ss]upermarket for dinner")
DINNER_RE = re.compile(r"晚餐|晚饭|晚市|宵夜|夜宵|[Dd]inner|[Ss]upper")
FLIGHT_RE = re.compile(r"机上|航班|飞机|[Ii]n-?flight|on board|onboard|on the plane")


def plain(s):
    return re.sub(r"<[^>]+>", "", s)


def lunch_ok(open_h, end_h, window=(12.5, 13.5)):
    return open_h <= window[0] and end_h >= window[1]


# 「当天中午有开」要覆盖的时段（用户 2026-12-09：「那个餐厅推荐你也要看一下午休时间」——他说爱宝、乐天世界 13–14 点离园、最晚 15 点，
# 所以 1/4（爱宝）、1/5（乐天世界）的午餐落在大约 13:00–16:00，很多店 14:30／15:00 就进午休、最后点餐更早）：
#   1/4、1/5：13:00–15:30 都要能点餐（开门 ≤13:00，午休或收档 ≥15:30）；其余日子照旧 12:30–13:00（lunch_ok 的默认窗口）。
LUNCH_WINDOW_DEFAULT = (12.5, 13.5)
LUNCH_WINDOW_BY_DAY = {4: (13.0, 15.5), 5: (13.0, 15.5)}
# 午餐点名（D2／D3 时间轴那一条）比筛选更严：13:00–16:00 不进午休，最后点餐不早于 15:30
NAMED_NO_BREAK_UNTIL = 16.0
NAMED_LAST_ORDER_MIN = 15.5
# 例外（2026-12-09，用户：把 Yangsando、Mike 两家日料放回 1/4 午餐）：名字后面紧跟「（15:00 前点餐）」／" (order before 15:00)" 标注的店，
# 午休起点 ≥15:00（或不午休）、最后点餐 ≥15:00 就放行——读者看到标注就知道要在 15:00 前点；午休早于 15:00 的店仍然红，标了也没用。
EARLY_ORDER_UNTIL = 15.0
# 2027-01-01 起也认「14:30 前点餐」（Mike 平日午餐 14:30 就停止点餐，Naver 重抓时发现）
EARLY_CN = r"(?: \d+ 分钟)?（(?:15:00|14:30) 前点餐）"
EARLY_EN = r"(?: \d+ min)? \(order before (?:15:00|14:30)\)"


def early_order_ids(src):
    """{日期(4／5): {餐厅卡 id}}：D2（1/4）、D3（1/5）午餐站点里，中英两边名字链接后面都紧跟「15:00 前点餐」标注的店。"""
    res = {}
    for n, dd in ((2, 4), (3, 5)):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{n}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not m:
            continue
        lunches = lunch_events(m.group(1))
        if len(lunches) != 1:
            continue
        sp = re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', lunches[0].group(3), re.S)
        if not sp:
            continue
        cn = set(re.findall(r'<a href="#(food-[a-z]+)">[^<]*</a>' + EARLY_CN, sp.group(1)))
        en = set(re.findall(r'<a href="#(food-[a-z]+)">[^<]*</a>' + EARLY_EN, sp.group(2)))
        res[dd] = cn & en
    return res


def early_days_of(early, cid):
    return {dd for dd, ids in early.items() if cid in ids}


def _hm(h, m):
    return int(h) + int(m) / 60


def hours_by_day(hours):
    """把卡上的营业时间字串（；分段）解析成 {日: 信息}。信息 = 'closed'（公休）、None（解析不了）或
    dict(open, close, brk（午休起止或 None）, lo（最后点餐，小数小时，跨午夜已 +24；没写是 None）)。"""
    res = {}
    for seg in hours.split("；"):
        seg = seg.strip()
        m = re.match(r"1/(\d+)(?:–1/(\d+))?", seg)
        if not m:
            continue
        d1 = int(m.group(1))
        d2 = int(m.group(2) or m.group(1))
        if "公休" in seg:
            val = "closed"
        else:
            t = re.search(r"(\d{1,2}):(\d{2})–(次日 )?(\d{1,2}):(\d{2})", seg)
            if not t:
                val = None
            else:
                o = _hm(t.group(1), t.group(2))
                c = _hm(t.group(4), t.group(5)) + (24 if t.group(3) else 0)
                b = re.search(r"午休 (\d{1,2}):(\d{2})–(\d{1,2}):(\d{2})", seg)
                lo = re.search(r"最后点餐 (\d{1,2}):(\d{2})", seg)
                lov = None
                if lo:
                    lov = _hm(lo.group(1), lo.group(2))
                    if lov < o:
                        lov += 24
                val = {"open": o, "close": c, "brk": (_hm(b.group(1), b.group(2)), _hm(b.group(3), b.group(4))) if b else None, "lo": lov}
        for d in range(d1, d2 + 1):
            res[d] = val
    return res


def lunch_days_from_hours(hours, legacy=False, early_days=()):
    """把卡上的营业时间字串解析成 {日: True/False/None}；None = 解析不了。
    窗口按日期不同（见 LUNCH_WINDOW_BY_DAY）：1/4、1/5 用 13:00–15:30，其余日子 12:30–13:00。
    legacy=True 时所有日子都用旧窗口，只回答「这家店中午有没有营业」（check_lunch_only 的『午餐不营业』标注靠它，
    那是店本身的属性，不该因为爱宝／乐天世界玩得久就把午休 15:00 的店标成『午餐不营业』）。
    early_days：这家店在 D2／D3 午餐站点里被标了「15:00 前点餐」的那些日子（见 early_order_ids），当天窗口放宽成 13:00–15:00
    （午休不早于 15:00 就算数）；没标的店不沾光，照 13:00–15:30。"""
    res = {}
    for d, v in hours_by_day(hours).items():
        if v == "closed":
            res[d] = False
        elif v is None:
            res[d] = None
        else:
            end = v["brk"][0] if v["brk"] else v["close"]
            if not v["brk"] and v["lo"] is not None:
                end = min(end, v["lo"])
            win = LUNCH_WINDOW_DEFAULT if legacy else LUNCH_WINDOW_BY_DAY.get(d, LUNCH_WINDOW_DEFAULT)
            if not legacy and d in early_days:
                win = (win[0], EARLY_ORDER_UNTIL)
            res[d] = lunch_ok(v["open"], end, win)
    return res


def check_lunch_only(page, src):
    bad = []
    # ① 逐日时间轴里不得有晚餐建议
    a = src.find('<section id="itinerary">')
    b = src.find("</section>", a)
    if a < 0 or b < 0:
        return [f"{page}: 找不到 #itinerary，检查本身失效"]
    for i, ln in enumerate(src[a:b].split("\n")):
        # 2026-12-08 用户：「他们晚餐都会去超市买」——每天时间轴末尾有一行「傍晚 · 超市买晚餐 → 回酒店」，
        # 只放行这一种写法（中「超市买晚餐」／英 Supermarket for dinner），其余晚餐字样照拦（餐厅晚餐建议仍然不排）
        txt = MART_DINNER_OK.sub("", plain(ln))
        if DINNER_RE.search(txt) and not FLIGHT_RE.search(txt):
            bad.append(f"{page}:{line_of(src, a) + i}  逐日里出现晚餐建议（本团只吃午餐）：{DINNER_RE.search(txt).group(0)}")
    # ② 餐厅区
    fa = src.find('<section id="food">')
    fb = src.find("</section>", fa)
    if fa < 0 or fb < 0:
        return bad + [f"{page}: 找不到 #food，检查本身失效"]
    food = src[fa:fb]
    intro = re.search(r'<div class="note amber">(.*?)</div>', food, re.S)
    if not intro or "只吃午餐" not in intro.group(1) or "lunch" not in intro.group(1).lower():
        bad.append(f"{page}:{line_of(src, fa)}  餐厅区开头缺「本团只吃午餐」中英说明")
    # ③ 每张餐厅卡
    n = 0
    for m in re.finditer(r'<div class="evt" id="(food-[^"]+)"[^>]*>(.*?)\n</div>\n</div>', food, re.S):
        n += 1
        cid, blk = m.group(1), m.group(2)
        ln = line_of(src, fa + m.start())
        dm = DINNER_RE.search(plain(blk))
        if dm:
            bad.append(f"{page}:{ln}  {cid} 卡片说明里有「{dm.group(0)}」，要改成午餐角度")
        h = re.search(r"<strong>营业时间：</strong>(.*?)<br>", blk)
        if not h:
            bad.append(f"{page}:{ln}  {cid} 没有营业时间，无法确认有午餐")
            continue
        days = lunch_days_from_hours(h.group(1), legacy=True)
        miss = [d for d in LUNCH_DAYS if d not in days or days[d] is None]
        if miss:
            bad.append(f"{page}:{ln}  {cid} 营业时间解析不出 1/{miss[0]} 等日子：{h.group(1)[:60]}")
            continue
        ok = [d for d in LUNCH_DAYS if days[d]]
        if len(ok) < 3:
            bad.append(f"{page}:{ln}  {cid} 1/3–1/7 只有 {len(ok)} 天有午餐时段（要 ≥3 天；只开晚上的店不放）：{h.group(1)[:70]}")
        elif len(ok) < len(LUNCH_DAYS) and not ("午餐不营业" in blk and "No lunch" in blk):
            no = "、".join(f"1/{d}" for d in LUNCH_DAYS if not days[d])
            bad.append(f"{page}:{ln}  {cid} 部分日子（{no}）没有午餐时段，卡上要标「午餐不营业／No lunch」")
    if n == 0:
        bad.append(f"{page}: 找不到任何餐厅卡，检查本身失效")
    return bad


def check_day00(page, src):
    """1/2 出发日：#day00 存在、日期对、09:00 金边家里出发、航班卡引用、导航 D0 chip、不写用餐建议。"""
    bad = []
    m = re.search(r'<div class="day" data-date="([^"]*)" id="day00">(.*?)(?=\n<div class="day" )', src, re.S)
    if not m:
        return [f'{page}: 找不到 #day00（1/2 出发日；用户要求写早上 9 点金边家里出发）']
    ln = line_of(src, m.start())
    if m.group(1) != "2027-01-02":
        bad.append(f"{page}:{ln}  #day00 的 data-date 应为 2027-01-02，实际 {m.group(1)!r}")
    body = m.group(2)
    if not any(l.startswith('<div class="ev') and '<div class="t">09:00</div>' in l and "金边家里出发" in l for l in body.split("\n")):
        bad.append(f"{page}:{ln}  #day00 缺「09:00 金边家里出发」时间轴站点")
    for fid in ("fl-cx608", "fl-cx426"):
        if f'id="{fid}"' not in src:
            bad.append(f"{page}: #flights 里缺登机牌卡 id={fid}")
        if f'href="#{fid}"' not in body:
            bad.append(f"{page}:{ln}  #day00 没有引用航班卡 #{fid}（不要重复整张卡，用页内链接）")
    if "class=\"bpass\"" in body:
        bad.append(f"{page}:{ln}  #day00 里不要重复整张登机牌卡，改用页内链接")
    if not re.search(r'<a data-date="2027-01-02" href="#day00">\s*<span class="d">D0</span>', src):
        bad.append(f"{page}: 顶部 daystrip 缺 D0 chip（data-date=2027-01-02 href=#day00）")
    elif src.find('href="#day00"') > src.find('href="#day01"'):
        bad.append(f"{page}: D0 chip 要排在 D1 之前")
    if re.search(r'<div class="dayfoot">', body) or DINNER_RE.search(plain(body)):
        bad.append(f"{page}:{ln}  #day00 不写用餐建议（1/2 不排餐，更不能有晚餐）")
    if "1/2（六）从金边出发的两段航班见" in src:
        bad.append(f"{page}: D1 里还留着「1/2（六）从金边出发…」旧说明，应删除（出发日已写在 #day00）")
    return bad


D1_DEPART_T = '<span class="cn">睡饱后</span><span class="en">After a good sleep</span>'


def check_depart_time(page, src):
    """D2–D5 从酒店出发的站点一律 10:00（私人团，用户 2026-11-21）；D1–D5 各至少一个出发站点；私人团提示恰一处。
    D1（1/3）例外（2026-12-09 老板同意 1/3、1/5 对调，用户：「3 号睡够了再去，当天轻松一点」）：凌晨 03:10 才到酒店（2027-01-01 起先去便利店），
    出发站点的时间栏写「睡饱后／After a good sleep」，不写死 10:00。"""
    bad = []
    seen = set()
    for m in re.finditer(r'<div class="day" data-date="[^"]*" id="day0([1-5])">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S):
        d = int(m.group(1))
        body = m.group(2)
        for ev in re.finditer(r'<div class="ev[^"]*"><div class="t">(.*?)</div><h4>(.*?)</h4>', body, re.S):
            title = re.sub(r'<[^>]+>', '', ev.group(2))
            if "机场" in title or "金边" in title:
                continue
            if re.search(r'出发|Depart|Leave for', title):
                seen.add(d)
                t = re.sub(r'<[^>]+>', '', ev.group(1)).strip()
                if d == 1:
                    if ev.group(1) != D1_DEPART_T:
                        bad.append(f"{page}:{line_of(src, m.start(2) + ev.start())}  D1 出发站点时间栏要写「睡饱后／After a good sleep」（凌晨才到酒店，不写死 10:00），实际 {t!r}")
                elif t != "10:00":
                    bad.append(f"{page}:{line_of(src, m.start(2) + ev.start())}  D{d} 从酒店出发站点时刻是 {t!r}，应为 10:00（私人团每天 10:00 出发）")
        for x in re.finditer(r'(\d\d:\d\d)\s*出发|(?:leave|set off|depart) at (\d\d:\d\d)', re.sub(r'<[^>]+>', '', body), re.I):
            t = x.group(1) or x.group(2)
            if t != "10:00" or d == 1:
                bad.append(f"{page}:{line_of(src, m.start())}  D{d} 文字里还写着 {t} 出发，应为 10:00")
    for d in (1, 2, 3, 4, 5):
        if d not in seen:
            bad.append(f"{page}: D{d} 缺「10:00 出发」时间轴站点")
    for tag in ("私人团，时间可自行调整", "Private group: times are flexible"):
        n = src.count(tag)
        if n != 1:
            bad.append(f"{page}: 「{tag}」应在逐日区出现恰好 1 次，实际 {n} 次")
    return bad


import math

# 逐日吃饭栏：日 → (当天日期 1/N, 距离基准点在快照里的 title, 直线距离上限公里)
# 2026-12-05 旅行社 rv.1：酒店换成 Sofitel（蚕室），1/3 蚕室、1/4 爱宝周边、1/5 Galaxy 周边、1/6 高阳、1/7 The Hyundai Seoul，五天都有午餐店
# 2026-12-05 用户：「是的请你放大距离，有包车不怕」——五天上限统一放大到直线 12 公里（原 3／5／5／5／3）；
# 车程分钟数没有逐个基准点的 OSRM 数据（drive-times 只算了酒店出发），所以范围只写直线距离、不写车程
# 2026-12-05 用户：1/4 上午爱宝、下午 Starfield 水原——所以 1/4 有两个基准点，一家店只要离其中任何一个在上限内就算「离当天行程近」，
# 距离取两者较近的那个（양산도 分当离爱宝 11.3、미케 离 Starfield 水原 5.2 才都排得进 1/4）。基准点因此是「一组快照 title」，不是单个。
# Starfield 水原的坐标取自 #d2-suwon 站点的快照（title 是 Google 的韩文名）。
HOTEL_TITLE = "Sofitel Ambassador Seoul"
PILL5_NAME = ("乐天世界一带", "around Lotte World")
SUWON_TITLE = "별마당 도서관 수원 스타필드"
# 2026-12-22 用户：「1,2做」——1/6 午餐往草莓园方向找，基准是 SMOB 与草莓农场两个、取较近的（做法照 1/4）
BERRY_TITLE = "Yansuri"   # 2027-01-01 用户换农场：양수리딸기체험농장（杨平两水里）；Google 上的店名就写 Yansuri
# 2026-12-09 老板同意 1/3（日）与 1/5（二）对调：1/3 去 Galaxy（基准点 Galaxy Robot Park），1/5 整天乐天世界（基准点是酒店，乐天世界就在酒店旁）
MEAL_REF = {1: (3, ("Galaxy Robot Park",), 12.0), 2: (4, ("Everland", SUWON_TITLE), 15.0), 3: (5, (HOTEL_TITLE,), 12.0),
            4: (6, ("Vaunce Super Park Hanam", BERRY_TITLE), 12.0), 5: (7, ("The Hyundai Seoul",), 12.0)}
# 日期钮上给人看的基准点名称（data-ref-cn／data-ref-en）：单个基准点只要求名称对得上，1/4 两个基准点要写成「爱宝或 Starfield 水原」
REF_LABEL = {5: PILL5_NAME,
             4: ("爱宝或 Starfield 水原", "Everland or Starfield Suwon"),
             6: ("Super Park 或草莓园", "Super Park or the strawberry farm")}


# 午餐筛选区的说明小字（2026-12-05 用户读不懂旧句「距离按酒店 Sofitel Ambassador Seoul 计算（直线距离）」，改成这两句；两边都是静态 HTML，脚本不改写它）
LF_NOTE_CN = "「离当天行程近」按当天要去的地方挑（1/4 按爱宝或 Starfield 水原、1/6 按 Super Park 或草莓园，哪边近算哪边）。每家写的车程，是从当天上午的景点开过去的时间，没算塞车。1/4、1/5 玩到 13:00–14:00 才离园吃午餐，14:00 前后就午休的店不列入。"
LF_NOTE_EN = "“Near that day’s plan” is picked by the places you go that day (on 4 Jan, from Everland or Starfield Suwon; on 6 Jan, from Super Park or the strawberry farm; whichever is closer). The drive shown for each place is from that morning’s sight, without traffic. On 4 and 5 Jan you leave the park at 13:00–14:00 and eat after that, so places that close for a break at around 14:00 are left out."


def min_km(refs, info, by_title):
    """info 离一组基准点（快照 title）里最近那个的直线公里；任何一个基准点缺坐标就回 None。"""
    ds = []
    for t in refs:
        r = by_title.get(t)
        if not r or not r.get("naver_lat") or not info or not info.get("naver_lat"):
            return None
        ds.append(haversine((float(r["naver_lat"]), float(r["naver_lng"])), (float(info["naver_lat"]), float(info["naver_lng"]))))
    return min(ds)


def haversine(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def check_meals(page, src):
    """时间轴上的午餐站点只引用现有餐厅卡：锚点存在、当天午餐有开、与当天主要地点直线距离在上限内（见文件头第 8 项）。
    （2026-12-08 起「吃饭」栏 .dayfoot 已拿掉，这些规则改查时间轴那一条「午餐」；距离与营业时间只写在餐厅卡上，
    站点里不再写「直线约 X 公里」，所以不再核对页面上写的公里数，只核对算出来的距离在上限内。）"""
    snap = json.load(open(SNAP, encoding="utf-8"))
    by_title = {v["title"]: v for v in snap.values()}

    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    cards = {}
    early = early_order_ids(src)
    for m in re.finditer(r'<div class="evt" id="(food-[a-z]+)"[^>]*>(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        blk = m.group(2)
        g = re.search(r'class="btn-map" href="([^"]+)"', blk)
        h = re.search(r"<strong>营业时间：</strong>(.*?)<br>", blk)
        cards[m.group(1)] = (snap.get(g.group(1)) if g else None, lunch_days_from_hours(h.group(1), early_days=early_days_of(early, m.group(1))) if h else {})
    bad = []
    for d in range(0, 7):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{d}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not m:
            bad.append(f"{page}: 找不到 #day0{d}，午餐站点检查失效")
            continue
        ln = line_of(src, m.start())
        lunches = lunch_events(m.group(1))
        if d in (0, 6):
            if lunches or 'class="dayfoot"' in m.group(1):
                bad.append(f"{page}:{ln}  D{d} 不放午餐站点／用餐栏（出发日／回程日不排用餐）")
            continue
        if len(lunches) != 1:
            bad.append(f"{page}:{ln}  D{d} 时间轴要有且只有一个「午餐」站点，实际 {len(lunches)} 个")
            continue
        spans = re.findall(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', lunches[0].group(3), re.S)
        if not spans:
            bad.append(f"{page}:{ln}  D{d} 午餐站点缺中英文字")
            continue
        cn, en = spans[0]
        a_cn, a_en = set(re.findall(r'href="#(food-[a-z]+)"', cn)), set(re.findall(r'href="#(food-[a-z]+)"', en))
        if a_cn != a_en:
            bad.append(f"{page}:{ln}  D{d} 午餐站点中英两侧引用的餐厅不一致：{sorted(a_cn)} vs {sorted(a_en)}")
        if not a_cn:
            bad.append(f"{page}:{ln}  D{d} 午餐站点没有引用任何餐厅卡（href=\"#food-…\"）")
        day_n, ref_titles, limit = MEAL_REF[d]
        ref_title = "／".join(ref_titles)
        if any(t not in by_title for t in ref_titles):
            bad.append(f"{page}: 快照里找不到基准点 {ref_title}")
            continue
        for mm in re.finditer(r'href="#(food-[a-z]+)"', cn):
            cid = mm.group(1)
            if cid not in cards:
                bad.append(f"{page}:{ln}  D{d} 引用的 #{cid} 不是页面现有的餐厅卡")
                continue
            info, days = cards[cid]
            name = (info or {}).get("title", cid)
            if days.get(day_n) is not True:
                bad.append(f"{page}:{ln}  D{d}（1/{day_n}）引用 {cid}，但卡上营业时间在那天没有午餐时段")
            if not info or not info.get("naver_lat"):
                bad.append(f"{page}:{ln}  D{d} 引用 {cid} 快照没有 Naver 坐标，算不了距离")
                continue
            km = min_km(ref_titles, info, by_title)   # 1/4 有两个基准点，取较近的
            if km > limit:
                bad.append(f"{page}:{ln}  D{d} 引用 {cid}（{name}）离当天基准点 {ref_title} 直线 {km:.1f} 公里，超过上限 {limit:g} 公里（别排太远的店）")
    return bad


# 逐日时间轴里的「午餐」站点：<div class="ev"><div class="t">…</div><h4>午餐 …</h4><div class="s">…</div></div>
LUNCH_EV_RE = re.compile(r'<div class="ev[^"]*"><div class="t">(.*?)</div><h4>(.*?)</h4>(.*?</div></div>)', re.S)


def lunch_events(body):
    return [e for e in LUNCH_EV_RE.finditer(body) if re.search(r'午餐|Lunch', plain(e.group(2)))]


# 2026-12-08：1/3 乐天世界、1/4 爱宝两天午餐时间栏写「中午」，不写死 12:30；1/5–1/7 仍是 12:30
# 2026-12-09 老板同意 1/3、1/5 对调：1/3 是 Galaxy（午餐照旧写「中午」），乐天世界搬到 1/5（用户：乐天世界孩子会玩得久，这天也不写 12:30）——
# 所以「中午」的规则从 D1、D2 扩大到 D1、D2、D3；D4、D5 仍 12:30
MIDDAY_LUNCH_DAYS = (1, 2, 3)
MIDDAY_T = '<span class="cn">中午</span><span class="en">Midday</span>'


def check_lunch_slot(page, src):
    """午餐 12:30（用户 2026-11-21：「吃饭是12点半到1点之间 10点出发酒店 意思是10-12点这段时间要先去景点」）：
    D1–D5 各有且只有一个「午餐」时间轴站点（D3–D5 时刻 12:30；D1、D2 写「中午／Midday」，2026-12-08 起），在它之前至少一个景点站点（.stop，非出发非用餐）；
    （2026-12-05 rv.1：D1 上午 10:00 出发去 Seoul Sky，不再有「上午休息」例外）站点引用的餐厅锚点都是现有餐厅卡；D0、D6 不放午餐站点。"""
    bad = []
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    cards = set(re.findall(r'<div class="evt" id="(food-[a-z]+)"', src[fa:fb]))
    if not cards:
        return [f"{page}: 找不到餐厅卡，午餐站点检查失效"]
    for d in range(0, 7):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{d}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not m:
            bad.append(f"{page}: 找不到 #day0{d}，午餐站点检查失效")
            continue
        body = m.group(1)
        ln = line_of(src, m.start())
        lunches = [e for e in re.finditer(r'<div class="ev[^"]*"><div class="t">(.*?)</div><h4>(.*?)</h4>(.*?</div></div>)', body, re.S)
                   if re.search(r'午餐|Lunch', plain(e.group(2)))]
        if d in (0, 6):
            if lunches:
                bad.append(f"{page}:{ln}  D{d} 不放午餐站点（出发日／回程日）")
            continue
        if len(lunches) != 1:
            bad.append(f"{page}:{ln}  D{d} 时间轴要有且只有一个「午餐」站点（12:30），实际 {len(lunches)} 个")
            continue
        e = lunches[0]
        t = plain(e.group(1)).strip()
        if d in MIDDAY_LUNCH_DAYS:
            # 2026-12-08 用户：「在乐天和 everland 可能孩子会玩得较久，时间估计不会是 12 点半的，你把 12:30 拿走吧」
            if e.group(1) != MIDDAY_T:
                bad.append(f"{page}:{line_of(src, m.start(1) + e.start())}  D{d} 午餐站点时间栏要写「中午／Midday」（孩子玩得久，不写死 12:30），实际 {t!r}")
        elif t != "12:30":
            bad.append(f"{page}:{line_of(src, m.start(1) + e.start())}  D{d} 午餐站点时刻是 {t!r}，应为 12:30（这团午餐 12:30–13:00）")
        before = body[:e.start()]
        if '<div class="stop"' not in before:
            bad.append(f"{page}:{ln}  D{d} 12:30 午餐之前没有景点站点（10:00 出发后 10–12 点要先去景点）")
        cn, en = re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', e.group(3), re.S).groups()
        a_cn, a_en = set(re.findall(r'href="#([a-z0-9-]+)"', cn)), set(re.findall(r'href="#([a-z0-9-]+)"', en))
        if a_cn != a_en:
            bad.append(f"{page}:{ln}  D{d} 午餐站点中英两侧引用的锚点不一致：{sorted(a_cn)} vs {sorted(a_en)}")
        for a in sorted(a_cn):
            if a not in cards:
                bad.append(f"{page}:{ln}  D{d} 午餐站点引用的 #{a} 不是现有餐厅卡（本页不新增餐厅）")
    return bad


def check_seat_maps(page, src):
    """每张登机牌卡：.seats 文字里的「姓名 座位号」要与同卡座位图 .st.on 格子（号码＋名字）一一对应、数量相同
    （用户 2026-11-21 改座位：文字改了、座位图忘了改，要抓得住）。"""
    bad = []
    starts = [m.start() for m in re.finditer(r'<div class="bpass"', src)]
    if len(starts) != 4:
        bad.append(f"{page}: 登机牌卡应有 4 张，实际 {len(starts)} 张")
    for st in starts:
        ends = [i for i in (src.find('<div class="bp-group-label"', st + 10), src.find('<div class="note', st + 10)) if i > 0]
        blk = src[st:min(ends) if ends else st + 20000]
        ln = line_of(src, st)
        fl = re.search(r'<span class="code">CX</span>(CX \d+)', blk)
        fl = fl.group(1) if fl else "?"
        txt = {}
        for t in re.findall(r'<span class="seat">(.*?)</span>', blk):
            mm = re.match(r'(.+?) (\d+[A-Z])$', t.strip())
            if not mm:
                bad.append(f"{page}:{ln}  {fl} .seats 里「{t}」不是「姓名 座位号」格式")
                continue
            txt[mm.group(2)] = mm.group(1).split("/")[-1].strip().lower()
        smap = {}
        for no, who in re.findall(r'<b class="st on"><span class="no">(\w+)</span><span class="who">(.*?)</span></b>', blk):
            smap[no] = who.strip().lower()
        if not txt or not smap:
            bad.append(f"{page}:{ln}  {fl} 找不到座位文字或座位图高亮格，检查失效")
        elif len(txt) != len(smap) or txt != smap:
            only_t = {k: v for k, v in txt.items() if smap.get(k) != v}
            only_m = {k: v for k, v in smap.items() if txt.get(k) != v}
            bad.append(f"{page}:{ln}  {fl} 座位文字与座位图对不上：文字独有 {only_t}，座位图独有 {only_m}（改座位要两处一起改）")
    return bad


def check_ratings(page, src):
    """第 12 项：每张地点卡的 Google＋Naver 评分行与快照一致；新增三家玩乐卡与 1/4 休标注（见文件头第 12 项）。"""
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    bad, seen = [], 0
    starts = [m.start() for m in re.finditer(r'<div class="(?:evt|stop)" id="[^"]+"[^>]*>|<div class="hotel">', src)]
    for i, st in enumerate(starts):
        blk = src[st:starts[i + 1] if i + 1 < len(starts) else len(src)]
        g = re.search(r'<a class="btn-map" href="([^"]+)"', blk)
        if not g:
            continue
        seen += 1
        ln = line_of(src, st)
        # 评分只准出现在评分行：说明文字里再写一次（「Google 评分 5.0（80 条评价）」之类）会跟评分行打架
        # （2026-11-21 verifier 抓到 Pumparcade／VR Zone／钟路电玩城三处）
        for dm in re.finditer(r'<div class="desc">(.*?)</div>', blk, re.S):
            if re.search(r"Google 评分|Google rates|Google shows only|条评价|则评价、评分", dm.group(1)):
                bad.append(f"{page}:{ln}  说明文字里又写了一次评分，评分只放在 .rate 那一行")
        info = snap.get(g.group(1).replace("&amp;", "&")) or {}
        title = info.get("title", "?")
        rate = re.findall(r'<div class="rate"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', blk)
        if len(rate) != 1:
            bad.append(f"{page}:{ln}  「{title}」要恰好一行 Google＋Naver 评分（<div class=\"rate\">），实际 {len(rate)} 行")
            continue
        cn, en = rate[0]
        gr, gn = info.get("google_rating"), info.get("google_reviews")
        # Google 没有评分（google_rating 明确写 null、评价数 0，例如高阳 Fun City）：照实写「Google 未显示评分」，不是缺字段
        no_google = "google_rating" in info and gr is None and gn == 0
        if (gr is None or gn is None) and not no_google:
            bad.append(f"{page}:{ln}  「{title}」快照缺 google_rating／google_reviews")
            continue
        want_cn = "Google 未显示评分 · " if no_google else f"Google {gr}（{gn:,} 则）· "
        want_en = "Google rating not shown · " if no_google else f"Google {gr} ({gn:,}) · "
        if info.get("naver_id"):
            nn = info.get("naver_reviews")
            if nn is None or "naver_rating" not in info:
                bad.append(f"{page}:{ln}  「{title}」快照缺 naver_rating／naver_reviews")
                continue
            nr = info["naver_rating"]
            if nr is None:
                want_cn += f"Naver 未显示星级（{nn:,} 则评论）"
                want_en += f"Naver rating not shown ({nn:,} review{'' if nn == 1 else 's'})"
            else:
                want_cn += f"Naver {nr}（{nn:,} 则评论）"
                want_en += f"Naver {nr} ({nn:,} review{'' if nn == 1 else 's'})"
        else:
            want_cn += "Naver 无收录"
            want_en += "Not listed on Naver"
        if cn != want_cn:
            bad.append(f"{page}:{ln}  「{title}」中文评分行 {cn!r} 与快照应有的 {want_cn!r} 不一致")
        if en != want_en:
            bad.append(f"{page}:{ln}  「{title}」英文评分行 {en!r} 与快照应有的 {want_en!r} 不一致")
    if seen == 0:
        bad.append(f"{page}: 找不到任何地点卡，评分检查失效")
    # 新增三家（2026-11-21）
    for cid, why in (("fun-jump", "JUMP"), ("fun-vrzone", "VR Zone COEX"), ("fun-gwacheon", "国立果川科学馆")):
        m = re.search(r'<div class="evt" id="%s">' % cid, src)
        if not m:
            bad.append(f"{page}: 玩乐区缺「{why}」卡（id={cid}）")
            continue
        blk = src[m.start():src.find('<div class="evt" id="', m.end()) if src.find('<div class="evt" id="', m.end()) > 0 else len(src)]
        if cid in ("fun-jump", "fun-gwacheon"):
            if "1/4（一）休" not in blk or "Closed Mon 4 Jan" not in blk:
                bad.append(f"{page}:{line_of(src, m.start())}  「{why}」周一固定休，卡上要标「1/4（一）休」／「Closed Mon 4 Jan」")
    return bad


# ---- 13. 读者视角／包车／分享／逐日站点地图（2026-11-22）----
ASK_READER = [
    r"出发前(看|查|再看|先看|确认一下)", r"去(之前|前)(先)?(打电话|查|确认|看|问)", r"以(?!\s*\d)[^。；<，]{1,12}为准", r"请(向|自行|自己|先)[^。；<]{0,14}(确认|查|核实|咨询|询问)",
    r"建议(订位|预订|预约)", r"需(要)?订(位|票)", r"海外多半拨不通", r"请点[^。；<]{0,12}(拨打|订位|电话)", r"自行(查|确认|核实|联系)",
    r"(园内|现场|入园后)[^。；<]{0,6}(先)?看(公告|官网)", r"(看|查)(一下)?官网", r"需要跟[^。；<]{0,8}确认", r"订位电话|拨打或订位",
    r"(check|confirm|verify|look up)[^.<;]{0,40}(website|official site|before you|with the (agency|embassy))", r"check with the (agency|embassy)",
    r"booking (is )?advised|should book|book (tickets )?ahead|Book ahead", r"ticket office has the final say|go by what the agency", r"Booking phone|virtual numbers",
    r"please (check|confirm|verify|call|phone)", r"call [^.<;]{0,30}on the day",
    # 2026-11-22 verifier 补抓：给读者出主意的口吻（「可行的调法」「建议改到…」）改成直接陈述手册怎么排
    r"可行的调法|建议改到|workable swap|suggested for", r"入境前仍要|You still need to",
    # 2026-12-06：Yangsando 卡写了「本店价位要到店确认」「confirm … on arrival」漏网
    r"(到店|现场|到了)(再)?(确认|问)", r"confirm[^.<;]{0,40}on arrival",
    # 2026-12-06：1/4 上限放宽到 15 km 后，D2 仍写「超出 12 公里的范围，要关掉…才会显示」（过时且叫读者操作）
    r"超出 \d+ 公里的范围", r"beyond the \d+ km range", r"关掉「离当天行程近」才会显示",
    # 2026-12-06 用户：「读者视角看一下，不该出现的别出现」——资料来源、比对痕迹、编辑理由不准回到页面上（每一条都是当时删掉的真实写法）
    r"资料来源（", r"来源\s*(Google|Naver)", r"Naver 没有(列出|收录)", r"博客(称|说)|好几篇博客", r"另有说法", r"部分资料写", r"价位参考同品牌",
    r"官网原话", r"对照官网", r"官网目前", r"沿用原安排", r"只列离得最近", r"范围放大到", r"有资料称", r"（Naver）|Naver 注明",
    r"[Ss]ources? ?(\(|:)", r"source: (Google|Naver)", r"according to (the )?blogs", r"(several|local) blogs|[Bb]logs (say|call|describe)", r"another source|some sources say|one source says",
    r"same brand’s other branch", r"the official (site|page) (says|currently|has not|puts|lists)|official closure list|per the notice", r"only the \d+ closest", r"range widened", r"keeps the original plan",
    r"Naver (lists no|has no|notes)|\(Naver\)",
]
BANNED_TRANSPORT = r"打车|地铁|T-?money|交通卡|出租车|\btaxi\b|\bsubway\b|\bmetro\b"
def check_reader_voice(page, src):
    bad = []
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    # ② 包车
    for m in re.finditer(BANNED_TRANSPORT, body, re.I):
        bad.append(f"{page}:{line_of(body, m.start())}  全程包车，不准写「{m.group(0)}」（用户 2026-11-22：别再写打车、地铁）")
    for m in re.finditer(r"<strong>离酒店：</strong>([^<]*)", body):
        if not re.match(r"(车程约 (?:\d+ 小时(?: \d+ 分钟)?|[\d–]+ 分钟)|直线约 [\d.]+ 公里)", m.group(1)):
            bad.append(f"{page}:{line_of(body, m.start())}  「离酒店」只准写「车程约 X 分钟」或「直线约 X 公里」：{m.group(1)[:30]}")
    # ②a 2026-12-05 第二轮验收补洞（Ppyong 卡）：上面只管 <strong>离酒店：</strong> 那一行，漏了「顺路」句里写的「离酒店车程只要 5 分钟」
    #    和「离乐天世界约 1 公里」（没写直线）。统一写法：车程一律「车程约 N 分钟」（不写「只要」「仅」），公里一律「直线约 N 公里」。
    for m in re.finditer(r"车程(?:只要|仅|才)|(?:只要|仅需|仅)\s*\d+\s*分钟|[Oo]nly an? \d+-minute drive", body):
        bad.append(f"{page}:{line_of(body, m.start())}  车程写法不统一：「{m.group(0)}」（只准「车程约 N 分钟」／about N min by car，用户 2026-12-05 验收）")
    for m in re.finditer(r"约 ?\d[\d.]* ?公里", body):
        if not body[max(0, m.start() - 2):m.start()] == "直线":
            bad.append(f"{page}:{line_of(body, m.start())}  公里数没写「直线」：「{body[max(0, m.start() - 12):m.end()]}」（公里一律写直线约 N 公里，车程才写分钟；用户 2026-12-05 验收）")
    for m in re.finditer(r"(?:about|around|roughly) \d[\d.]* ?km(?![^<.;]{0,45}straight)", body):
        bad.append(f"{page}:{line_of(body, m.start())}  英文公里数没写 straight line：「{body[m.start():m.end() + 25]}」（用户 2026-12-05 验收）")
    # ②c 雪橇场说法（2026-12-06 读者视角改版：爱宝卡只写「冬季有免费雪橇场 Snow Buster（往年 12 月中开放）」；
    #    汝矣岛汉江雪橇场没排进行程，页尾「两处雪橇场…还没公布」那条整条删了，「开放日期还没公布」不准回来）
    for m in re.finditer(r"Snow Buster（2025 季|Snow Buster \(opened|开放日期还没公布|opening date has not been announced|汝矣岛汉江公园雪橇场", body):
        bad.append(f"{page}:{line_of(body, m.start())}  雪橇场写法不对：「{m.group(0)[:50]}」（爱宝卡只写「往年 12 月中开放」；没排进行程的雪橇场不写）")
    for need in ("冬季有免费雪橇场 Snow Buster（往年 12 月中开放）", "a free sledding hill, Snow Buster (usually open from mid-December)"):
        if need not in body:
            bad.append(f"{page}: 爱宝卡缺雪橇场说法「{need}」")
    # ① 叫读者自己查／去做
    plain_body = body  # 页首「出发前要确认」框已拿掉（2026-12-04），不再有放行的东西
    for pat in ASK_READER:
        for m in re.finditer(pat, plain_body, re.I):
            bad.append(f"{page}:{line_of(plain_body, m.start())}  叫读者自己去查证／去做：「{m.group(0)[:40]}」（用户 2026-11-22：要直接给结论或写现况事实）")
    # ②b 大白话（2026-12-02 用户看不懂「13 岁也不嫌幼」，要全本简单易懂）：这些压缩／行话写法不准回来
    for w in ["不嫌幼", "偏幼", "备案", "午市", "关柜", "平年值", "系留", "无对白", "口味偏牛", r"最后点餐 [0-9:]+，最后点餐"]:
        for m in re.finditer(w, plain_body):
            bad.append(f"{page}:{line_of(plain_body, m.start())}  不是大白话：「{w}」（用户要简单易懂的口语）")
    # ②d 2026-12-05 第二轮验收的大白话改写：这些行话／内部称呼不准回来（rv.1 是内部版本号，读者看到只会问「那是什么」）
    for w in [r"rv\.1", "定食", "第三方报价", "室内放养馆", "室内体感运动乐园", "体感运动", "体感", "[Mm]otion games", "[Mm]otion sports", "明洞二街", r"Gaole 机", "三家里离", "保龄球场", "周日休，1/6", "「准备中」", "评分在 4\\.2 以上的一个选择",
              "写到 12/31", "两个孩子一起玩得到", "third-party quote", "the agency itinerary rv", "with children arrive when it opens", "Gaole machines", "closest of the three",
              "距离按酒店", "Distances are measured in a straight line from the hotel"]:
        for m in re.finditer(w, body):
            bad.append(f"{page}:{line_of(body, m.start())}  不是大白话／读者看不懂：「{m.group(0)}」（2026-12-05 验收：已改成口语，不准回来；rv.1 注释里可以有、页面上不行）")
    # 第一次出现要带白话（用户 2026-12-05）：星鳗＝海鳗；蒲烧＝刷酱烤；白烧＝只撒盐烤；散寿司＝寿司饭上铺海鲜
    for need in ("星鳗（海鳗）", "蒲烧鳗鱼（刷酱烤）", "白烧鳗鱼（只撒盐烤）", "散寿司（寿司饭上铺海鲜"):
        if need not in body:
            bad.append(f"{page}: 缺白话注解「{need}」（星鳗＝海鳗；蒲烧＝刷酱烤；白烧＝只撒盐烤；散寿司＝寿司饭上铺海鲜，第一次出现时括号补上）")
    # ③ 分享按钮
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    cards = list(re.finditer(r'<div class="evt" id="(food-[a-z]+)"[^>]*>(.*?)\n</div>\n</div>', src[fa:fb], re.S)) if fa >= 0 else []
    if not cards:
        bad.append(f"{page}: 找不到餐厅卡，分享检查失效")
    for m in cards:
        if not re.search(r'<button type="button" class="btn-map btn-act" data-share onclick="shareCard\(this\)">', m.group(2)):
            bad.append(f"{page}:{line_of(src, fa + m.start())}  餐厅卡 {m.group(1)} 没有「分享」按钮（用户要每家店旁都能一键分享给导游）")
        # 分享内容要带韩文原名（给导游找店），shareCard 读 .orig；缺了分享出去就少韩文名（2026-11-22 Tokyo Saikabo 漏）
        if not re.search(r'<div class="orig">[^<]*[\uac00-\ud7a3]', m.group(2)):
            bad.append(f"{page}:{line_of(src, fa + m.start())}  餐厅卡 {m.group(1)} 缺韩文原名（.orig），分享给导游时会少韩文店名")
    # 自己找的玩乐／活动卡也要能分享（2026-11-22 用户：常常临时加旅行社没排的行程，要发给导游）
    xa, xb = src.find('<section id="fun">'), src.find('<section id="info">')
    xcards = list(re.finditer(r'<div class="evt" id="(fun-[a-z0-9]+)">(.*?)\n</div>\n</div>', src[xa:xb], re.S)) if xa >= 0 else []
    if len(xcards) < 20:
        bad.append(f"{page}: 玩乐／活动卡只找到 {len(xcards)} 张，分享检查失效")
    for m in xcards:
        if 'data-share onclick="shareCard(this)"' not in m.group(2):
            bad.append(f"{page}:{line_of(src, xa + m.start())}  玩乐／活动卡 {m.group(1)} 没有「分享」按钮（自己加的行程要能一键发给导游）")
    if "function shareCard" not in src or "navigator.share" not in src or "navigator.clipboard" not in src or "已复制，可贴给导游" not in src:
        bad.append(f"{page}: shareCard 缺 navigator.share／复制到剪贴板的退路／「已复制，可贴给导游」提示")
    for m in re.finditer(r'href="tel:|class="callnote"', src):
        bad.append(f"{page}:{line_of(src, m.start())}  不准有电话链接／订位电话说明（电话那套用户没批准）")
    # ④ 逐日站点要有地图按钮
    a = src.find('<section id="itinerary">'); b = src.find("</section>", a)
    for m in re.finditer(r'<div class="stop" id="([^"]+)">(.*?)(?=<div class="(?:stop|note|dayfoot|day)[ "]|</section>)', src[a:b], re.S):
        if '<a class="btn-map" href=' not in m.group(2):
            bad.append(f"{page}:{line_of(src, a + m.start())}  逐日站点 {m.group(1)} 没有 Google 地图按钮")
    for m in re.finditer(r'<div class="note[^"]*"[^>]*>(.*?)</div>', src[a:b], re.S):
        st = re.search(r"<strong>(.*?)</strong>", m.group(1), re.S)
        lead = re.sub(r"<[^>]+>", "", st.group(1)) if st else ""
        if re.search(r"逛|游览|参观|散步|[Ss]troll|[Vv]isit", lead) and 'href="#' not in m.group(1) and '<a class="btn-map"' not in m.group(1):
            bad.append(f"{page}:{line_of(src, a + m.start())}  「{lead[:20]}」是个要去的站点，却没链到地点卡、也没有自己的 Google 地图按钮（用户：明洞街没有地图链接吗）")
    return bad


def check_overview_nav_filter(page, src):
    """第 14 项：总览块＋手机底部导航＋餐厅午餐筛选（2026-12-04 用户看了别家版本，选方案 A：保留韩式风格、只加这三个功能）。
    ① 每张餐厅卡的 data-lunch-days ＝ 用 lunch_days_from_hours() 从卡上营业时间重算的结果（「1 月几号中午有开」，1/3–1/7），
       data-km ＝ 快照 Naver 坐标对酒店（快照里的 The Westin Josun Seoul）的 haversine 直线公里，差不超过 0.1，
       卡上若写「直线约 X 公里」也要与它一致（差不超过 0.1）；数据不准手填，这里就是对着源头重算；
    ② 总览块 #overview 夹在封面与航班之间：不放「待确认」清单（用户 2026-12-04 移除；原本是：条数＝确认框条数、每条点了跳到确认框对应那一条（#pc-N 存在、标题文字相同），
       「7 天一览」恰 7 行、链接依次指向 #day00…#day06、标题与逐日卡的标题相同，快捷按钮指向 #flights、#hotel；
    ③ 底部导航 #botnav 恰 6 个链接（今天／行程／餐厅／玩乐／超市／资讯；2026-12-08 超市独立成节后加第 6 项，botNav 高亮认得 #mart），都指向存在的 section；CSS 含 env(safe-area-inset-bottom)、
       宽屏（≥900px）隐藏、打印隐藏、body 底部留位；
    ④ 午餐筛选 #lunchFilter：1/3–1/7 五个日期钮、「当天中午有开」「离酒店 1 公里内」两个开关、「N 家符合」、
       「距离按暂定酒店 The Westin Josun 计算」中英说明，脚本用 .lf-off 隐藏（不删 DOM）并连组标题一起藏；
    ⑤ 筛选再加四项（2026-12-04，用户要求「全部用已查实的资料，不准手填猜测」）：种类钮（全部／韩式烤肉／日本料理）、
       「离当天行程近」「高评分」「评论多的排前面」三个开关。每张餐厅卡的 data-cat ＝ 所在分组（bbq／jp）；
       data-trip-km ＝ 1/3、1/5、1/6、1/7 四天各对 MEAL_REF 基准点（快照 Naver 坐标 haversine）的直线公里，差 ≤0.1、一位小数；
       data-g ＝ 卡上 Google 评分；data-nrev ＝ 卡上 Naver 评论数（无则 0）；日期钮的 data-ref-* ＝ MEAL_REF 的基准点与上限，
       1/4 爱宝园内吃饭没有基准、要有中英说明。"""
    bad = []
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    hotel = next((v for v in snap.values() if v.get("title") == HOTEL_TITLE), None)
    if not hotel or not hotel.get("naver_lat"):
        return [f"{page}: 快照里找不到酒店 {HOTEL_TITLE} 的 Naver 坐标，距离检查失效"]
    hp = (float(hotel["naver_lat"]), float(hotel["naver_lng"]))
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    n = 0
    # 筛选新增四项（2026-12-04）：种类／离当天行程近／高评分／评论数，全部对着卡面与快照重算，不准手填
    gj = src.find('<div class="grp" id="grp-jp">')
    gb = src.find('<div class="grp" id="grp-bbq">')
    by_title = {v.get("title"): v for v in snap.values()}
    early_all = early_order_ids(src)
    trip_ref = {day_n: (ref_titles, lim) for (day_n, ref_titles, lim) in MEAL_REF.values()}   # 1/3–1/7 五天都有基准（1/4 是爱宝＋Starfield 水原两个，取较近的）
    for m in re.finditer(r'<div class="evt" id="(food-[a-z]+)"([^>]*)>(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        n += 1
        cid, attrs, blk = m.group(1), m.group(2), m.group(3)
        ln = line_of(src, fa + m.start())
        g = re.search(r'class="btn-map" href="([^"]+)"', blk)
        info = snap.get(g.group(1).replace("&amp;", "&")) if g else None
        h = re.search(r"<strong>营业时间：</strong>(.*?)<br>", blk)
        ld = re.search(r'data-lunch-days="([^"]*)"', attrs)
        dk = re.search(r'data-km="([^"]*)"', attrs)
        if not ld or not dk:
            bad.append(f"{page}:{ln}  餐厅卡 {cid} 缺 data-lunch-days／data-km（午餐筛选靠它们）")
            continue
        if not h:
            bad.append(f"{page}:{ln}  餐厅卡 {cid} 没有营业时间，算不出 data-lunch-days")
        else:
            days = lunch_days_from_hours(h.group(1), early_days=early_days_of(early_all, cid))
            want = ",".join(str(d) for d in LUNCH_DAYS if days.get(d) is True)
            if ld.group(1) != want:
                bad.append(f"{page}:{ln}  {cid} data-lunch-days={ld.group(1)!r}，从卡上营业时间重算应为 {want!r}")
        if not info or not info.get("naver_lat"):
            bad.append(f"{page}:{ln}  {cid} 快照没有 Naver 坐标，data-km 无法核对")
        else:
            km = haversine(hp, (float(info["naver_lat"]), float(info["naver_lng"])))
            try:
                got = float(dk.group(1))
            except ValueError:
                got = None
            if got is None or abs(got - km) > 0.1:
                bad.append(f"{page}:{ln}  {cid} data-km={dk.group(1)!r}，对酒店实算直线 {km:.2f} 公里（差要 ≤0.1）")
            x = re.search(r"<strong>离酒店：</strong>直线约 ?([\d.]+) ?公里", blk)
            if x and got is not None and abs(float(x.group(1)) - got) > 0.1:
                bad.append(f"{page}:{ln}  {cid} 卡上写直线约 {x.group(1)} 公里，data-km 却是 {dk.group(1)}，两处要一致")
        # 种类：data-cat 要与所在分组一致（分组本身由第 6 项对 Naver 类别守着）
        dc = re.search(r'data-cat="([^"]*)"', attrs)
        want_cat = "jp" if fa + m.start() > gj else "bbq"
        if not (0 <= gb < fa + m.start()):
            bad.append(f"{page}:{ln}  {cid} 不在任何已知分组里（grp-bbq／grp-jp），算不出 data-cat")
        elif not dc or dc.group(1) != want_cat:
            bad.append(f"{page}:{ln}  {cid} data-cat={dc.group(1) if dc else None!r}，所在分组应为 {want_cat!r}")
        # 离当天行程近：五天（1/3–1/7）都要有，对快照坐标重算差 ≤0.1，一位小数
        tkm = re.search(r'data-trip-km="([^"]*)"', attrs)
        if not tkm:
            bad.append(f"{page}:{ln}  {cid} 缺 data-trip-km（离当天行程近靠它）")
        else:
            got_tk = {}
            for part in tkm.group(1).split(","):
                mm = re.fullmatch(r"(\d):(\d+\.\d)", part)
                if mm:
                    got_tk[int(mm.group(1))] = float(mm.group(2))
                else:
                    bad.append(f"{page}:{ln}  {cid} data-trip-km 里「{part}」格式不对（要「日:公里」且一位小数）")
            if sorted(got_tk) != sorted(trip_ref):
                bad.append(f"{page}:{ln}  {cid} data-trip-km 要恰有 {sorted(trip_ref)} 五天，实际 {sorted(got_tk)}")
            for dn, (rts, lim) in trip_ref.items():
                want_km = min_km(rts, info, by_title)
                if want_km is None:
                    bad.append(f"{page}:{ln}  {cid} 1/{dn} 基准点 {'／'.join(rts)} 或本店快照没有 Naver 坐标，算不了 data-trip-km")
                    continue
                if dn in got_tk and abs(got_tk[dn] - want_km) > 0.1:
                    bad.append(f"{page}:{ln}  {cid} data-trip-km 的 1/{dn} 写 {got_tk[dn]}，对 {'／'.join(rts)}（取较近的）实算直线 {want_km:.2f} 公里（差要 ≤0.1）")
        # 高评分、评论数：取自卡上评分行（评分行本身由第 12 项对快照）
        rm = re.search(r'<div class="rate"><span class="cn">Google ([\d.]+)（[\d,]+ 则）· (.*?)</span>', blk)
        dg = re.search(r'data-g="([^"]*)"', attrs)
        dn_ = re.search(r'data-nrev="([^"]*)"', attrs)
        if not rm:
            bad.append(f"{page}:{ln}  {cid} 找不到评分行，data-g／data-nrev 无从核对")
        else:
            if not dg or dg.group(1) != rm.group(1):
                bad.append(f"{page}:{ln}  {cid} data-g={dg.group(1) if dg else None!r}，卡上 Google 评分是 {rm.group(1)}")
            nm = re.search(r"（([\d,]+) 则评论）", rm.group(2))
            want_n = nm.group(1).replace(",", "") if nm else "0"   # Naver 无收录／未显示评论数的当 0
            if not dn_ or dn_.group(1) != want_n:
                bad.append(f"{page}:{ln}  {cid} data-nrev={dn_.group(1) if dn_ else None!r}，卡上 Naver 评论数是 {want_n}")
    if n == 0:
        bad.append(f"{page}: 找不到餐厅卡，午餐筛选数据检查失效")

    # ② 总览块
    oa = src.find('<section id="overview">')
    ob = src.find("</section>", oa) if oa >= 0 else -1
    if oa < 0 or ob < 0:
        return bad + [f"{page}: 缺总览块 <section id=\"overview\">（标题「总览 Overview」）"]
    ov = src[oa:ob]
    cover, fl = src.find('<section id="today"'), src.find('<section id="flights">')
    if not (0 <= cover < oa < fl):
        bad.append(f"{page}:{line_of(src, oa)}  总览块要放在「今天」之后、航班（#flights）之前")
    if not re.search(r'<h2><span class="cn">总览</span><span class="en">Overview</span></h2>', ov):
        bad.append(f"{page}:{line_of(src, oa)}  总览块标题要写「总览 Overview」（中英成对）")
    # 用户 2026-12-04：总览里的「待确认」清单不要
    if 'id="ovPending"' in ov or 'class="ov-p"' in ov:
        bad.append(f"{page}:{line_of(src, oa)}  总览里不放「待确认」清单（用户说移除）")
    rows = re.findall(r'<a class="ov-day" data-date="([^"]+)" href="#(day0\d)">(.*?)</a>', ov, re.S)
    if len(rows) != 7 or [r[1] for r in rows] != [f"day0{i}" for i in range(7)]:
        bad.append(f"{page}:{line_of(src, oa)}  「7 天一览」要恰好 7 行、依次指向 #day00…#day06，实际 {[r[1] for r in rows]}")
    for date, did, body in rows:
        dm = re.search(rf'<div class="day" data-date="([^"]+)" id="{did}">.*?<div class="dt"><h3><span class="cn">(.*?)</span><span class="en">(.*?)</span>', src, re.S)
        if not dm:
            bad.append(f"{page}:{line_of(src, oa)}  总览链到 #{did}，页面里没有这一天")
            continue
        if dm.group(1) != date:
            bad.append(f"{page}:{line_of(src, oa)}  总览 #{did} 的日期 {date} 与逐日卡 {dm.group(1)} 不一致")
        t = re.search(r'<span class="ov-dt"><span class="cn">(.*?)</span><span class="en">(.*?)</span></span>', body, re.S)
        if not t or (t.group(1), t.group(2)) != (dm.group(2), dm.group(3)):
            bad.append(f"{page}:{line_of(src, oa)}  总览 #{did} 的当天主题与逐日卡标题不一致")
        wd = re.search(r'<div class="day" data-date="%s" id="%s">.*?<div class="dd">\d+ Jan <span class="cn">\((.)\)</span><span class="en">\((\w+)\)</span>' % (date, did), src, re.S)
        d = int(date[-2:])
        if wd and not re.search(rf'<span class="cn">1/{d}（{wd.group(1)}）</span><span class="en">{wd.group(2)} {d} Jan</span>', body):
            bad.append(f"{page}:{line_of(src, oa)}  总览 #{did} 的日期＋星期与逐日卡不一致")
    for tgt in ("flights", "hotel"):
        if f'class="ov-btn" href="#{tgt}"' not in ov or f'<section id="{tgt}">' not in src:
            bad.append(f"{page}:{line_of(src, oa)}  总览缺指向 #{tgt} 的快捷按钮（或页面没有该章节）")

    # ③ 底部导航
    nm = re.search(r'<nav class="botnav" id="botnav"[^>]*>(.*?)</nav>', src, re.S)
    if not nm:
        bad.append(f"{page}: 缺手机底部导航 <nav class=\"botnav\" id=\"botnav\">")
    else:
        links = re.findall(r'<a href="#([a-z]+)" data-sec="([a-z]+)">.*?<span class="cn">(.*?)</span><span class="en">(.*?)</span>', nm.group(1), re.S)
        if [l[2] for l in links] != ["今天", "行程", "餐厅", "玩乐", "超市", "资讯"]:
            bad.append(f"{page}:{line_of(src, nm.start())}  底部导航要恰好 今天／行程／餐厅／玩乐／超市／资讯 6 个（超市在玩乐与资讯之间），实际 {[l[2] for l in links]}")
        if not any(l[0] == "mart" for l in links) or "['mart', 'mart']" not in src:
            bad.append(f"{page}:{line_of(src, nm.start())}  底部导航要有 #mart，且当前区块高亮的脚本（botNav 的 ORDER）要认得 mart")
        for href, sec, _, _ in links:
            if href != sec or not re.search(rf'<section id="{href}"[ >]', src):
                bad.append(f"{page}:{line_of(src, nm.start())}  底部导航链接 #{href} 没有对应的 <section id=\"{href}\">")
    css = re.sub(r"\s+", " ", src[:src.find("</style>")])
    if not re.search(r"\.botnav \{[^}]*position: fixed[^}]*env\(safe-area-inset-bottom\)", css):
        bad.append(f"{page}: .botnav 要 position: fixed 且含 env(safe-area-inset-bottom)（iPhone 底部横条）")
    if not re.search(r"@media \(max-width: 899px\) \{ body \{ padding-bottom: calc\([^)]*env\(safe-area-inset-bottom\)", css):
        bad.append(f"{page}: 窄屏 body 底部要留出导航栏的位置（padding-bottom 含 env(safe-area-inset-bottom)），否则会挡住页尾")
    if not re.search(r"@media \(min-width: 900px\) \{ \.botnav \{ display: none; \}", css):
        bad.append(f"{page}: 桌面宽屏（≥900px）要隐藏底部导航，别盖住内容")
    if not re.search(r"@media print \{[^}]*\.botnav[^}]*display: none", css):
        bad.append(f"{page}: 打印样式要隐藏底部导航")
    if "function botNav" not in src or "scrollHeight" not in src:
        bad.append(f"{page}: 缺底部导航的当前章节高亮脚本（botNav）")

    # ④ 午餐筛选
    # 组标题「（N 家）」要跟着筛选结果变（2026-12-04：筛完剩 3 家标题还写 13 家）
    if "data-cn0" not in src or "（' + k + ' 家）" not in src:
        bad.append(f"{page}: 午餐筛选没有同步组标题家数（筛完标题仍写全部家数，看起来对不上）")
    fm = re.search(r'<div class="lf" id="lunchFilter">(.*?)\n</div>\n(?=<div class="grp")', src, re.S)
    if not fm or fa < 0 or not (fa < fm.start() < fb):
        bad.append(f"{page}: 午餐筛选 #lunchFilter 要放在 #food 开头说明之后、第一个分组之前")
    else:
        f = fm.group(1)
        if re.findall(r'data-lf-day="(\d)"', f) != ["3", "4", "5", "6", "7"]:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选要有 1/3–1/7 五个日期钮")
        if not re.search(r'data-lf-chip="open" aria-pressed="true"><span class="cn">当天中午有开</span>', f):
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选缺「当天中午有开」开关（默认开）")
        if 'data-lf-chip="near"' in f:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  「离酒店 1 公里内」开关已拿掉（2027-01-01 用户：午餐从景点出发，不要离酒店多远）")
        # 新增四个控件（2026-12-04）：种类三选一、离当天行程近、高评分、评论多的排前面；日期钮带基准点与上限，要等于 MEAL_REF
        if re.findall(r'data-lf-cat="(\w+)"', f) != ["all", "bbq", "jp"]:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选缺「种类」三个钮（全部／韩式烤肉／日本料理，data-lf-cat=all|bbq|jp）")
        for key, lbl in (("high", "高评分"), ("rev", "评论多的排前面")):
            if not re.search(rf'data-lf-chip="{key}" aria-pressed="false"><span class="cn">{lbl}', f):
                bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选缺「{lbl}」开关（data-lf-chip=\"{key}\"，默认关）")
        for dn in (3, 4, 5, 6, 7):
            pm = re.search(rf'data-lf-day="{dn}"([^>]*)>', f)
            ref = trip_ref.get(dn)
            if not pm:
                continue
            gotref = re.search(r'data-ref-cn="([^"]*)" data-ref-en="([^"]*)" data-ref-km="([^"]*)"', pm.group(1))
            if dn in REF_LABEL:   # 双基准：名称要写成「爱宝或 Starfield 水原」
                ok_name = bool(gotref) and (gotref.group(1), gotref.group(2)) == REF_LABEL[dn]
            else:
                ok_name = bool(gotref) and gotref.group(2).split(" Seoul")[0] in ref[0][0]
            if not gotref or float(gotref.group(3)) != ref[1] or not ok_name:
                bad.append(f"{page}:{line_of(src, fa + fm.start())}  1/{dn} 日期钮的基准点／上限要与 MEAL_REF 一致（{'／'.join(ref[0])}{'，名称 ' + '／'.join(REF_LABEL[dn]) if dn in REF_LABEL else ''}、{ref[1]:g} 公里），实际 {gotref.groups() if gotref else None}")
        if "lf-empty" in f or "lunch is inside Everland" in f:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  1/4 爱宝周边已有 4 家，午餐筛选不该再留「1/4 园内吃饭没有基准」那句")
        if not re.search(r'data-lf-chip="trip" aria-pressed="true"><span class="cn">离当天行程近', f):
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  「离当天行程近」开关要默认打开（aria-pressed=\"true\"，用户 2026-12-05）")
        if "家符合</span>" not in f or "matching</span>" not in f:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选缺「N 家符合」中英计数")
        # 2026-12-05 用户问「距离按酒店…计算（直线距离）这句话是什么意思」→ 改大白话：两个开关各按哪里算、都是直线不是开车时间
        if LF_NOTE_CN not in f or LF_NOTE_EN not in f or "Westin" in f:
            bad.append(f"{page}:{line_of(src, fa + fm.start())}  午餐筛选的说明小字要是大白话版（中英都要）：「{LF_NOTE_CN}」（或还留着 Westin）")
    if "trip: true" not in src.split("(function lunchFilter", 1)[-1] or "noTrip" in src:
        bad.append(f"{page}: 午餐筛选脚本里「离当天行程近」要默认 trip: true，且不再有 1/4 无基准的 noTrip 分支")
    for need in ("data-trip-km", "data-nrev", "data-cat", "data-g", "driveMin"):
        if need not in src.split("(function lunchFilter", 1)[-1]:
            bad.append(f"{page}: 午餐筛选脚本没用到 {need}（新增筛选项没接线）")
    if "function lunchFilter" not in src or "lf-off" not in src or "data-lunch-days" not in src.split("</style>", 1)[1].split("(function lunchFilter", 1)[-1]:
        bad.append(f"{page}: 缺午餐筛选脚本（lunchFilter／.lf-off／data-lunch-days）")
    if not re.search(r"\.lf-off \{ display: none !important; \}", css):
        bad.append(f"{page}: .lf-off 要 display:none（隐藏不符合的卡，不删 DOM）")
    return bad


def check_precheck_moved(page, src):
    """第 15 项：页首「出发前要确认」框拿掉后，里面的事实要搬到对应位置（用户 2026-12-04：「出发前要确认不用了」，但事实不能丢）。
    ① 页面不得再有 id="precheck"／class="precheck"，不得有 href="#pc-…"／href="#precheck" 的死链；
    ② VIP 团（用户 2026-12-04：「这些东西都有人代办」）：订房细节（1/2 晚订单、18:00 通知、押金）不写进手册；入境（K-ETA／e-Arrival／柬埔寨签证）用户要留，放在 #info 第一条；
    ④ D1（1/3，周日）的 Galaxy Robot Park 站点（#d1-galaxy）要写全：周一休馆、周二至周日 10:00–21:00（2026-12-26 复查：平日改 10:00 开）、表演只在周五六日、1/3 是周日有机会看到、1 月具体场次还没公布
       （2026-12-09 老板同意 1/3、1/5 对调，Galaxy 从 1/5 搬到 1/3；旧的「1/5（二）没有机器人表演」说法不准回来）；
    ⑤ Super Park 身高 100 cm 以上才能入场要在页面里。"""
    bad = []
    for m in re.finditer(r'id="precheck"|class="precheck"|id="pc-[0-9a-z]+"|href="#pc-[^"]*"|href="#precheck"', src):
        bad.append(f"{page}:{line_of(src, m.start())}  「出发前要确认」框已拿掉，不准再有 {m.group(0)}（事实搬到住宿／实用资讯／D1 站点，引用改指向新位置）")
    # 入境一条用户要留（2026-12-04 改口），放 #info 第一条
    ia = src.find('<section id="info">'); ib = src.find("</section>", ia) if ia >= 0 else -1
    info = src[ia:ib] if ia >= 0 and ib >= 0 else ""
    first = re.search(r'<div class="row">.*?</div>', info, re.S)
    if not first or '<span class="cn">入境</span><span class="en">Entry</span>' not in first.group(0):
        bad.append(f"{page}: #info 实用资讯第一条要是「入境 Entry」（K-ETA、小孩免办、e-Arrival、柬埔寨护照另办签证）")
    else:
        # 2026-12-31 用户：「改成纸本卡」——官方公告 e-Arrival 2026-12-14 起停机维护（结束日 1/6 与 1/25 两说），1/3 入境填纸本
        for need in ("纸本入境卡", "paper arrival card", "K-ETA", "17 岁以下", "e-Arrival", "柬埔寨护照", "签证", "Cambodian passports", "visa"):
            if need not in first.group(0):
                bad.append(f"{page}: 入境条缺「{need}」")
    # VIP 团：订房手续有人代办，手册不写（用户 2026-12-04）
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    for pat in (r"押金", r"\bdeposit\b", r"不在[^。<]{0,20}订单内", r"先通知酒店", r"notify the hotel", r"not in the [^.<]{0,30}booking"):
        for m in re.finditer(pat, body, re.I):
            bad.append(f"{page}:{line_of(body, m.start())}  VIP 团手续有人代办，手册不写入境／订房细节：「{m.group(0)}」")
    ga = src.find('<div class="stop" id="d1-galaxy">')
    gb = src.find("\n</div>\n", ga) if ga >= 0 else -1
    gal = src[ga:gb] if ga >= 0 and gb >= 0 else ""
    # 2026-12-29 用户：「爱宝确认书补充 这是什么？」——读者看得到的地方不准有制作者用语
    for _w in ("确认书", "时间照旅行社行程", "旅行社资料写", "agency notes", "booking confirmation", "time per the agency plan", "写起", "continue on D1", "推婴儿车", "pushchair", "号码在老板 App", "boss’s app", "boss app",
                "打电话", "由导游安排", "晚上", "Optional at night", "tonight", "call ahead", "call Everland", "arranged by the guide", "日落前后上去", "around sunset", "日落前", "Before sunset", "17:00 后只限 12 岁以下", "after 17:00 only under 12"):
        if _w in src:
            bad.append(f"{page}  读者看得到的地方有制作者用语／不合本团的话「{_w}」")
    # 2026-12-29 用户：「有关价钱都别放在里面」「多了价钱还占位置」——团费全包，手册整本不写票价、每局价钱、汇率
    _vis = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", src, flags=re.S))
    for _m in re.finditer(r"韩元|美元|KRW|USD|\bwon\b|参考价|票价|另收费|按台付费|入场费|收费|[Rr]eference price|ticket price|entry fee|[Ff]ree entry|pay per|charged separately|[₩$]\s?\d|\d[\d,]*\s?원", _vis):
        bad.append(f"{page}  手册不写价钱（团费全包），还有：…{_vis[max(0,_m.start()-30):_m.end()+20].strip()}…")
    # 2026-12-29 用户：「4、5号的也是约好了」「也没写预约几点」——1/4 爱宝 Select Tour、1/5 乐天世界要标 i.bk（1/6 草莓园用户没说订了，不算），且要写时间
    for _d, _nx, _kw in (("day02", "day03", "Select Tour"), ("day03", "day04", "Magic Pass")):
        _seg = src[src.find(f'id="{_d}"'):src.find(f'id="{_nx}"')]
        _bk = re.findall(r'<i class="bk" hidden data-cn="([^"]*)"', _seg)
        if not any(_kw in b and re.search(r'\d{1,2}:\d{2}|上午|下午|中午|傍晚|晚上', b) for b in _bk):
            bad.append(f"{page}  {_d} 的已预约项目（{_kw}）没标进每日摘要，或没写几点")
    # 2026-12-29 读者视角：已预约的项目要进每日摘要（daySummary 的「已预约」行）
    if "rows.push(['已预约', 'Booked'" not in src:
        bad.append(f"{page}  每日摘要少了「已预约」行（已预约的表演要在摘要里一眼看到）")
    # 2026-12-29 用户抓到：表演已预约 1/3 12:30，整本不准再留「场次未公布」类旧说法（当时漏了卡顶的小标签）
    for stale in ("场次未公布", "场次还没有公布", "具体场次还没有公布", "schedule not yet published", "times not announced", "has not been published yet"):
        if stale in src:
            bad.append(f"{page}:{line_of(src, src.find(stale))}  机器人表演已预约 1/3 12:30，页面还留着旧说法「{stale}」")
    for need in ("周一休馆", "周二至周日 10:00–21:00", "表演只在周五、周六、周日", "已预约 1/3（日）12:30 那一场",
                 "closed Monday", "Tuesday to Sunday 10:00–21:00", "run only on Fridays, Saturdays and Sundays",  "the 12:30 show on Sun 3 Jan is booked"):
        if need not in gal:
            bad.append(f"{page}:{line_of(src, ga) if ga >= 0 else 0}  D1 Galaxy Robot Park 站点（#d1-galaxy）缺事实「{need}」（2026-12-09 老板同意 1/3、1/5 对调：Galaxy 在 1/3 周日）")
    if 'id="d3-galaxy"' in src:
        bad.append(f"{page}: Galaxy Robot Park 已搬回 D1（1/3、1/5 对调），D3 不该再有 #d3-galaxy")
    for m in re.finditer(r"1/5（二）没有机器人表演|[Nn]o robot shows on Tue|周二只有互动体验|Tuesday has only the hands-on|Galaxy 周二 11:00 开门|opens at 11:00 on Tuesday", src):
        bad.append(f"{page}:{line_of(src, m.start())}  Galaxy 已改到 1/3（周日，有表演），旧说法不准回来：{m.group(0)}")
    if "身高 100 cm 以上才能入场" not in src or "at least 100 cm tall" not in src:
        bad.append(f"{page}: Super Park「身高 100 cm 以上才能入场」中英说明不见了（官网 vaunce.co.kr）")
    return bad

def check_rv1(page, src):
    """第 16 项：旅行社确认版 rv.1（2026-12-05，VE Elite Travel；用户在对话里确认）的事实：
    ① 总览写的旅行社是 VE Elite Travel（不再有 Alan Travel）；
    ② 酒店是 Sofitel Ambassador Seoul，全页没有「待确认」「Westin／威斯汀」；`.stay` 仍写「首尔 · 1月3–8日」（老板 App 靠这串字解析）、标签「6 晚」；
       写明凌晨提早入住、1/8 退房、含每日早餐；
    ③ 分房三间都在 29 楼：Opera Suite＝Tan Kuan Ze＋Tan Yong Liang＋Chet Pov，Prestige Suite＝Tan Chin Hooi＋Thun Savry，Luxury Room＝Hew Chern Yang（2026-12-10 确认信：③ 是 Luxury 不是 Deluxe；中英各一份，名字不串房）；
    ④ D3（1/5）：10:00 出发 → 乐天世界（#d3-lotte，一日自由券）→ 中午蚕室午餐 → Seoul Sky（#d3-seoulsky），顺序不能倒（2026-12-05 用户：早上直接去乐天世界；
       2026-12-09 老板同意 1/3、1/5 对调，这一天从 D1 搬到 D3）；
    ⑤ D1（1/3）：睡饱后出发 → Galaxy（#d1-galaxy）在午餐前、草莓站点（#d1-berry，可选）在午餐后；写明 Galaxy 周日 10:00 开门；
       不再有「不想去 Galaxy 的话」备用框（周日有表演）；草莓的「不去采草莓的话」备用框由第 26 项 check_d1_berry 守；
    ⑥ D4 没有弘大（总览、标题、站点、备注都不准有）；
    ⑦ D1–D5 每天午餐点名的店（连到卡片）：2026-12-22 起是 4／6／3／7／9 家、合计 27 家；2026-12-09 对调后是 4／6／5／9／9 家（D1 Galaxy 附近周日有开的 4 家：Jejudon、Jirisan、Haemok、Bogil；D3 蚕室 5 家），合计 27 家；以下是对调前的数字与沿革：5／3／6／9／9 家，时间轴午餐站点中英两侧点名的是同一批（2026-12-08 起「吃饭」栏已拿掉），合计 26 家（2026-12-05 用户从 1/4 爱宝周边日料候选里挑了 Yangsando［鳗鱼饭］与 Mike［日式料理］，1/4 由 1 家变 3 家，合计 24 → 26；以下是更早的演变：2026-12-05 范围放大到直线 12 公里后：1/5 加 Saikabo、1/6 加 6 家日料、1/7 加 Dandan 与 Namu，原是 5／1／3／3／3＝15；以下是更早的演变：2026-12-05 验收后又删 Jyo Jyo［招牌是大阪烧］，1/7 由 4 家变 3 家；以下是更早的演变：rv.1 新增 28 家，2026-12-05 用户说拉面／拌面／荞麦面／炸猪排不要、又说大阪烧也不要，删掉 12 家后剩 16；同日用户又从日料候选里挑了 Haemok 与 Bogil 放 1/3 蚕室，1/3 为 5 家、合计 18；同日用户再说「自助烤肉不要」，爱宝周边的 Biwichi、Lagrils 两家拿掉，1/4 剩 Yukpanjang 一家，合计 16）；
    ⑧ D5 SEOULDAL 写明空中约 15 分钟、连安全说明和登机共约 30 分钟；D6 早餐写「简便早餐（三明治和饮料）」；
    ⑨ 快照里有 Sofitel、没有 Westin。"""
    bad = []
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    # ① 旅行社名（封面 2026-12-23 拿掉后移到总览）
    ag = re.search(r'<p class="ov-ag">(.*?)</p>', src, re.S)
    if not ag or "VE Elite Travel" not in ag.group(1) or ag.group(1).count("VE Elite Travel") < 2:
        bad.append(f"{page}:{line_of(src, ag.start()) if ag else 0}  总览要写旅行社 VE Elite Travel（中英各一处）")
    for m in re.finditer(r"Alan Travel", body):
        bad.append(f"{page}:{line_of(body, m.start())}  旅行社已改 VE Elite Travel，不准再有 Alan Travel")
    # ② 酒店
    ha = src.find('<section id="hotel">'); hb = src.find("</section>", ha) if ha >= 0 else -1
    hot = src[ha:hb] if ha >= 0 and hb >= 0 else ""
    if not hot:
        return bad + [f"{page}: 找不到 #hotel，rv.1 检查失效"]
    hl = line_of(src, ha)
    if "Sofitel Ambassador Seoul" not in re.sub(r"<[^>]+>", "", re.search(r"<h3>.*?</h3>", hot, re.S).group(0)):
        bad.append(f"{page}:{hl}  住宿标题要是 Sofitel Ambassador Seoul（旅行社 rv.1 已确认）")
    for m in re.finditer(r"待确认|[Tt]o be confirmed|Westin|威斯汀", body):
        bad.append(f"{page}:{line_of(body, m.start())}  酒店已确认是 Sofitel，不准再有「{m.group(0)}」")
    if '<span class="cn">首尔 · 1月3–8日</span><span class="en">Seoul · 3–8 Jan</span>' not in hot:
        bad.append(f"{page}:{hl}  .stay 要保持「首尔 · 1月3–8日」（老板 App 靠这串字解析行程）")
    if '<span class="cn">6 晚</span><span class="en">6 nights</span>' not in hot:
        bad.append(f"{page}:{hl}  住宿标签要写「6 晚」／「6 nights」")
    for need in ("凌晨", "提早入住", "1/8（五）退房", "含每日早餐", "early check-in", "check out on Fri 8 Jan", "daily breakfast is included"):
        if need not in hot:
            bad.append(f"{page}:{hl}  住宿说明缺「{need}」（1/3 凌晨提早入住、1/8 退房、含每日早餐）")
    # ③ 分房
    rooms = {"cn": None, "en": None}
    for lang in rooms:
        mm = re.search(r'<span class="%s"><strong>(?:分房|Rooms)[^<]*</strong>(.*?)</span>' % lang, hot, re.S)
        rooms[lang] = [x.strip() for x in mm.group(1).split("<br>") if x.strip()] if mm else []
    ROOMS = (("Opera Suite", ["Tan Kuan Ze", "Tan Yong Liang", "Chet Pov"]),
             ("Prestige Suite", ["Tan Chin Hooi", "Thun Savry"]),
             ("Luxury Room", ["Hew Chern Yang"]))
    ALL = ["Tan Kuan Ze", "Tan Yong Liang", "Chet Pov", "Tan Chin Hooi", "Thun Savry", "Hew Chern Yang"]
    for lang, lines in rooms.items():
        if len(lines) != 3:
            bad.append(f"{page}:{hl}  分房（{lang}）要恰好三间，实际 {len(lines)} 行")
            continue
        for ln_, (room, names) in zip(lines, ROOMS):
            if room not in ln_:
                bad.append(f"{page}:{hl}  分房（{lang}）这一行要是 {room}：{ln_[:50]}")
            for n in ALL:
                if (n in ln_) != (n in names):
                    bad.append(f"{page}:{hl}  分房（{lang}）{room} 应住 {' + '.join(names)}，{'缺' if n in names else '多了'} {n}")
    for need in ("29 楼", "29th floor", "一张 King 床，另加两张床", "one king bed + two extra beds", "就在 Opera Suite 隔壁", "next door to the Opera Suite", "37 ㎡", "37 m²"):
        if need not in hot:
            bad.append(f"{page}:{hl}  分房说明缺「{need}」")
    # ④–⑧ 逐日
    def day(n):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{n}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        return (m.group(1), line_of(src, m.start())) if m else ("", 0)
    d3, l3 = day(3)
    i_sky, i_lunch, i_lotte = d3.find('id="d3-seoulsky"'), d3.find('午餐 · 蚕室'), d3.find('id="d3-lotte"')
    # 2026-12-05 用户：「一般来说 他们早上会直接去lotte world的」——上午乐天世界、下午 Seoul Sky；2026-12-09 老板同意 1/3、1/5 对调，这一天在 1/5
    if not (0 <= i_lotte < i_lunch < i_sky):
        bad.append(f"{page}:{l3}  D3 顺序要是 乐天世界（#d3-lotte）→ 午餐（中午）→ Seoul Sky（#d3-seoulsky）")
    for need in ("10:00", "Seoul Sky", "一日自由券", "passport ticket", "含在旅行社的行程里"):
        if need not in d3:
            bad.append(f"{page}:{l3}  D3 缺「{need}」（10:00 去乐天世界（一日自由券），下午 Seoul Sky）")
    d1, l1 = day(1)
    i_l, i_g = d1.find('午餐 · Galaxy 附近'), d1.find('id="d1-galaxy"')
    # 2026-12-05 用户：「galaxy先去 我们没那么早出门的」——先 Galaxy、再午餐（草莓 2026-12-22 按旅行社 12-18 版搬到 1/6）
    if not (0 <= i_g < i_l):
        bad.append(f"{page}:{l1}  D1 顺序要是 Galaxy（#d1-galaxy）→ 午餐")
    for need in ("提早入住", "early check-in", "Galaxy 周日 10:00 开门", "opens at 10:00 on Sunday"):
        if need not in d1:
            bad.append(f"{page}:{l1}  D1 缺事实句「{need}」")
    if "手册把草莓排在上午" in d1 or "旅行社文件的顺序是先 Galaxy" in d1:
        bad.append(f"{page}:{l1}  D1 已改回旅行社顺序（先 Galaxy），不该再写「手册把草莓排在上午」")
    if "备用方案：不想去 Galaxy 的话" in src or "Backup if you would rather skip Galaxy" in src:
        bad.append(f"{page}:{l1}  周日有机器人表演，「备用方案：不想去 Galaxy 的话」框要拿掉（2026-12-09 对调）")
    d4, l4 = day(4)
    ov = re.search(r'<section id="overview">(.*?)</section>', src, re.S)
    for where, txt in (("#day04", d4), ("总览", ov.group(1) if ov else "")):
        for m in re.finditer(r"弘大|Hongdae|Zzang Games 弘大|Gametopia|Pumparcade|Trickeye|#fun-zzang(?![a-z])|#fun-gametopia|#fun-pump|#fun-trickeye", txt):
            bad.append(f"{page}:{l4}  D4 已删掉弘大，{where} 里不准再有「{m.group(0)}」（钟路 #fun-zzangjongno、延新内 #fun-zzanggu 不是弘大，放行）")
    d5, l5 = day(5)
    sd = re.search(r'<div class="stop" id="d5-seouldal">(.*?)</div>\n<div class="chips">', d5, re.S)
    for need in ("空中约 15 分钟", "约 30 分钟", "12:00–22:00", "15 minutes in the air", "about 30 minutes in total"):
        if not sd or need not in sd.group(1):
            bad.append(f"{page}:{l5}  D5 SEOULDAL 缺「{need}」（rv.1：12:00–22:00 运营，空中 15 分钟，连安全说明和登机共约 30 分钟）")
    d6, l6 = day(6)
    if "简便早餐（三明治和饮料）" not in d6 or "a sandwich and a drink" not in d6:
        bad.append(f"{page}:{l6}  D6 早餐要写「简便早餐（三明治和饮料）」／a light breakfast (a sandwich and a drink)")
    # ⑦ 午餐点名
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    cards = set(re.findall(r'<div class="evt" id="(food-[a-z]+)"', src[fa:fb]))
    want_n = {1: 4, 2: 6, 3: 3, 4: 5, 5: 9}   # 2027-01-01：1/6 换到首尔东边，6→3（两家跟 1/3 重复），合计 26 → 21；2026-12-30：农场换到高阳一山，1/6 拿掉食事（7→6），合计 27 → 26；2026-12-22：1/6 午餐拿掉市区 6 家日料、换成往草莓园方向的 4 家（9→7），其中 Hikarimono、Hamru 别天不点名，合计 25 → 27；以下是之前的沿革：2026-12-09 夜：用户把 Yangsando、Mike 放回 D2（标「15:00 前点餐」，午休正好 15:00），D2 4→6，合计 23 → 25；以下是之前的沿革：2026-12-09 晚：用户说爱宝、乐天世界 13–14 点离园、最晚 15 点，午餐落在 13:00–16:00，D2 剔掉午休 15:00 的 Yangsando／Mike（6→4）、D3 剔掉午休 15:00／14:00 的 Migang／Pyohyeon（5→3），合计 27 → 23；以下是之前的沿革：2026-12-09 对调：D1 Galaxy 4 家（Soenamu、Saikabo 周日不开不点名）、D3 蚕室 5 家，合计 29 → 27；以下是对调前的沿革：   # 2026-12-06 用户拿掉 Aino Shoten（「选择太少了」）：1/4 点名 7 → 6，合计 30 → 29；以下是更早的沿革：2026-12-06 1/4 再加 4 家烤肉（Jjipbul Taebaek 水枝店、Buyeon Goeul、Jinjja Dwaeji、Yukpanjang 之外）与 Aino Shoten 共 +4 家，1/4 点名 3 → 7（东滩店 12.4 公里超出 12 公里，不点名，只在文字里提一句），合计 26 → 30；以下是更早的沿革：2026-12-05 1/4 加 Yangsando 与 Mike（用户从爱宝周边日料候选里挑的）：1 → 3，合计 24 → 26； 2026-12-05 午餐范围放大到直线 12 公里（用户：「有包车不怕」）：吃饭栏与站点在烤肉之后补当天有开的日料，1/5 3 家（Haemok／Bogil／Saikabo）、1/6 与 1/7 各列最近的 6 家，合计 15 → 24；2026-12-05 第二轮验收：删 Jyo Jyo（招牌大阪烧，用户说过不要）→ 1/7 剩 3 家、合计 15；2026-12-05 删掉拉面／拌面／荞麦面／炸猪排 11 家＋大阪烧 1 家后：28 → 16；同日 1/3 加 Haemok 与 Bogil 两家日料 → 18；同日用户「自助烤肉不要」删 Biwichi／Lagrils → 16
    named = set()
    for n, k in want_n.items():
        body_n, ln_n = day(n)
        lunches = lunch_events(body_n)
        if len(lunches) != 1:
            bad.append(f"{page}:{ln_n}  D{n} 缺午餐站点（时间轴那一条「午餐」）")
            continue
        lunch = lunches[0].group(3)
        cn_l, en_l = re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', lunch, re.S).groups()
        a1 = set(re.findall(r'href="#(food-[a-z]+)"', cn_l))
        a2 = set(re.findall(r'href="#(food-[a-z]+)"', en_l))
        if a1 != a2 or len(a1) != k:
            bad.append(f"{page}:{ln_n}  D{n} 午餐站点中英两侧要点名同一批店共 {k} 家，实际 {len(a1)}／{len(a2)} 家（{sorted(a1 ^ a2)}）")
        for c in a1 | a2:
            if c not in cards:
                bad.append(f"{page}:{ln_n}  D{n} 点名的 #{c} 不在餐厅区")
        named |= a1
    if len(named) != 23:
        bad.append(f"{page}: 五天午餐点名的店合计应是 23 家，实际 {len(named)} 家")
    d2, l2 = day(2)
    if "离园后在附近吃" not in d2 or "after you leave" not in d2 or "outside the park" not in d2 or "inside the park" not in d2:
        bad.append(f"{page}:{l2}  D2 午餐要写「离园后在附近吃（也可以在园内先吃）」，并点名园外的店（用户 2026-12-09：正常 1–2 点就走、最晚 3 点）")
    if "更多午餐店见餐厅区" not in d2:
        bad.append(f"{page}:{l2}  D2 要指路「更多午餐店见餐厅区」（2026-12-06 读者视角：不写筛选操作、不写 12 公里外的店）")
    # ⑨ 快照
    titles = [v.get("title") for v in snap.values()]
    if HOTEL_TITLE not in titles:
        bad.append(f"{page}: 快照里没有 {HOTEL_TITLE}")
    if any("Westin" in (t or "") for t in titles):
        bad.append(f"{page}: 快照里还留着 Westin 一条（酒店已换，没用到就删）")
    return bad


def check_no_cheap_noodles(page, src):
    """第 17 项：餐厅区不准有拉面／拌面／荞麦面／炸猪排这类平价店（2026-12-05 用户原话：
    「拉面 拌面 荞麦面 炸猪排这些 不要」，同日追加「大阪烧也不要」——这个团档次偏高，rv.1 新增的 28 家里这 12 家被整张拿掉）。
    ① 每张 #food 卡的类型标签（.et 里的「地区 · 类型」）中文侧不准有 拉面／拌面／荞麦面／炸猪排／大阪烧，
       英文侧不准有 ramen／noodles／buckwheat／pork cutlet／okonomiyaki／Osaka-style pancake（顺带挡 tonkatsu）；
    ② 快照里所有餐厅条目（有 food_group 的）的 naver_category 不准是 라멘／라면／돈가스／소바／오코노미야키 这类（含 일본식라면、우동,소바）。
    ①b 同样的字也不准出现在餐厅卡的标题行（h3）、韩文原名（.orig）、chips 小标签（2026-12-05 验收补洞，描述里的单道菜不扫）。
    要放行某一家，先问用户，别改这份名单。"""
    bad = []
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #food／#fun 区块，第 17 项失效"]
    fs = src[fa:fb]
    ZH = ("拉面", "拌面", "荞麦面", "炸猪排", "大阪烧")   # 大阪烧：用户同日追加「大阪烧也不要」
    EN = re.compile(r"ramen|noodles|buckwheat|pork cutlet|tonkatsu|okonomiyaki|osaka-style pancake", re.I)
    KO = ("라멘", "라면", "돈가스", "돈까스", "소바", "오코노미야키")
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    # 自助烤肉不要（2026-12-05 用户：「自助烤肉不要」）：全页中英两侧与韩文原名、快照类别都不准留
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    for m in re.finditer(r"自助烤肉|self-service barbecue|self-serve|self-grill|self bbq|셀프", body, re.I):
        bad.append(f"{page}:{line_of(body, m.start())}  不准有「{m.group(0)}」（用户 2026-12-05：自助烤肉不要）")
    for url, info in snap.items():
        if info.get("food_group") and ("셀프" in " ".join(str(info.get(k) or "") for k in ("naver_category", "title", "naver_title"))):
            bad.append(f"{os.path.relpath(SNAP, REPO)}  「{info.get('title')}」是自助烤肉（Naver 类别 {info.get('naver_category')}），不准留在餐厅快照里（用户 2026-12-05：自助烤肉不要）")
    n = 0
    agency = agency_card_ids(src)   # 旅行社推荐的卡不套用选店标准（第 36 项守着谁能带这个标签）
    for m in re.finditer(r'<div class="evt" id="(food-[a-z]+)"[^>]*>\s*<div class="eh"><span class="et"><span class="cn">(.*?)</span><span class="en">(.*?)</span></span>', fs, re.S):
        n += 1
        cid, cn, en = m.groups()
        if cid in agency:
            continue
        ln = line_of(src, fa + m.start())
        for w in ZH:
            if w in cn:
                bad.append(f"{page}:{ln}  {cid} 类型标签「{cn}」含「{w}」（用户 2026-12-05：拉面／拌面／荞麦面／炸猪排／大阪烧不要）")
        e = EN.search(en)
        if e:
            bad.append(f"{page}:{ln}  {cid} 类型标签「{en}」含「{e.group(0)}」（用户 2026-12-05：拉面／拌面／荞麦面／炸猪排／大阪烧不要）")
    if n == 0:
        bad.append(f"{page}: 第 17 项没读到任何 #food 卡的类型标签（.et），检查本身失效")
    # ①b 2026-12-05 第二轮验收补洞：Jyo Jyo 的 .et 写「日式铁板料理」没中，但 chips 写「炒面 · 大阪烧」、描述写招牌大阪烧，
    #     只看 .et 拦不住。现在连标题行（h3）、韩文原名（.orig）、chips 小标签也扫（中英两侧）；
    #     描述（.desc）里的菜单只是「某一道菜」、不是店型，不扫（Migang／Teien／Dandan 等另行问用户）。
    cn_ban = re.compile("|".join(ZH))
    n2 = 0
    for m in re.finditer(r'<div class="evt" id="(food-[a-z]+)"[^>]*>(.*?)\n</div>\n</div>', fs, re.S):
        cid, blk = m.group(1), m.group(2)
        ln = line_of(src, fa + m.start())
        if cid in agency:
            n2 += 1
            continue
        zones = []
        h3 = re.search(r"<h3>(.*?)</h3>", blk, re.S)
        if h3:
            zones.append(("标题行", h3.group(1)))
        og = re.search(r'<div class="orig">(.*?)</div>', blk, re.S)
        if og:
            zones.append(("韩文原名", og.group(1)))
        for cm in re.finditer(r'<span class="chip">(.*?)</span></span>', blk, re.S):
            zones.append(("chips 标签", cm.group(1)))
        n2 += 1
        for zname, ztxt in zones:
            plain_z = re.sub(r"<[^>]+>", " ", ztxt)
            hit = cn_ban.search(plain_z) or EN.search(plain_z) or next((k for k in KO if k in plain_z), None)
            if hit:
                w = hit.group(0) if hasattr(hit, "group") else hit
                bad.append(f"{page}:{ln}  {cid} {zname}「{plain_z.strip()[:40]}」含「{w}」（用户 2026-12-05：拉面／拌面／荞麦面／炸猪排／大阪烧不要，店型标签不只看 .et）")
    if n2 == 0:
        bad.append(f"{page}: 第 17 项没读到任何 #food 卡块，标题／chips 检查失效")
    for url, info in snap.items():
        if info.get("food_group") and any(k in (info.get("naver_category") or "") for k in KO):
            bad.append(f"{os.path.relpath(SNAP, REPO)}  「{info.get('title')}」Naver 类别 {info.get('naver_category')} 是拉面／炸猪排／荞麦面一类，不准留在餐厅快照里")
    return bad


DRIVE_JSON = os.path.join(REPO, "tools", "lib", "seoul-drive-times.json")
EVERLAND_JSON = os.path.join(REPO, "tools", "lib", "seoul-everland.json")


def _cn_minutes(txt):
    """「1 小时 5 分钟」「35 分钟」「1 小时」→ 分钟数；认不出回 None。"""
    m = re.fullmatch(r"\s*(?:(\d+) 小时)?\s*(?:(\d+) 分钟)?\s*", txt or "")
    if not m or not (m.group(1) or m.group(2)):
        return None
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def _en_minutes(txt):
    """「1 h 5 min」「35 min」「35 minutes」「1 hour」→ 分钟数；认不出回 None。"""
    m = re.fullmatch(r"\s*(?:(\d+) (?:h|hours?))?\s*(?:(\d+) (?:min|minutes))?\s*", txt or "")
    if not m or not (m.group(1) or m.group(2)):
        return None
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def check_drive_times(page, src):
    """第 18 项：车程按新酒店 Sofitel Ambassador Seoul 重算（2026-12-05 用户：「车程也要重新算」）。
    数据正本 tools/lib/seoul-drive-times.json（OSRM 驾车时间，CI 取回）：places 是 place_url → 秒数／分钟数／直线公里，legs 是机场与逐日各段。
    ① 每个「离酒店：」：直线 ≥1 公里的必须写「车程约 X 分钟」且等于 JSON 的 minutes（英文「about X min by car」同值）；
       直线 <1 公里（步行可达）的写「直线约 X 公里」，中英同值；
    ② JSON 自洽：minutes 要等于 seconds × _meta.factor（2026-12-05 用户：「车程统一加 30%」，系数只写在 JSON 里，这里读它）四舍五入到 5 分钟（最少 5）；
    ③ 逐日各段：仁川 T1↔酒店（3 处）、D2 去 Everland、D2 去 Starfield 水原（含水原卡「离 Everland」）、D4 去高阳 Starfield、D5 去 The Hyundai Seoul
       的车程等于 JSON 的 legs（中英同值）；由车程推出来的到达时刻（D1 到酒店、D2 到水原、D4 到高阳、D5 到 The Hyundai、D6 到仁川）
       = 出发钟点 + 车程（D1 另加入境约 45 分钟），钟点算法写在 JSON 的 _meta.arrivals；
    ④ 旧酒店（Westin）估的老说法、乘系数之前的老车程说法不准再出现；
    ⑤ 声明「车程按一般路况再多留三成时间估算；上下班尖峰仍可能更久」中英各恰好一处（#info 的「交通」行），
       「三成／30%」由 factor 算出，旧说法「不含塞车」不准再出现。"""
    bad = []
    if not os.path.exists(DRIVE_JSON):
        return [f"{os.path.relpath(DRIVE_JSON, REPO)} 不存在：车程要有数据来源（OSRM），不准凭印象写"]
    dj = json.load(open(DRIVE_JSON, encoding="utf-8"))
    places, legs = dj.get("places", {}), dj.get("legs", {})
    for need in ("source", "date"):
        if not dj.get("_meta", {}).get(need):
            bad.append(f"seoul-drive-times.json 的 _meta 缺 {need}（来源与日期）")
    factor = dj.get("_meta", {}).get("factor")
    if not isinstance(factor, (int, float)) or isinstance(factor, bool) or factor <= 1:
        bad.append(f"seoul-drive-times.json 的 _meta.factor 缺失或不是大于 1 的数字（{factor!r}）：车程要在 OSRM 免路况时间上乘系数")
        factor = 1.0
    r5 = lambda sec: max(5, int(sec * factor / 60 / 5 + 0.5) * 5)
    r1 = lambda sec: max(1, int(sec * factor / 60 + 0.5))   # 超市条目（rounding:"minute"，用户 2026-12-08 指定写整分钟：6／14／11）
    for url, v in list(places.items()) + [(k, v) for k, v in legs.items()]:
        if v.get("rounding") == "minute":
            if not str(v.get("id", "")).startswith("mart-") or v.get("minutes") != r1(v.get("seconds", 0)):
                bad.append(f"seoul-drive-times.json {v.get('id') or url[:40]} minutes={v.get('minutes')} 与 seconds={v.get('seconds')} × {factor} 取整到整分钟（{r1(v.get('seconds', 0))}）不符（rounding:minute 只准超市条目用）")
            continue
        if v.get("minutes") != r5(v.get("seconds", 0)):
            bad.append(f"seoul-drive-times.json {v.get('id') or url[:40]} minutes={v.get('minutes')} 与 seconds={v.get('seconds')} × {factor} 取整到 5 分钟（{r5(v.get('seconds', 0))}）不符")
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    # ① 卡片
    n_car = n_walk = 0
    agency = agency_card_ids(src)
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    hotel = next((v for v in snap.values() if v.get("title") == HOTEL_TITLE), None)
    for m in re.finditer(r'<div class="(?:evt|stop)" id="([^"]+)"', body):
        nxt = re.search(r'<div class="(?:evt|stop)" id="', body[m.end():])
        blk = body[m.start(): m.end() + (nxt.start() if nxt else len(body))]
        if m.group(1).startswith("food-"):
            continue   # 餐厅卡写「离景点」，见 check_food_from_spot
        cn = re.search(r"<strong>离酒店：</strong>([^<]*)</span>", blk)
        if not cn:
            continue
        cid, ln = m.group(1), line_of(body, m.start())
        en = re.search(r"<strong>From the hotel:</strong>\s*([^<]*)</span>", blk)
        g = re.search(r'class="btn-map" href="([^"]+)"', blk)
        v = places.get(g.group(1)) if g else None
        if not v and cid in agency and hotel:
            # 旅行社 7 家 2026-12-23 并进来时 OSRM 车程还没取到：先写直线公里并对坐标重算；
            # 一旦把这家补进 seoul-drive-times.json 的 places，就走下面跟别家一样的车程规则
            info = snap.get(g.group(1).replace("&amp;", "&")) or {}
            km = haversine((float(hotel["naver_lat"]), float(hotel["naver_lng"])), (float(info["naver_lat"]), float(info["naver_lng"])))
            x = re.fullmatch(r"直线约 ([\d.]+) 公里", cn.group(1).strip())
            y = re.fullmatch(r"about ([\d.]+) km in a straight line", en.group(1).strip()) if en else None
            if not x or not y or x.group(1) != y.group(1) or abs(float(x.group(1)) - km) > 0.1:
                bad.append(f"{page}:{ln}  {cid}（旅行社推荐、车程表还没有它）要写「直线约 {km:.1f} 公里」且中英同值：{cn.group(1)}／{en.group(1) if en else None}")
            continue
        if not v:
            bad.append(f"{page}:{ln}  {cid} 有「离酒店」却在 seoul-drive-times.json 里查不到这张卡的 place_url")
            continue
        walk = v["straight_km"] < 1.0
        if walk:
            n_walk += 1
            x = re.fullmatch(r"直线约 ([\d.]+) 公里", cn.group(1))
            y = re.fullmatch(r"about ([\d.]+) km in a straight line", en.group(1).strip()) if en else None
            if not x or not y or x.group(1) != y.group(1) or abs(float(x.group(1)) - v["straight_km"]) > 0.1:
                bad.append(f"{page}:{ln}  {cid} 离酒店只 {v['straight_km']} 公里（步行可达），要写「直线约 X 公里」且中英同值：{cn.group(1)}／{en.group(1) if en else None}")
            continue
        n_car += 1
        want = v["minutes"]
        got_cn = re.fullmatch(r"车程约 (.+)", cn.group(1).strip())
        got_cn = _cn_minutes(got_cn.group(1)) if got_cn else None
        e = re.fullmatch(r"about (.+?) by car", en.group(1).strip()) if en else None
        got_en = _en_minutes(e.group(1)) if e else None
        if got_cn != want:
            bad.append(f"{page}:{ln}  {cid} 离酒店写「{cn.group(1)}」，JSON 里是车程 {want} 分钟（直线 {v['straight_km']} 公里，该写车程不是直线）")
        if got_en != want:
            bad.append(f"{page}:{ln}  {cid} 英文 From the hotel 写「{en.group(1) if en else None}」，应是 about {want} min by car")
    if n_car < 20 or n_walk < 3:
        bad.append(f"{page}: 第 18 项只读到 {n_car} 张车程卡、{n_walk} 张步行卡，检查本身可能失效")
    # ③ 逐日各段
    def legfmt(key):
        return legs[key]["minutes"] if key in legs else None
    LEGS = [
        ("icn_cvs", 1, r"先去酒店附近的便利店，车程约 ([^，。<]+)", r"the drive takes about ([^.;,<]+)"),
        ("icn_t1_hotel", 1, r"(?:<h4><span class=\"cn\">抵达仁川 T1</span><span class=\"en\">Arrive at Incheon T1</span></h4><div class=\"s\"><span class=\"cn\">)车程约 ([^，。<]+)",
         r"(?:the drive takes about |<div class=\"s\"><span class=\"cn\">[^<]*</span><span class=\"en\">The drive takes about )([^.,<]+?)(?:\.|,| so )"),
        ("hotel_everland", 1, r"出发 → 龙仁 Everland</span><span class=\"en\">[^<]*</span></h4><div class=\"s\"><span class=\"cn\">车程约 ([^，。<]+)", r"The drive takes about ([^;,<.]+?)[;,.]"),
        ("hotel_bounce", 1, r"出发 → Super Park</span><span class=\"en\">[^<]*</span></h4><div class=\"s\"><span class=\"cn\">车程约 ([^，。<]+)", r"The drive takes about ([^;,<.]+?)[;,.]"),
        ("hotel_the_hyundai_seoul", 1, r"出发 → 汝矣岛 The Hyundai Seoul</span><span class=\"en\">[^<]*</span></h4><div class=\"s\"><span class=\"cn\">车程约 ([^，。<]+)", r"The drive takes about ([^;,<.]+?)[;,.]"),
        ("everland_starfield_suwon", 1, r"离开 Everland → Starfield 水原</span><span class=\"en\">[^<]*</span></h4><div class=\"s\"><span class=\"cn\">车程约 ([^，。<]+)", r"The drive takes about ([^;,<.]+?)[;,.]"),
    ]
    for key, times, cn_pat, _en_pat in LEGS:
        want = legfmt(key)
        if want is None:
            bad.append(f"seoul-drive-times.json 的 legs 缺 {key}")
            continue
        found = list(re.finditer(cn_pat, body))
        if len(found) != times:
            bad.append(f"{page}: 逐日车程「{key}」应有 {times} 处，实际找到 {len(found)} 处")
        for f in found:
            got = _cn_minutes(f.group(1))
            if got != want:
                bad.append(f"{page}:{line_of(body, f.start())}  {key} 车程写「{f.group(1)}」，JSON 是 {want} 分钟")
            # 同一个 .s 里的英文句：往后找最近的 "drive takes about X"
            tail = body[f.end(): f.end() + 700]
            em = re.search(r'<span class="en">[^<]*?drive takes about ([^.;,<]+?)(?: min\b|\.|;|,| so )', tail)
            em = em and _en_minutes(em.group(1) + (" min" if re.fullmatch(r"\d+", em.group(1).strip()) else ""))
            if em is None:
                # 英文写法：about 1 h 5 min / about 35 minutes
                mm = re.search(r'<span class="en">[^<]*?drive takes about (\d+ h(?: \d+ min)?|\d+ minutes?|\d+ min|\d+ hours?)', tail)
                em = _en_minutes(mm.group(1)) if mm else None
            if em != want:
                bad.append(f"{page}:{line_of(body, f.start())}  {key} 英文车程应是 {want} 分钟，实际读到 {em}")
    # 水原卡「离 Everland」
    sw = re.search(r"<strong>离 Everland：</strong>车程约 ([^<]+)</span>", body)
    if not sw or _cn_minutes(sw.group(1)) != legfmt("everland_starfield_suwon"):
        bad.append(f"{page}:{line_of(body, sw.start()) if sw else 0}  水原卡「离 Everland」要等于 JSON 的 everland_starfield_suwon（{legfmt('everland_starfield_suwon')} 分钟）")
    swe = re.search(r"<strong>From Everland:</strong>\s*about (.+?)(?: minutes?| min) by car", body)
    if not swe or _en_minutes(swe.group(1) + " min") != legfmt("everland_starfield_suwon"):
        bad.append(f"{page}:{line_of(body, swe.start()) if swe else 0}  水原卡英文「From Everland」要等于 JSON 的 everland_starfield_suwon（{legfmt('everland_starfield_suwon')} 分钟）；中英要同值")
    # 到达时刻：出发钟点 + 车程（+ D1 的入境时间）
    def hm_add(hm, minutes):
        h, mi = map(int, hm.split(":"))
        t = (h * 60 + mi + minutes) % 1440
        return f"{t // 60:02d}:{t % 60:02d}"
    arr = dj.get("_meta", {}).get("arrivals", {})
    def arrive(key):
        a = arr.get(key)
        if not a or a.get("leg") not in legs:
            bad.append(f"seoul-drive-times.json 的 _meta.arrivals 缺 {key}（到达时刻要由车程推出来）")
            return None
        return hm_add(a["from"], legs[a["leg"]]["minutes"] + a.get("extra_min", 0))
    ARR = [
        ("d1_cvs", r"<div class=\"t\"><span class=\"cn\">约 (\d\d:\d\d)</span><span class=\"en\">About \d\d:\d\d</span></div><h4><span class=\"cn\">便利店买东西", r"<span class=\"en\">About (\d\d:\d\d)</span></div><h4><span class=\"cn\">便利店买东西", 1),
        ("d1_hotel", r"<strong>约 (\d\d:\d\d) 到酒店</strong>", r"you reach the hotel <strong>at about (\d\d:\d\d)</strong>", 1),
        ("d1_hotel", r"<div class=\"t\"><span class=\"cn\">约 (\d\d:\d\d)</span><span class=\"en\">About \d\d:\d\d</span></div><h4><span class=\"cn\">到酒店", r"<span class=\"en\">About (\d\d:\d\d)</span></div><h4><span class=\"cn\">到酒店", 1),
        ("d2_everland_leave", r"车程约 [^，。<]+，约 (\d\d:\d\d) 到（Starfield", r"so you arrive at about (\d\d:\d\d) \(Starfield", 1),
        ("d4_bounce", r"车程约 [^，。<]+，约 (\d\d:\d\d) 到，Super Park", r"so you arrive at about (\d\d:\d\d); Super Park", 1),
        ("d5_hyundai", r"车程约 [^，。<]+，约 (\d\d:\d\d) 到，百货", r"so you arrive at about (\d\d:\d\d); the store", 1),
        ("d6_icn", r"<span class=\"cn\">约 (\d\d:\d\d)</span><span class=\"en\">About \d\d:\d\d</span></div><h4><span class=\"cn\">抵达仁川 T1", r"<span class=\"en\">About (\d\d:\d\d)</span></div><h4><span class=\"cn\">抵达仁川 T1", 1),
    ]
    for key, cn_pat, en_pat, times in ARR:
        want = arrive(key)
        for lang, pat in (("中文", cn_pat), ("英文", en_pat)):
            found = list(re.finditer(pat, body))
            if len(found) != times:
                bad.append(f"{page}: 到达时刻「{key}」{lang}应有 {times} 处，实际找到 {len(found)} 处")
            for f in found:
                if want and f.group(1) != want:
                    bad.append(f"{page}:{line_of(body, f.start())}  到达时刻「{key}」{lang}写 {f.group(1)}，由出发钟点＋车程算出应是 {want}")
    # ④ 旧值
    for ph in dj.get("stale_westin_phrases", []) + dj.get("stale_unscaled_phrases", []):
        for m in re.finditer(re.escape(ph), body):
            bad.append(f"{page}:{line_of(body, m.start())}  还留着旧车程说法「{ph}」（按旧酒店或没乘系数算的）")
    # ⑤ 声明恰好一处：「再多留三成时间」，成数由 factor 算出
    pct = round((factor - 1) * 100)
    cn_digit = "零一二三四五六七八九"
    cheng = round((factor - 1) * 10)
    cn_say = f"再多留{cn_digit[cheng]}成时间" if 0 < cheng < 10 else None
    en_say = f"{pct}% extra time"
    n_note = len(re.findall(re.escape(cn_say or "再多留"), body))
    n_note_en = len(re.findall(re.escape(en_say), body))
    n_old = len(re.findall(r"不含塞车|traffic jams are not included|not including traffic|excluding traffic", body))
    if n_old:
        bad.append(f"{page}: 还留着旧声明「不含塞车」（现在要写「车程按一般路况再多留{cn_digit[cheng] if 0 < cheng < 10 else '？'}成时间估算；上下班尖峰仍可能更久」）")
    if n_note != 1 or n_note_en != 1:
        bad.append(f"{page}: 声明「{cn_say}」中英各要恰好一处（实用资讯「交通」行），实际中文 {n_note}／英文 {n_note_en} 处（系数 {factor}）")
    else:
        i = body.find(cn_say)
        row = body.rfind('<div class="row">', 0, i)
        tail = body[i:i + 80]
        if body.find("<span class=\"cn\">交通</span>", row, i) < 0 or body.rfind('<section id="info">', 0, i) < 0:
            bad.append(f"{page}:{line_of(body, i)}  车程声明要写在实用资讯的「交通」行里")
        if "上下班尖峰仍可能更久" not in tail or "rush hour can still take longer" not in body:
            bad.append(f"{page}:{line_of(body, i)}  车程声明后要接「上下班尖峰仍可能更久」（英文 rush hour can still take longer）")
    return bad


def check_everland_guide(page, src):
    """第 19 项：D2 爱宝乐园详细介绍（2026-12-05 用户：「爱宝乐园详细也写下去，室内玩乐有什么，什么种类的比较多」）。
    事实正本 tools/lib/seoul-everland.json（爱宝官网设施清单与 1/4 时间表，CI 读回，每条记来源）。
    ① #d2-everland 卡里有且只有一块 #d2-everland-guide，每个标题／段落／条目中英成对；
    ② 总览：各类设施数量、哪档身高最多，页面数字等于 JSON；
    ③ 五个园区、室内清单、动物乐园一条带各动物区 1/4 时间（Tiger Valley／Lost Valley／Safari World）、停运名单（含 Amazon Express）、1/4 时间表、
       两个孩子的身高线与上限、双胞胎熊猫离开、Space Tour 周一放哪部片，全部对得上 JSON；
    ④ 来源网址齐全；整块不准有叫读者自己查／问的字样。"""
    bad = []
    if not os.path.exists(EVERLAND_JSON):
        return [f"{os.path.relpath(EVERLAND_JSON, REPO)} 不存在：爱宝的事实要有数据来源，不准凭印象写"]
    ej = json.load(open(EVERLAND_JSON, encoding="utf-8"))
    for need in ("fetched", "source", "pages"):
        if not ej.get("_meta", {}).get(need):
            bad.append(f"seoul-everland.json 的 _meta 缺 {need}（取得日期、来源）")
    hb = ej["height_bands"]
    if hb["ge130"] + hb["110_120"] + hb["le105"] + hb["none"] != ej["counts"]["attractions"]:
        bad.append("seoul-everland.json 身高分档加起来不等于游乐设施总数")
    if src.count('id="d2-everland-guide"') != 1:
        return bad + [f"{page}: #d2-everland-guide 应恰好一块，实际 {src.count('id=\"d2-everland-guide\"')}"]
    st = src.index('<div class="stop" id="d2-everland">')
    gi = src.index('<div class="evg" id="d2-everland-guide">')
    end = src.index('\n</div>\n\n<div class="tl">', gi)
    if not (st < gi < end) or src.find('<div class="stop" id=', st + 10) < end:
        bad.append(f"{page}:{line_of(src, gi)}  爱宝详细介绍要放在 #d2-everland 这张卡里面")
    blk = src[gi:end + 1]
    ln = line_of(src, gi)
    # ① 中英成对
    for tag in ("h5", "p", "li"):
        for m in re.finditer(rf"<{tag}>(.*?)</{tag}>", blk, re.S):
            if m.group(1).count('<span class="cn">') != 1 or m.group(1).count('<span class="en">') != 1:
                bad.append(f"{page}:{ln + blk[:m.start()].count(chr(10))}  <{tag}> 要恰好一对 cn／en：{re.sub('<[^>]+>', '', m.group(1))[:30]}")
    cn_all = " ".join(re.findall(r'<span class="cn">(.*?)</span>', blk, re.S))
    en_all = " ".join(re.findall(r'<span class="en">(.*?)</span>', blk, re.S))
    cn_txt, en_txt = re.sub(r"<[^>]+>", "", cn_all), re.sub(r"<[^>]+>", "", en_all)
    for pat in [r"请(自行|自己|先)?(查|问|确认|看)", r"自行", r"自己(去)?(查|问)", r"(?i)please (check|confirm|ask)", r"(?i)check (the|with|on)", r"(?i)look it up"]:
        for lang, t in (("中文", cn_txt), ("英文", en_txt)):
            for m in re.finditer(pat, t):
                bad.append(f"{page}:{ln}  爱宝介绍{lang}里有叫读者自己查／问的字样：「{m.group(0)}」（用户 2026-11-22：不要让他们自己去查证）")
    # 分段
    secs = {}
    for m in re.finditer(r'<h5><span class="cn">([^<]*)</span>.*?</h5>(.*?)(?=<h5>|<div class="src">|\Z)', blk, re.S):
        secs[m.group(1)] = m.group(2)
    def sec(prefix):
        for k, v in secs.items():
            if k.startswith(prefix):
                return v
        bad.append(f"{page}:{ln}  爱宝介绍缺「{prefix}」那一段")
        return ""
    def lis(txt, lang):
        return [re.sub(r"<[^>]+>", "", x) for x in re.findall(rf'<span class="{lang}">(.*?)</span>', txt, re.S)]
    def has_li(txt, lang, *needles):
        return any(all(n in l for n in needles) for l in lis(txt, lang))
    # ② 总览
    ov = sec("一句话总览")
    ov_cn, ov_en = " ".join(lis(ov, "cn")), " ".join(lis(ov, "en"))
    c = ej["counts"]
    for key, cp, ep in [("attractions", r"游乐设施 (\d+) 项", r"(\d+) rides and play facilities"), ("animals", r"动物 (\d+) 项", r"(\d+) animal facilities"), ("shows", r"表演 (\d+) 项", r"and (\d+) shows")]:   # 2026-12-05 验收：餐厅／商店／便利设施的数量不写（读者用不上），只留设施种类三项
        for lang, pat, t in (("中", cp, ov_cn), ("英", ep, ov_en)):
            m = re.search(pat, t)
            if not m or int(m.group(1)) != c[key]:
                bad.append(f"{page}:{ln}  总览（{lang}）{key} 应是 {c[key]}，页面写 {m.group(1) if m else '没写'}")
    easy = hb["le105"] + hb["none"]
    # 2026-12-05 验收：身高一句只讲两个数（≤105 厘米或不限的项数、130 厘米以上的刺激型项数），不再写 110–120 厘米那一档
    for lang, pat, t in (("中", r"46 项中有 (\d+) 项身高要求在 105 厘米以下或没有限制，要 130 厘米以上才能玩的刺激型只有 (\d+) 项", ov_cn),
                         ("英", r"(\d+) of the 46 have a minimum height of 105 cm or less, or none at all, and only (\d+) thrill rides need 130 cm or more", ov_en)):
        m = re.search(pat, t)
        if not m or [int(x) for x in m.groups()] != [easy, hb["ge130"]]:
            bad.append(f"{page}:{ln}  总览（{lang}）身高分档应是 {easy}／{hb['ge130']}，页面写 {m.groups() if m else '没写'}")
    for lang, pat, t in (("中", r"餐厅 \d+ 家|便利设施 \d+ 处|礼品店 \d+ 家|拍照点 \d+ 处", ov_cn), ("英", r"\d+ restaurants|\d+ service points|\d+ gift shops|\d+ photo spot", ov_en)):
        m = re.search(pat, t)
        if m:
            bad.append(f"{page}:{ln}  总览（{lang}）不写餐厅／商店／便利设施的数量（读者用不上，用户 2026-12-05）：「{m.group(0)}」")
    zn = sec("五个园区")
    for z_cn, z_en in [("环球市集", "Global Fair"), ("美洲探险", "American Adventure"), ("魔法乐园", "Magic Land"), ("欧洲探险", "European Adventure"), ("动物乐园", "Zootopia")]:
        if not has_li(zn, "cn", z_cn) or not has_li(zn, "en", z_en):
            bad.append(f"{page}:{ln}  五个园区缺「{z_cn}／{z_en}」")
    m = re.search(r"有 (\d+) 项（", " ".join(lis(zn, "cn")))
    if not m or int(m.group(1)) != c["magic_land_rides"]:
        bad.append(f"{page}:{ln}  魔法乐园项数应是 {c['magic_land_rides']}，页面写 {m.group(1) if m else '没写'}")
    # ③ 室内
    ind = sec("室内的有这些")
    for name in ej["indoor"]:
        if not has_li(ind, "cn", name) or not has_li(ind, "en", name):
            bad.append(f"{page}:{ln}  室内清单缺「{name}」（中英都要写）")
    # 2026-12-30 读者视角：照片大图、韩文卡开着时按手机返回键会整本退出去——两个 open 都要 ovPush()
    for fn in ("lbOpen", "kcOpen"):
        m = re.search(rf"\nfunction {fn}\(.*?\n}}", src, re.S)
        if not m or "ovPush()" not in m.group(0):
            bad.append(f"{page}: {fn} 没有 ovPush()，手机返回键会直接离开手册")
    # 2026-12-31 用户：「照你的建议，雪夜加每章不同小图」——八章各有自己的图，不准重复
    ico = re.findall(r'\n#(\w+) \.sec-head \.rule \{ background-image: (url\([^\n]+\)) !important', src)
    if len(ico) != 8 or len({u for _, u in ico}) != 8 or any(f'<section id="{k}"' not in src for k, _ in ico):
        bad.append(f"{page}: 八个章节标题要各有一张不同的小图，现有 {len(ico)} 张")
    # 2026-12-31 用户：「好 就照这个版本上线」——冬天雪景在页首；旅行期间要缩矮（不挡当天行程），减少动态效果时雪要停
    for need, why in (('class="wsc"', "页首雪景"), ('class="wsn"', "飘雪层"), (".td.live .wsc", "旅行期间缩矮"), (".wsn::before, .wsn::after { animation: none; }", "减少动态效果时停雪")):
        if need not in src:
            bad.append(f"{page}: 冬天设计缺「{why}」（{need}）")
    # 2026-12-30 读者视角：英文侧日期写「3 Jan」，不写 1/3（马来西亚读者会读成 3 月 1 日）
    for m in re.finditer(r'<span class="en">((?:(?!<span class="cn">|<div|</div>).)*?)</span>', src):
        x = re.search(r"(?<![\d/])1/[2-8](?![\d/])", re.sub(r"<[^>]+>", "", m.group(1)))
        if x:
            bad.append(f"{page}:{line_of(src, m.start())}  英文日期写了 {x.group(0)}，要写「{x.group(0)[2:]} Jan」")
    # 2026-12-30 用户：「我的经验他们肯定不会去动物园」「动物园区就算没有详细解释都可以 少点话」——动物园区只留一句，不准写回熊猫馆、野生动物园等细节
    for w in ("熊猫", "Panda", "Safari", "Tiger Valley", "Lost Valley", "海豹"):
        if w in src[st:end]:
            bad.append(f"{page}:{ln}  爱宝卡又写了动物园细节「{w}」（用户 2026-12-30：不去动物园，少点话）")
    for lang, unit, t in (("中", " 厘米", " ".join(lis(ind, "cn"))), ("英", " cm", " ".join(lis(ind, "en")))):
        gap = r"[^厘]*?" if lang == "中" else r"(?:(?!\d+ cm).)*?"
        m = re.search(rf"Space Tour{gap}(\d+){re.escape(unit)}", t)
        if not m or int(m.group(1)) != ej["min_height_cm"]["Space Tour"]:
            bad.append(f"{page}:{ln}  室内清单（{lang}）Space Tour 身高线应是 {ej['min_height_cm']['Space Tour']}{unit}，页面写 {m.group(1) if m else '没写'}")
    films = ej["space_tour_films"]
    for lang, t in (("中", " ".join(lis(ind, "cn"))), ("英", " ".join(lis(ind, "en")))):
        for f in films.values():
            if f not in t:
                bad.append(f"{page}:{ln}  Space Tour（{lang}）要写片名《{f}》")
    # Dream Tour 精选行程（2026-12-10：Select Tour，含 Q-Pass；这一段的内容由第 33 项守）
    dt = sec("Dream Tour 精选行程")
    # 停运＋时间
    wt = sec("冬季停运和时间")
    for name in ej["closed_0104"]:
        if not has_li(wt, "cn", name) or not has_li(wt, "en", name):
            bad.append(f"{page}:{ln}  1/4 停运名单缺「{name}」")
    if ej["park_close"] not in " ".join(lis(wt, "cn")) or ej["park_close"] not in " ".join(lis(wt, "en")):
        bad.append(f"{page}:{ln}  要写乐园开到 {ej['park_close']}")
    for name, hrs in ej["hours_0104"].items():
        for lg, lgname in (("cn", "中"), ("en", "英")):
            rows = [l for t in (ind, zn) for l in lis(t, lg) if name in l and (t is ind or "Zootopia" in l or "动物乐园" in l)]   # 五个园区里只有动物乐园那条带时间
            if not rows:
                bad.append(f"{page}:{ln}  {name} 的时间表（{lgname}）没写，应含 {hrs}")
            for l in rows:
                if hrs not in l:
                    bad.append(f"{page}:{ln}  {name} 的时间表（{lgname}）应写 {hrs}：{l[:40]}")
    # 孩子（2026-12-09 用户给了身高：约 140、158 厘米；并说「小孩子不玩过山车」。改按身高讲，不按年龄讲）
    kd = sec("适合两个孩子")
    kids = ej["kids"]
    kd_cn, kd_en = " ".join(lis(kd, "cn")), " ".join(lis(kd, "en"))
    # 用户 2026-12-09「小孩子不玩过山车」：这一段不准出现过山车类设施名（含停开的 monimo-RUSH；名单以官网设施名与页面说明里的「过山车」「Coaster」为准）。
    # 拿不准是不是过山车的（页面与官网数据都没写类型）不进这张表，也不进推荐清单，见 seoul-everland.json 的 kids.unsure_type。
    COASTERS = ["Rolling X-Train", "Dragon Coaster", "Racing Coaster", "monimo-RUSH", "T Express"]   # 泛称「过山车／roller coasters」允许出现（说「不推荐过山车」），具体设施名不准
    for name in COASTERS:
        for lang, t in (("中", kd_cn), ("英", kd_en)):
            if name.lower() in t.lower() or re.search(r"[A-Z][A-Za-z’']+ Coaster", t):
                bad.append(f"{page}:{ln}  孩子段（{lang}）出现过山车类设施「{name}」（用户 2026-12-09：小孩子不玩过山车；推荐清单里不准有，连「不推荐某某」也不写名字）")
    # 身高：两个数都要写，段里不准再按年龄讲
    for h in kids["heights_cm"]:
        for lang, t, unit in (("中", kd_cn, " 厘米"), ("英", kd_en, " cm")):
            if str(h) not in t:
                bad.append(f"{page}:{ln}  孩子段（{lang}）要写两个孩子的身高 {kids['heights_cm']}，缺 {h}")
    for pat, lang, t in ((r"\d+ ?岁", "中", kd_cn), (r"\d+-year-old|aged \d+", "英", kd_en)):
        m = re.search(pat, t)
        if m:
            bad.append(f"{page}:{ln}  孩子段（{lang}）还在按年龄讲：「{m.group(0)}」，要按身高讲（用户 2026-12-09 给了身高）")
    hd = re.search(r'<h5><span class="cn">(适合两个孩子[^<]*)</span><span class="en">([^<]*)</span>', blk)
    if not hd or "140" not in hd.group(1) or "158" not in hd.group(1) or "140" not in hd.group(2) or "158" not in hd.group(2):
        bad.append(f"{page}:{ln}  孩子段标题要写身高 140、158（中英）")
    # 下限：最高的下限不超过孩子里较矮的那个，才能写「所有设施都够」；否则这句话就是错的
    top_min = max(ej["min_height_cm"].values())
    if top_min > min(kids["heights_cm"]):
        bad.append(f"{page}:{ln}  JSON 里有下限 {top_min} 厘米超过较矮孩子的 {min(kids['heights_cm'])}，孩子段「所有设施都够」那句要改写")
    if f"{top_min} 厘米" not in kd_cn or f"{top_min} cm" not in kd_en:
        bad.append(f"{page}:{ln}  孩子段要写「最高下限 {top_min} 厘米」（中英）")
    for name, h in ej["min_height_cm"].items():
        if h == min(kids["heights_cm"]) and name in kids["recommended"]:
            for lang, t in (("中", kd_cn), ("英", kd_en)):
                if not re.search(rf"{re.escape(name)}[^。;；]*?{h}[^。;；]*?(刚好够|just enough|just makes it)", t):
                    bad.append(f"{page}:{ln}  {name} 下限 {h} 刚好等于较矮孩子的身高，孩子段（{lang}）要照实写「刚好够」")
    # 推荐清单：名单正本在 JSON kids.recommended；每个都要有身高线、1/4 没停运、不是过山车；段里每个设施名对得上
    for name in kids["recommended"]:
        if name in ej["closed_0104"] or name in COASTERS:
            bad.append(f"seoul-everland.json kids.recommended 里的 {name} 是停开或过山车，不准推荐")
        for lang, t, unit in (("中", kd_cn, " 厘米"), ("英", kd_en, " cm")):
            if name not in t:
                bad.append(f"{page}:{ln}  孩子段（{lang}）推荐清单缺 {name}")
                continue
            if name in ej["min_height_cm"]:
                gap = r"[^厘]*?" if lang == "中" else r"(?:(?!\d+ cm).)*?"
                m = re.search(rf"{re.escape(name)}{gap}(\d+){re.escape(unit)}", t)
                if not m or int(m.group(1)) != ej["min_height_cm"][name]:
                    bad.append(f"{page}:{ln}  孩子段（{lang}）{name} 身高线应是 {ej['min_height_cm'][name]}{unit}，页面写 {m.group(1) if m else '没写'}")
    for name in ej["closed_0104"]:
        if name in kd_cn or name in kd_en:
            bad.append(f"{page}:{ln}  孩子段不准出现 1/4 停运的 {name}（推荐清单只收当天有开的）")
    # 上限：照 JSON 写，并按孩子身高讲「超过／还在范围内」
    for name, h in ej["max_height_cm"].items():
        for lang, t, unit in (("中", kd_cn, " 厘米"), ("英", kd_en, " cm")):
            gap = r"[^厘]*?" if lang == "中" else r"(?:(?!\d+ cm).)*?"
            m = re.search(rf"{re.escape(name)}{gap}[–-](\d+){re.escape(unit)}", t)
            if not m or int(m.group(1)) != h:
                bad.append(f"{page}:{ln}  孩子段（{lang}）{name} 身高上限应是 {h}{unit}，页面写 {m.group(1) if m else '没写'}")
    over_both = [n for n, h in ej["max_height_cm"].items() if h < min(kids["heights_cm"])]
    over_one = [n for n, h in ej["max_height_cm"].items() if min(kids["heights_cm"]) <= h < max(kids["heights_cm"])]
    for n in over_both:   # 两个孩子都超过上限 → 页面不能写「还在范围内」
        seg_cn = re.search(rf"{re.escape(n)}[^；;。]*", kd_cn)
        if seg_cn and "范围内" in seg_cn.group(0):
            bad.append(f"{page}:{ln}  {n} 上限 {ej['max_height_cm'][n]} 低于两个孩子的身高，不能写「范围内」")
    for n in over_one:    # 只有较高的孩子超过上限 → 要写成「较矮的还在范围内、较高的超过」，不能一概写成都不能玩
        seg = re.search(rf"{re.escape(n)}.*?(?=。|</span>)", kd_cn)
        if not seg or "范围内" not in seg.group(0) or str(max(kids['heights_cm'])) not in seg.group(0):
            bad.append(f"{page}:{ln}  {n} 上限 {ej['max_height_cm'][n]} 介于两个孩子身高之间：要写「约 {min(kids['heights_cm'])} 厘米的还在范围内、{max(kids['heights_cm'])} 厘米的超过」，不能写成两个都超过")
    # ④ 来源网址不写在页面上（2026-12-06 读者视角：资料来源是给编辑看的，不是给读者看的；来源记在 seoul-everland.json 的 _meta）
    if '<div class="src">' in blk:
        bad.append(f"{page}:{ln}  爱宝介绍里不准有「资料来源」块（<div class=\"src\">）；来源只记在 tools/lib/seoul-everland.json")
    return bad


# ---- 20. 玩乐区评分门槛＋8 家新增电玩城（2026-12-05）----
# 门槛（CLAUDE.md）：一般地点 Google ≥4.2；电玩城／体感运动等游艺设施 ≥3.8。玩乐区里「电玩城 · 夹娃娃」组全按 3.8，其余按 4.2，
# 例外是 VR Zone COEX（VR 游艺设施，3.8）。低于门槛的只准出现在下面这张破例名单里，名单外的一律拦，门槛本身不放宽。
AMUSEMENT_38 = {"fun-vrzone"}
RATING_EXCEPTIONS = {
    # 用户 2026-12-05 原话：「Fun City 两家都放」。水原 Google 3.0（只有 4 则），高阳 Google 没有评分；两家 Naver 评论多（279／117 则）、
    # 都是 Starfield 商场里的大型电玩城。快照里要有 rating_override_note 写明这件事。
    "fun-funcitysuwon": "Fun City Starfield 水原：Google 3.0（4 则）",
    "fun-funcitygoyang": "Fun City Starfield 高阳：Google 无评分",
    # 用户 2027-01-01：「找球星和one peace卡 pokemon他们不要了」——TCG24 离酒店最近，两边都没有评分
    "fun-tcg24": "TCG24 蚕室：Google 无评分",
    # 用户 2026-12-31 原话：「另外三家球星卡店也放进手册」（MAPI 不在 Naver、没有店家照片，写进同一园区的 BS 那张卡）
    "fun-fourcards": "4CARDS 狎鸥亭：Google 4.1（12 则）",
    "fun-bscards": "BS Sports Cards：Google 无评分",
}
NEW_ARCADES = {  # 卡片 id: (Naver 店名, 顺路的日子（2026-12-09 对调后 Galaxy 在 1/3；Guri 2026-12-30 照 Naver 补齐每天时间，顺路写「离 Galaxy」）, 有没有「未满 18 岁可待到 22:00」)
    "fun-zzangsuwon": ("짱오락실 수원역점", "1/4", True), "fun-funcitysuwon": ("펀시티 스타필드 수원점", "1/4", True),
    "fun-ppyong": ("뿅뿅오락실", "1/3", True), "fun-zzangguri": ("짱오락실 구리돌다리점", "Galaxy", True),
    "fun-zzanggu": ("짱구게임장", None, True), "fun-zzangsangam": ("짱오락실 상암동 메가박스점", None, True),
    "fun-funcitygoyang": ("펀시티 스타필드고양점", None, True), "fun-action": ("액션 영등포 타임스퀘어점", "1/7", True),
}
EXCLUDED_ARCADES = ["게임천국", "게임랜드", "액트몬", "PSR", "TFL", "삼산"]  # 用户：小店换掉；PSR、TFL、仁川삼산 不要


def check_fun_ratings(page, src):
    """第 20 项：玩乐区评分门槛（破例只准名单里的 Fun City 两家，且快照要有 rating_override_note）＋8 家新增电玩城的事实
    （每张都在电玩城组里、写了顺路的日子、当天营业时间、未成年人 22:00 规定、离酒店车程；用户不要的店不准出现）。"""
    snap = json.load(open(SNAP, encoding="utf-8"))
    bad = []
    fa, fb = src.find('<section id="fun">'), src.find('<section id="info">')
    sec = src[fa:fb]
    grp = [(m.start(), m.group(1), m.group(0)) for m in re.finditer(r'<div class="grp"><span class="cn">([^<]*)</span><span class="en">([^<]*)</span></div>', sec)]
    cards = list(re.finditer(r'<div class="evt" id="(fun-[a-z0-9]+)">(.*?)\n</div>\n</div>', sec, re.S))
    if len(grp) != 4 or len(cards) < 29:
        return [f"{page}: 玩乐区只读到 {len(grp)} 个分组、{len(cards)} 张卡，第 20 项检查本身可能失效"]
    arcade_n = 0
    for m in cards:
        cid, blk = m.group(1), m.group(2)
        ln = line_of(src, fa + m.start())
        g = re.search(r'class="btn-map" href="([^"]+)"', blk)
        info = snap.get(g.group(1)) if g else None
        if not info:
            continue  # 第 3 项会报
        is_arcade = m.start() < grp[1][0]
        arcade_n += is_arcade
        need = 3.8 if (is_arcade or cid in AMUSEMENT_38) else 4.2
        gr = info.get("google_rating")
        low = gr is None or float(gr) < need
        if low and cid not in RATING_EXCEPTIONS:
            bad.append(f"{page}:{ln}  {cid} Google 评分 {gr}，低于门槛 {need}，又不在破例名单 RATING_EXCEPTIONS 里（门槛不放宽，要放行就得用户明说并写进名单）")
        if cid in RATING_EXCEPTIONS:
            if not low:
                bad.append(f"{page}:{ln}  {cid} 评分 {gr} 已过门槛 {need}，不需要破例，从 RATING_EXCEPTIONS 拿掉")
            if not (info.get("rating_override_note") or "").strip():
                bad.append(f"{page}:{ln}  {cid} 在破例名单里，快照缺 rating_override_note（写明谁拍板、为什么放行）")
        elif info.get("rating_override_note"):
            bad.append(f"{page}:{ln}  {cid} 不在破例名单里，快照却写了 rating_override_note")
    for cid in RATING_EXCEPTIONS:
        if not any(m.group(1) == cid for m in cards):
            bad.append(f"{page}: 破例名单里的 {cid} 在页面上找不到")
    # 8 家新增
    if f"（{arcade_n} 处）" not in grp[0][1] or f"({arcade_n})" not in grp[0][2]:
        bad.append(f"{page}:{line_of(src, fa + grp[0][0])}  电玩城组标题的数字要等于组里的卡片数 {arcade_n}：{grp[0][1]}")
    by_id = {m.group(1): m for m in cards}
    for cid, (ko, day, youth) in NEW_ARCADES.items():
        m = by_id.get(cid)
        if not m:
            bad.append(f"{page}: 新增电玩城 {cid}（{ko}）不在页面上")
            continue
        blk, ln = m.group(2), line_of(src, fa + m.start())
        if m.start() > grp[1][0]:
            bad.append(f"{page}:{ln}  {cid} 要放在「电玩城 · 夹娃娃」组里")
        if f'<div class="orig">{ko}</div>' not in blk:
            bad.append(f"{page}:{ln}  {cid} 的 .orig 要是 Naver 店名 {ko}")
        d_cn = re.search(r'<div class="desc"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', blk, re.S)
        if not d_cn:
            bad.append(f"{page}:{ln}  {cid} 缺说明")
            continue
        cn, en = d_cn.group(1), d_cn.group(2)
        near = re.search(r"<strong>顺路：</strong>([^<]*)", cn)
        near_en = re.search(r"<strong>Fits the day:</strong>([^<]*)", en)
        if day is None:   # 2027-01-01 起行程不去高阳那边，这几家不准再写顺路（卡保留）
            if near or near_en:
                bad.append(f"{page}:{ln}  {cid} 已不顺路，不准写「顺路／Fits the day」")
        elif not near or day not in near.group(1) or not near_en or (f"{day[2:]} Jan" if day.startswith("1/") else day) not in near_en.group(1):
            bad.append(f"{page}:{ln}  {cid} 要写顺路的日子 {day}（中：顺路／英：Fits the day）")
        hr = re.search(r"<strong>营业时间：</strong>([^<]*)", cn)
        if not hr or not re.search(r"\d{1,2}/\d{1,2}", hr.group(1)) or not re.search(r"\d{1,2}:\d{2}\s*[–\-]\s*(?:次日\s*)?\d{1,2}:\d{2}", hr.group(1)):
            bad.append(f"{page}:{ln}  {cid} 要写带日期和确切时刻的营业时间")
        if youth != ("未满 18 岁可待到 22:00（韩国法规）" in cn) or youth != ("may stay until 22:00 (Korean law)" in en):
            bad.append(f"{page}:{ln}  {cid} 「未满 18 岁可待到 22:00（韩国法规）」中英应{'有' if youth else '没有'}")
        if not re.search(r"<strong>离酒店：</strong>车程约 \d+ 分钟", cn) or "<strong>From the hotel:</strong> about" not in en:
            bad.append(f"{page}:{ln}  {cid} 要写「离酒店：车程约 X 分钟」")
        if len(re.findall(r"<span class=\"chip\">", blk)) < 2 or "data-share" not in blk:
            bad.append(f"{page}:{ln}  {cid} 缺标签或分享按钮")
    # G-Plex 新村（fun-gplex）2026-12-08 用户拍板拿掉：「G-Plex 没有就拿走」。Naver 搜不到它，同一地址上 Naver 只有另一家
    # 「대빵오락실 신촌점」，确认不了 G-Plex 还在营业。页面、地点状态快照、车程数据里都不准再出现（含 Naver 上同址那家）。
    gone_re = re.compile(r"(?i)\bg-?plex|fun-gplex|added_gplex|지플렉스|대빵오락실")
    for label, text in ((page, src), ("seoul-place-status.json", open(SNAP, encoding="utf-8").read()),
                        ("seoul-drive-times.json", open(DRIVE_JSON, encoding="utf-8").read())):
        for m in gone_re.finditer(text):
            bad.append(f"{label}:{line_of(text, m.start())}  G-Plex 新村 2026-12-08 已删（Naver 查无此店，用户：「没有就拿走」），「{m.group(0)}」不准回来")
    for w in EXCLUDED_ARCADES:
        for m in re.finditer(w, src):
            bad.append(f"{page}:{line_of(src, m.start())}  用户不要的电玩城「{w}」不准出现")
        for u, v in snap.items():
            if w in (v.get("naver_title") or ""):
                bad.append(f"seoul-place-status.json 里有用户不要的电玩城 {v.get('naver_title')}")
    return bad


def check_fun_not_itinerary(page, src):
    """第 21 项（2026-12-05，用户：「1/3 行程已经整天在乐天世界」→ 拿掉玩乐区的乐天世界卡）：
    #fun 玩乐区里不准有跟逐日行程站点同一个 Google 地点的卡——行程里已经排了的地方，不该再当「备选玩乐」出现一次。
    做法：逐日 #itinerary 里每个 .stop 的 Google btn-map 链接，对照 #fun 每张卡的 Google btn-map 链接，同一个就红。
    乐天世界水族馆、Legend Sports、乐天塔圣诞市集（活动区已于 2026-12-21 移除）是别的地点，不在此列；#fun 里也不准再有 id=fun-lotte。"""
    import html as _html
    a = src.find('<section id="itinerary">')
    b = src.find("</section>", a) if a >= 0 else -1
    fa, fb = src.find('<section id="fun">'), src.find('<section id="info">')
    if a < 0 or b < 0 or fa < 0 or fb < 0:
        return [f"{page}: 找不到 #itinerary／#fun，第 21 项检查失效"]
    stops = {}
    for m in re.finditer(r'<div class="stop" id="([^"]+)">(.*?)(?=<div class="(?:stop|note|dayfoot|day)[ "]|</section>)', src[a:b], re.S):
        for g in re.finditer(r'<a class="btn-map" href="([^"]+)"', m.group(2)):
            stops.setdefault(_html.unescape(g.group(1)), []).append(m.group(1))
    if len(stops) < 8:
        return [f"{page}: 逐日站点只读到 {len(stops)} 个 Google 地点，第 21 项检查失效"]
    bad = []
    n = 0
    for m in re.finditer(r'<div class="evt" id="(fun-[a-z0-9]+)">(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        n += 1
        for g in re.finditer(r'<a class="btn-map" href="([^"]+)"', m.group(2)):
            u = _html.unescape(g.group(1))
            if u in stops:
                bad.append(f"{page}:{line_of(src, fa + m.start())}  玩乐卡 {m.group(1)} 与逐日站点 {stops[u]} 是同一个 Google 地点（行程已经排了，玩乐区不再放一张）")
    if n < 20:
        bad.append(f"{page}: 玩乐区只读到 {n} 张卡，第 21 项检查失效")
    if 'id="fun-lotte"' in src:
        bad.append(f"{page}:{line_of(src, src.find('id=\"fun-lotte\"'))}  玩乐区不再有 fun-lotte（乐天世界，1/3 行程已整天在乐天世界）")
    return bad


FOOD_DESC_MAX_CN = 302   # 最早 22 张旧卡里最长的一张（food-dandan）的中文字数
FOOD_DESC_MAX_EN = 646   # 同一张旧卡的英文字数


def check_food_desc_length(page, src):
    """#food 每张餐厅卡 .desc 的长度上限（第 22 项）。算法：去掉 HTML 标签与 <br> 后的字数，营业时间与离酒店也算在内。"""
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #food／#fun 区块，说明长度检查失效"]
    bad, n = [], 0
    for m in re.finditer(r'<div class="evt" id="(food-[^"]+)"[^>]*>(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        d = re.search(r'<div class="desc"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', m.group(2), re.S)
        if not d:
            continue
        n += 1
        cn = len(re.sub(r"<[^>]+>", "", d.group(1).replace("<br>", "")))
        en = len(re.sub(r"<[^>]+>", "", d.group(2).replace("<br>", " ")))
        ln = line_of(src, fa + m.start())
        if cn > FOOD_DESC_MAX_CN:
            bad.append(f"{page}:{ln}  {m.group(1)} 中文说明 {cn} 字，超过上限 {FOOD_DESC_MAX_CN}（照旧卡：地址、店型、招牌两三样加价位、不吃牛点名、营业时间，别写资料来源）")
        if en > FOOD_DESC_MAX_EN:
            bad.append(f"{page}:{ln}  {m.group(1)} 英文说明 {en} 字，超过上限 {FOOD_DESC_MAX_EN}（与中文同步缩短）")
    if n < 30:
        bad.append(f"{page}: 只找到 {n} 张餐厅说明，检查本身失效")
    return bad


def check_0104_more(page, src):
    """第 23 项（2026-12-06，用户从 1/4 候选里挑 5 家；同日拿掉其中的 Aino Shoten）：4 家烤肉的卡俱在、说明不超过 220 字、东滩店的关键事实照实写、
    1/4 午餐栏点名烤肉 4 家＋日料 2 家（东滩 12.4 公里超过 12 公里上限，不点名、只在文字里提一句）；
    **Aino Shoten（food-aino）不准回来**——用户 2026-12-06：「아이노쇼텐 拿掉，选择太少了」（中午能吃的饭只有生海鲜盖饭和牛肉杂炊，
    其余是意面和沙拉，对「不吃生、不吃牛、要有饭」的人不够）；整页（卡、午餐栏、日期筛选里的链接）、快照、车程表里都不准再有它。"""
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    food = src[fa:fb]
    bad = []
    want = {"food-jjipbulsuji": "bbq", "food-buyeon": "bbq", "food-jinjja": "bbq", "food-jjipbuldongtan": "bbq"}
    descs = {}
    for cid, cat in want.items():
        m = re.search(rf'<div class="evt" id="{cid}"[^>]*data-cat="{cat}"[^>]*>(.*?)\n</div>\n</div>', food, re.S)
        if not m:
            bad.append(f"{page}: 缺 #{cid} 卡（用户 2026-12-06 从 1/4 候选里挑的），或 data-cat 不是 {cat}")
            continue
        d = re.search(r'<div class="desc"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', m.group(1), re.S)
        cn = re.sub(r"<[^>]+>", "", d.group(1).replace("<br>", ""))
        descs[cid] = (cn, d.group(1), d.group(2))
        if len(cn) > 220:
            bad.append(f"{page}  {cid} 中文说明 {len(cn)} 字，用户要求新卡 ≤220 字")
        if not d.group(1).startswith("地址："):
            bad.append(f"{page}  {cid} 说明要以「地址：」开头（分享按钮读它）")
    # Aino Shoten 已拿掉（用户 2026-12-06）：页面、快照、车程表三处都不准再有
    for m in re.finditer(r"food-aino|Aino Shoten|아이노쇼텐", src):
        bad.append(f"{page}:{line_of(src, m.start())}  Aino Shoten 已被用户拿掉（午餐饭类只有生食与牛肉），不准再有「{m.group(0)}」")
    for sf in (SNAP, os.path.join(os.path.dirname(SNAP), "seoul-drive-times.json")):
        if os.path.exists(sf):
            raw = open(sf, encoding="utf-8").read()
            if re.search(r"food-aino|Aino Shoten|아이노쇼텐|%EC%95%84%EC%9D%B4%EB%85%B8%EC%87%BC%ED%85%90", raw):
                bad.append(f"{sf}  快照／车程表里还留着 Aino Shoten 的条目，要删")
    if "food-jjipbuldongtan" in descs and "没有单点白饭" not in descs["food-jjipbuldongtan"][0]:
        bad.append(f"{page}  food-jjipbuldongtan 要写「菜单没有单点白饭」（菜单只有炒饭）")
    # 1/4 午餐栏：烤肉 ≤4、日料 ≤4（其余靠筛选）；东滩不点名
    d2_lunch = lunch_events(re.search(r'<div class="day" data-date="[^"]*" id="day02">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S).group(1))
    ids = set(re.findall(r'href="#(food-[a-z]+)"', d2_lunch[0].group(3))) if d2_lunch else set()
    for need in ("food-jjipbulsuji", "food-buyeon", "food-jinjja"):
        if need not in ids:
            bad.append(f"{page}  1/4 午餐站点要点名 #{need}")
    if "food-jjipbuldongtan" in ids:
        bad.append(f"{page}  东滩店离爱宝 12.4 公里、超过 12 公里上限，1/4 午餐站点不点名（只在文字里提一句）")
    return bad


def check_food_no_price(page, src):
    """第 24 项（2026-12-06，用户：「食物多少钱不必放下去」）：#food 每张餐厅卡的 .desc（中英文，含营业时间那几行）不准写菜价——
    数字＋韩元／원／KRW／₩，或「人均」「价位」「per head」。只管食物：玩乐门票、Galaxy／SEOULDAL／NANTA 票价、汇率、电玩游戏币价不在 #food 区，不查。
    （字面「won」不查：Suwon 里就有。）"""
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #food／#fun 区块，菜价检查失效"]
    bad, n = [], 0
    pat = r"韩元|원|KRW|₩|人均|每人约|价位|价格|[Pp]er (head|person)|a head|\bprices?\b"
    for m in re.finditer(r'<div class="evt" id="(food-[^"]+)"[^>]*>(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        d = re.search(r'<div class="desc">(.*?)</div>', m.group(2), re.S)
        if not d:
            continue
        n += 1
        for x in re.finditer(pat, re.sub(r"<[^>]+>", " ", d.group(1))):
            bad.append(f"{page}:{line_of(src, fa + m.start())}  {m.group(1)} 说明里写了菜价：「{x.group(0)}」（用户 2026-12-06：食物多少钱不必放下去）")
    if n < 30:
        bad.append(f"{page}: 只找到 {n} 张餐厅说明，菜价检查失效")
    return bad


def check_food_naengmyeon(page, src):
    """第 25 项（2026-12-06，用户：「你把里面餐厅里有冷面的也写在说明里」）：#food 每张卡的说明对着快照 `naengmyeon`（Naver 菜单实证）：
    有就必须写、没有就不准写；水／拌两种写法按品项名里有没有 물／비빔（반반）来定。"""
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #food／#fun 区块，冷面检查失效"]
    snap = json.load(open(SNAP, encoding="utf-8"))
    bad, n, withn = [], 0, 0
    for m in re.finditer(r'<div class="evt" id="(food-[^"]+)"[^>]*>(.*?)\n</div>\n</div>', src[fa:fb], re.S):
        cid, body = m.group(1), m.group(2)
        d = re.search(r'<div class="desc"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', body, re.S)
        g = re.search(r'href="(https://(?:www\.google\.com/maps/place|maps\.google\.com)/[^"]+)"', body)
        if not d or not g:
            continue
        n += 1
        ln = line_of(src, fa + m.start())
        cn = re.sub(r"<[^>]+>", "", d.group(1))
        en = re.sub(r"<[^>]+>", "", d.group(2))
        info = snap.get(g.group(1).replace("&amp;", "&"), {})
        items = info.get("naengmyeon")
        if not items:
            if not (info.get("naengmyeon_checked") or info.get("naengmyeon_note")):
                bad.append(f"{page}:{ln}  {cid} 快照条目没有 naengmyeon_checked／naengmyeon_note——还没查过 Naver 菜单有没有冷面（用 fetch-url.yml 抓 /menu/list）")
            if "冷面" in cn or re.search(r"naengmyeon|cold noodle", en, re.I):
                bad.append(f"{page}:{ln}  {cid} 的 Naver 菜单没有冷面（快照无 naengmyeon），说明里不准写冷面")
            continue
        withn += 1
        if not all(isinstance(x, str) and "냉면" in x for x in items):
            bad.append(f"{page}  {cid} 快照 naengmyeon 的品项名都应含 냉면：{items}")
        if "冷面" not in cn:
            bad.append(f"{page}:{ln}  {cid} 菜单有冷面（{'、'.join(items)}），中文说明没写「冷面」")
        if not re.search(r"naengmyeon|cold noodle", en, re.I):
            bad.append(f"{page}:{ln}  {cid} 菜单有冷面，英文说明没写 naengmyeon／cold noodles")
        has_mul = any("물" in x for x in items)
        has_bibim = any(("비빔" in x or "반반" in x) for x in items)
        for has, zh, enp, enw, nm in ((has_mul, "水冷面", r"\bcold broth\b", "cold broth", "水（물）"), (has_bibim, "拌冷面", r"\bspicy mixed\b", "spicy mixed", "拌（비빔）")):
            if has and (zh not in cn or not re.search(enp, en)):
                bad.append(f"{page}:{ln}  {cid} 品项有{nm}冷面，说明中英文要分别写「{zh}」和 {enw}")
            if not has and (zh in cn or re.search(enp, en)):
                bad.append(f"{page}:{ln}  {cid} 品项里没有{nm}冷面（{'、'.join(items)}），说明不准写「{zh}」／{enw}")
    if n < 30:
        bad.append(f"{page}: 只找到 {n} 张餐厅说明，冷面检查失效")
    if withn < 10:
        bad.append(f"{page}: 只有 {withn} 张卡带 naengmyeon，冷面检查失效")
    return bad


def check_d4_berry(page, src):
    """第 26 项（2027-01-01 用户：「smob换这家 那天6点才开门」「然后草莓换这家」）：1/6 上午 Vaunce Super Park Hanam（Naver 1172562954）、
    下午两水里草莓农场（양수리딸기체험농장，Naver 13377101，周三 10:00–16:00）。旧的 SMOB、성연／仁川／南杨州农场不准回来；
    不写价钱；16:00 关门要写；车程＝seoul-drive-times.json 的 legs.bounce_berry。"""
    bad = []
    d = re.search(r'<div class="day" data-date="2027-01-06".*?(?=<div class="day" data-date="2027-01-07")', src, re.S)
    if not d:
        return [f"{page}: 找不到 D4（1/6），第 26 项检查失效"]
    d4 = d.group(0)
    l4 = line_of(src, d.start())
    old = r"SMOB|Sports Monster|1859523278|Seongyeon|834069558|Kkotboda|37842586|flowerberry|아라딸기|2060225922|33595730\b(?=[/&\"])|仁川桂阳|d4-smob|d3-berry|d1-berry"
    for name in (page, "seoul-trip/film/index.html", "seoul-trip/diorama/data.js", "seoul-trip/diorama/data2.js", "seoul-trip/diorama/lang.js", "seoul-trip/diorama/app.js"):
        text = src if name == page else open(os.path.join(REPO, name), encoding="utf-8").read()
        for m in re.finditer(old, text):
            bad.append(f"{name}:{line_of(text, m.start())}  1/6 已换成 Super Park 与两水里草莓农场，不准再出现「{m.group(0)}」")
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    blks = {}
    for cid, nid, needs in (("d4-bounce", "1172562954", ("100 cm", "120 cm", "防滑袜", "Non-slip socks", "10:00–20:00")),
                            ("d4-berry", "13377101", ("Dumulmeori-gil 8beon-gil", "10:00–16:00", "16:00 关门", "Closes at 16:00"))):
        sm = re.search(rf'<div class="stop" id="{cid}">(.*?<div class="links">[^\n]*</div>)', d4, re.S)
        if not sm:
            bad.append(f"{page}:{l4}  D4 缺 #{cid} 站点")
            continue
        blk = blks[cid] = sm.group(1)
        g = re.search(r'class="btn-map" href="([^"]+)"', blk)
        info = snap.get(g.group(1)) if g else None
        if not info or info.get("naver_id") != nid or blk.count(f"did={nid}") != 1 or blk.count(f"place/{nid}/") != 1:
            bad.append(f"{page}:{l4}  #{cid} 的 Google／Naver 按钮要都指 Naver {nid} 那家")
        for need in needs:
            if need not in blk:
                bad.append(f"{page}:{l4}  #{cid} 缺事实「{need}」")
        for m in re.finditer(r"请确认|可能没开|韩元|KRW|入场费|entry fee|自费|农场会配合|fit around", blk):
            bad.append(f"{page}:{l4}  #{cid} 不准写「{m.group(0)}」")
    sb = json.load(open(DRIVE_JSON, encoding="utf-8"))["legs"]["bounce_berry"]["minutes"]
    b = blks.get("d4-berry", "")
    if f"<strong>离 Super Park：</strong>车程约 {sb} 分钟" not in b or f"<strong>From Super Park:</strong> about {sb} min by car" not in b:
        bad.append(f"{page}:{l4}  #d4-berry 要写离 Super Park 车程约 {sb} 分钟（中英，JSON legs.bounce_berry）")
    # 1/3 的「推荐玩乐」框：原是草莓的备用去处，草莓搬走后仍保留这四家（周日都有开）
    d1m = re.search(r'<div class="day" data-date="2027-01-03".*?(?=<div class="day" data-date="2027-01-04")', src, re.S)
    d1 = d1m.group(0) if d1m else ""
    bk = re.search(r'<div class="note amber"[^>]*><span class="cn"><strong>推荐玩乐</strong>(.*?)</span><span class="en"><strong>Recommended play</strong>(.*?)</span>', d1, re.S)
    if not bk:
        return bad + [f"{page}: D1（1/3）缺「推荐玩乐」框"]
    a_cn, a_en = re.findall(r'href="#(fun-[a-z0-9]+)"', bk.group(1)), re.findall(r'href="#(fun-[a-z0-9]+)"', bk.group(2))
    if a_cn != a_en or a_cn != ["fun-ppyong", "fun-legend", "fun-lumieres"]:   # 2026-12-30 用户：「Card Town 从 1/3 推荐里拿掉，卡片留着」
        bad.append(f"{page}: D1「推荐玩乐」要中英依序连 fun-ppyong、fun-legend、fun-lumieres（Card Town 用户要拿掉），实际 {a_cn}／{a_en}")
    fa_, fb_ = src.find('<section id="fun">'), src.find('<section id="mart">')
    fun = src[fa_:fb_]
    for cid in a_cn:
        cm = re.search(r'<div class="evt" id="%s">(.*?)\n</div>\n</div>' % cid, fun, re.S)
        if not cm:
            bad.append(f"{page}: D1「推荐玩乐」引用的 #{cid} 不是玩乐区的卡")
            continue
        hh = re.search(r"<strong>营业时间：</strong>(.*?)<br>", cm.group(1))
        if not hh or lunch_days_from_hours(hh.group(1)).get(3) is not True:
            bad.append(f"{page}: D1「推荐玩乐」的 #{cid} 周日（1/3）没有开")
    return bad


# ---- 34. 乐天世界按孩子身高推荐＋1/3、1/6、1/7 每天一个「推荐玩乐」小框（2026-12-09，用户拍板「做好就上线」）----
# 用户原话：「除了乐园的两天，每天你都给我放推荐的玩乐地点下去」。
# ① #d3-lotte 卡里 `#d3-lotte-guide`：「适合两个孩子（身高约 140、158 厘米）」，事实正本 tools/lib/seoul-lotte.json——
#    只写确定的（两个来源一致，或单一来源没冲突）：室内两个都够高的非过山车设施（含身高下限）、户外 Magic Island 几项（写明比较刺激＋
#    冬天雨雪／气温 −5 度以下／风大会停开）；过山车、已关闭、来源矛盾的设施一个都不准写；不写来源、不写「第三方」「请确认」。
#    （「有身高上限、两个孩子都玩不了」那一段没写：只有 itwiki 一个来源写 140 以上不可，别的来源没写上限，按冲突处理。）
# ② D1／D3／D4／D5（1/3、1/5、1/6、1/7）时间轴里午餐之后、傍晚超市之前各一个 `.note.amber`「推荐玩乐」框（D1 与旧的「不去采草莓的话」框合并成一个）：
#    只连现有 #fun-* 卡（不新增地点）、2–6 家（2026-12-21 加宝可梦卡后 1/7 到 6 家；2026-12-22 1/6 剩 2 家）、电玩城排前面；每家写离当天行程的直线公里（对着快照坐标重算，不准手填）与当天营业时间
#    （对着卡上的营业时间重算，当天没写营业时间的卡不放）；框是 `.note` 不是 `.ev`、放在两段 `.tl` 之间（直接挂在 .db 下），
#    标题开头必须是「推荐玩乐」（老板 App 会读 `.note` 开头的「上午／下午…」来定时段，这里不能触发）；D0、D2、D6 不放；D3 乐天世界那天 2026-12-22 起下午去明洞，框挂在明洞卡后面（锚点明洞街）。
LOTTE_JSON = os.path.join(REPO, "tools", "lib", "seoul-lotte.json")
FUN_ARCADES = {"fun-ppyong", "fun-zzangguri", "fun-funcitygoyang", "fun-zzanggu", "fun-zzangjongno", "fun-action",
               "fun-zzang", "fun-gametopia", "fun-pump", "fun-legend"}
# 每天的锚点：{日: [(锚点站点 id, 锚点中文名, 锚点英文名, [适用的玩乐卡])]}
FUN_PICK_DAYS = {
    1: [("d1-galaxy", "Galaxy", "Galaxy", None)],
    # 2026-12-22 旅行社新版：明洞改到 1/5 下午，钟路电玩城、CardGem 跟着搬到 D3（用户选 1）；NANTA 2026-12-29 用户拿掉
    3: [("d3-myeongdong", "明洞街", "Myeongdong Street", {"fun-zzangjongno"})],
    4: [("d4-bounce", "Super Park", "Super Park", {"fun-zzangguri", "fun-lumieres"})],
    5: [("d5-hyundai", "The Hyundai Seoul", "The Hyundai Seoul", None)],
}
FUN_PICK_SHOWS = {}   # 只有固定场次的店才放这里：{卡 id: (卡上场次原文, (推荐框要写的场次,))}


def _hh(x):
    h = int(round(x * 60)) // 60
    m = int(round(x * 60)) % 60
    return f"{h:02d}:{m:02d}"


def check_lotte_fun_picks(page, src):
    bad = []
    # ---------- ① 乐天世界孩子段 ----------
    try:
        lj = json.load(open(LOTTE_JSON, encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{page}: 缺 tools/lib/seoul-lotte.json（乐天世界设施身高事实正本）"]
    a = src.find('<div class="stop" id="d3-lotte">')
    b = src.find('<div class="stop" id="d3-seoulsky">')
    if a < 0 or b < 0:
        return [f"{page}: 找不到 #d3-lotte／#d3-seoulsky，第 34 项检查失效"]
    lt = src[a:b]
    ln = line_of(src, a)
    gm = re.search(r'<div class="evg" id="d3-lotte-guide">(.*?)\n</div>', lt, re.S)
    if not gm:
        bad.append(f"{page}:{ln}  #d3-lotte 卡里缺 <div class=\"evg\" id=\"d3-lotte-guide\">「适合两个孩子（身高约 140、158 厘米）」")
    else:
        g = gm.group(1)
        cn = plain(" ".join(re.findall(r'<span class="cn">(.*?)</span>', g, re.S)))
        en = plain(" ".join(re.findall(r'<span class="en">(.*?)</span>', g, re.S)))
        if "<h5><span class=\"cn\">适合两个孩子（身高约 140、158 厘米）</span><span class=\"en\">Good for the two children (about 140 and 158 cm tall)</span></h5>" not in g:
            bad.append(f"{page}:{ln}  #d3-lotte-guide 标题要与爱宝那段同字：适合两个孩子（身高约 140、158 厘米）／Good for the two children (about 140 and 158 cm tall)")
        for need, t, lab in (("140", cn, "中"), ("158", cn, "中"), ("140", en, "英"), ("158", en, "英")):
            if need not in t:
                bad.append(f"{page}:{ln}  #d3-lotte-guide（{lab}）缺身高「{need}」")
        for r in lj["recommended"]:
            # 可选 cn_note／en_note（如 Kong × Godzilla：不是过山车、要寄存手机和包、Magic Pass 不能用）接在身高后面，用 ；／; 分隔
            want_cn = f"{r['cn']}（{r['min_cm']} 厘米" + (f"；{r['cn_note']}" if r.get("cn_note") else "") + "）"
            want_en = f"{r['en']} ({r['min_cm']} cm" + (f"; {r['en_note']}" if r.get("en_note") else "") + ")"
            if want_cn not in cn:
                bad.append(f"{page}:{ln}  #d3-lotte-guide（中）缺「{want_cn}」")
            if want_en not in en:
                bad.append(f"{page}:{ln}  #d3-lotte-guide（英）缺「{want_en}」")
            if r["min_cm"] > min(lj["_meta"]["kids_cm"]):
                bad.append(f"seoul-lotte.json 的 {r['id']} 下限 {r['min_cm']} 超过较矮孩子的身高，不该进推荐")
        ci = cn.find("户外")
        if ci < 0 or "比较刺激" not in cn or "Magic Island" not in cn:
            bad.append(f"{page}:{ln}  #d3-lotte-guide（中）要有「户外 Magic Island … 比较刺激」一段")
        if "冬天遇到雨雪、气温 −5 度以下或风大，户外设施会停开" not in cn:
            bad.append(f"{page}:{ln}  #d3-lotte-guide（中）缺「冬天遇到雨雪、气温 −5 度以下或风大，户外设施会停开。」")
        if "−5" not in en or "outdoor" not in en.lower() or "wind" not in en.lower():
            bad.append(f"{page}:{ln}  #d3-lotte-guide（英）缺冬天户外设施雨雪／−5 °C／大风停开那句")
        if "过山车类的设施不推荐" not in cn or "Roller coasters are not recommended" not in en:
            bad.append(f"{page}:{ln}  #d3-lotte-guide 要写「过山车类的设施不推荐」／Roller coasters are not recommended")
        # 西班牙海盗船 2026-11-22 起停运翻新、重开日未公布（用户 2026-12-09 要求撤下）：清单里不准出现「海盗船／Pirate Ship」。
        # 这条直接写死、不靠 JSON，免得 JSON 里的条目被删了检查就一起静音。
        for t, lab in ((cn, "中"), (en, "英")):
            mm = re.search(r"海盗船|Pirate Ship", t, re.I)
            if mm:
                bad.append(f"{page}:{ln}  #d3-lotte-guide（{lab}）不准出现「{mm.group(0)}」（西班牙海盗船 2026-11-22 起停运翻新，重开日未公布）")
        for key, why in (("coasters", "过山车（用户：小孩子不玩过山车）"), ("closed", "已关闭（以 itwiki 年表为准）"),
                         ("suspended", "停运翻新（重开日未公布）的"), ("conflicted", "来源互相矛盾的")):
            for t in (cn, en):
                mm = re.search(lj[key]["page_banned"], t)
                if mm:
                    bad.append(f"{page}:{ln}  #d3-lotte-guide 不准出现{why}设施「{mm.group(0)}」")
        for t, lab in ((cn, "中"), (en, "英")):
            mm = re.search(r"第三方|来源|请确认|待确认|third.party|\bsources?\b|please confirm|to be confirmed|[가-힣]", t, re.I)
            if mm:
                bad.append(f"{page}:{ln}  #d3-lotte-guide（{lab}）不准写「{mm.group(0)}」（不写来源、不写请确认、不留韩文）")
        if re.search(r"\d+ ?岁|years? old|aged \d", cn + " " + en):
            bad.append(f"{page}:{ln}  #d3-lotte-guide 按身高讲，不准写年龄")
    # 卡片说明里也不再按年龄讲
    dm = re.search(r'<div class="desc">(.*?)</div>', lt, re.S)
    if dm and re.search(r"13 岁以下|under-13", dm.group(1)):
        bad.append(f"{page}:{ln}  乐天世界卡说明不再按年龄写（「13 岁以下」），改成按身高，见 #d3-lotte-guide")

    # 2026-12-29 用户：「那个乱打移除吧 估计去不成的那个时间」
    mm = re.search(r"乱打|NANTA|fun-nanta", src, re.I)
    if mm:
        bad.append(f"{page}:{line_of(src, mm.start())}  NANTA 乱打秀已整张拿掉（用户：那个时间去不成），不准加回")
    # ---------- ② 推荐玩乐框 ----------
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    fa_, fb_ = src.find('<section id="fun">'), src.find('<section id="mart">')
    fun = src[fa_:fb_]
    def card(cid):
        return re.search(r'<div class="evt" id="%s">(.*?)\n</div>\n</div>' % cid, fun, re.S)
    def coord_of(html_blk):
        m = re.search(r'class="btn-map" href="([^"]+)"', html_blk)
        info = snap.get(m.group(1)) if m else None
        if not info or not info.get("naver_lat"):
            return None
        return (float(info["naver_lat"]), float(info["naver_lng"]))
    for d in range(0, 7):
        dm_ = re.search(rf'<div class="day" data-date="2027-01-0{d + 2}" id="day0{d}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not dm_:
            bad.append(f"{page}: 找不到 #day0{d}，第 34 项检查失效")
            continue
        body = dm_.group(1)
        dln = line_of(src, dm_.start())
        boxes = list(re.finditer(r'<div class="note amber"[^>]*><span class="cn"><strong>推荐玩乐[^<]*</strong>(.*?)</span><span class="en"><strong>[^<]*</strong>(.*?)</span>\s*</div>', body, re.S))
        if d not in FUN_PICK_DAYS:
            if "推荐玩乐" in body or "Recommended play" in body:
                bad.append(f"{page}:{dln}  D{d} 不放「推荐玩乐」框（用户：乐园两天不加，1/2、1/8 是出发与回程）")
            continue
        if len(boxes) != 1:
            bad.append(f"{page}:{dln}  D{d} 要有且只有一个「推荐玩乐」`.note.amber` 框（现有 {len(boxes)} 个）")
            continue
        bx = boxes[0]
        bln = line_of(src, dm_.start(1) + bx.start())
        head = bx.group(0)
        if not re.match(r'<div class="note amber"[^>]*><span class="cn"><strong>推荐玩乐', head) or "<strong>Recommended play" not in head:
            bad.append(f"{page}:{bln}  D{d} 推荐框标题开头要是「推荐玩乐／Recommended play」（老板 App 会读 .note 开头的时段词）")
        if d == 1 and ("不去采草莓" in body or "skip the strawberries" in body):
            bad.append(f"{page}:{bln}  1/3 已不采草莓，推荐框不准再写「不去采草莓」")
        if d == 4 and ("晚上可选" in body or "Optional tonight" in body):
            bad.append(f"{page}:{bln}  D4 旧的「晚上可选」NANTA 框已并进推荐玩乐框（连 #fun-nanta），不准重复")
        # 位置：午餐之后、傍晚超市之前；放在两段 .tl 之间（直接挂在 .db 下，不是 .ev）
        lunch = re.search(r'<div class="ev"><div class="t">[^\n]*?</div><h4><span class="cn">午餐', body)
        eve = re.search(r'<div class="ev"><div class="t"><span class="cn">傍晚</span>', body)
        if not lunch or not eve or not (lunch.start() < bx.start() < eve.start()):
            bad.append(f"{page}:{bln}  D{d} 推荐框要放在午餐站点之后、傍晚超市之前")
        else:
            pre = body[:bx.start()]
            if pre.rfind('<div class="tl">') > pre.rfind("\n</div>\n"):
                bad.append(f"{page}:{bln}  D{d} 推荐框不能塞在 .tl 里面（要先收掉前一段 .tl，框直接挂在 .db 下，它是 .note 不是 .ev）")
        c_ids = re.findall(r'href="#(fun-[a-z0-9]+)"', bx.group(1))
        e_ids = re.findall(r'href="#(fun-[a-z0-9]+)"', bx.group(2))
        if c_ids != e_ids:
            bad.append(f"{page}:{bln}  D{d} 推荐框中英链接要一致且同序：{c_ids} vs {e_ids}")
        if re.findall(r'href="(?!#fun-)[^"]*"', bx.group(0)):
            bad.append(f"{page}:{bln}  D{d} 推荐框只准连现有 #fun-* 卡（不新增地点、不放别的链接）")
        if not (1 if d == 3 else 2) <= len(c_ids) <= 6 or len(set(c_ids)) != len(c_ids):   # 2026-12-21 1/7 到 6 家；2026-12-22 1/6 不去明洞后剩 2 家
            bad.append(f"{page}:{bln}  D{d} 推荐框要 2–6 家且不重复，实际 {c_ids}")
        seen_non = False
        for cid in c_ids:
            if cid in FUN_ARCADES:
                if seen_non:
                    bad.append(f"{page}:{bln}  D{d} 推荐框电玩城要排在前面，{cid} 排在非电玩城之后")
            else:
                seen_non = True
        # 逐家：拆成「每家一段」
        pieces_cn = re.split(r'(?=<a href="#fun-)', bx.group(1))[1:]
        pieces_en = re.split(r'(?=<a href="#fun-)', bx.group(2))[1:]
        for i, cid in enumerate(c_ids):
            cm = card(cid)
            if not cm:
                bad.append(f"{page}:{bln}  D{d} 推荐框连的 #{cid} 不是玩乐区的卡")
                continue
            pc, pe = plain(pieces_cn[i]) if i < len(pieces_cn) else "", plain(pieces_en[i]) if i < len(pieces_en) else ""
            hm = re.search(r"<strong>营业时间：</strong>(.*?)<br>", cm.group(1))
            hours = hm.group(1) if hm else ""
            if cid in FUN_PICK_SHOWS:
                need_card, times = FUN_PICK_SHOWS[cid]
                if need_card not in hours:
                    bad.append(f"{page}:{bln}  D{d} #{cid} 卡上的场次是「{hours}」，不是「{need_card}」，推荐框的写法要跟着改")
                for t in times:
                    if t not in pc or t not in pe:
                        bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid} 要写场次 {t}（中英都要）")
            else:
                v = hours_by_day(hours).get(d + 2)
                if not isinstance(v, dict):
                    bad.append(f"{page}:{bln}  D{d} #{cid} 卡上没写 1/{d + 2} 当天的营业时间（卡上没写的不放进推荐框）：{hours!r}")
                else:
                    if v["close"] < 17.0 or v["open"] > 15.0:
                        bad.append(f"{page}:{bln}  D{d} #{cid} 当天 {_hh(v['open'])}–{_hh(v['close'] % 24)} 下午、傍晚没开，不该进推荐框")
                    close_cn = ("次日 " + _hh(v["close"] - 24)) if v["close"] > 24 else _hh(v["close"])
                    want = f"{_hh(v['open'])}–{close_cn}"
                    if want not in pc:
                        bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid} 要写当天营业时间「{want}」（对着卡上的营业时间）")
                    e_close = "24:00" if v["close"] == 24 else _hh(v["close"] % 24)
                    if _hh(v["open"]) not in pe or e_close not in pe:
                        bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid}（英）要写 {_hh(v['open'])} 与 {e_close}")
            # 直线距离
            anchors = [x for x in FUN_PICK_DAYS[d] if x[3] is None or cid in x[3]]
            if not anchors:
                bad.append(f"{page}:{bln}  D{d} #{cid} 没有对应的锚点，检查本身漏了")
                continue
            aid, acn, aen, _ = anchors[0]
            sm = re.search(r'<div class="stop" id="%s">(.*?)\n</div>\n</div>' % aid, src, re.S)
            ac, fc = (coord_of(sm.group(1)) if sm else None), coord_of(cm.group(1))
            if not ac or not fc:
                bad.append(f"{page}:{bln}  D{d} 算不出 #{cid} 离 {acn} 的距离（锚点或玩乐卡的坐标不在快照里）")
                continue
            km = f"{haversine(ac, fc):.1f}"
            if km == "0.0":
                # 店就开在锚点里面（2026-12-21 Play in the Box 在 The Hyundai Seoul 5 楼）：不写「直线约 0.0 公里」，写「就在 X 里面」
                if f"就在 {acn}" not in pc or f"inside {aen}" not in pe:
                    bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid} 就开在 {acn} 里面（直线 0.0 公里），要写「就在 {acn}…里面」／「inside {aen}」")
            else:
                if not re.search(r"离 ?%s ?直线约 %s 公里" % (re.escape(acn), re.escape(km)), pc):
                    bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid} 要写「离 {acn}直线约 {km} 公里」（快照坐标算的）")
                if f"{km} km from {aen} in a straight line" not in pe:
                    bad.append(f"{page}:{bln}  D{d} 推荐框里 #{cid}（英）要写「about {km} km from {aen} in a straight line」")
        for t, lab in ((plain(bx.group(1)), "中"), (plain(bx.group(2)), "英")):
            mm = re.search(r"第三方|来源|请确认|待确认|please confirm|to be confirmed|\d+,\d{3}|韩元|[가-힣]", t, re.I)
            if mm:
                bad.append(f"{page}:{bln}  D{d} 推荐框（{lab}）不准写「{mm.group(0)}」（不写价格、不写请确认、不留韩文）")
    return bad


# ---- 28. 超市（2026-12-08，用户：「这个团晚餐都在超市买，带回酒店吃」；同日改版：「换进手册，别放在实用资讯，超市独立一节」）----
# 超市是独立的一节 <section id="mart">（编号 06，夹在玩乐与实用资讯之间；2026-12-21 移除限时活动区后由 07 顺延，顶部目录与底部导航都有入口），不在实用资讯里；
# 只准这 4 家（用户要「独立一栋的大型超市」，不要开在购物中心或百货公司里的；买完开回酒店车程 ≤30 分钟）：
#   mart-songpa（Lotte Mart 松坡店，主推）／mart-hanaro（农协 Hanaro 良才店，24 小时）／mart-myeongil（Emart 明逸店，1/3 顺路，2026-12-09 对调前是 1/5）／
#   mart-cheonho（Emart 千户店，1/3 回酒店也顺路；用户 2026-12-22 看过备选名单后选入，Google 3.7，评分门槛单独例外）。
# 车程写法对着 tools/lib/seoul-drive-times.json 的 minutes（OSRM 秒数×factor，超市条目取整到整分钟，不是凭印象）；
# 快照里每个超市条目都要有 standalone:true＋standalone_evidence（证据：Naver 地址的建筑名、外观照、楼层指引，从研究 JSON 抄来）。
# 不准出现：乐天世界购物中心里的 Lotte Mart（世界塔店）、百货食品馆、Zettaplex、Traders、Costco，以及用户点名不要的
# Emart 驿三店、Lotte MAXX、清溪川店。评分门槛：超市不适用「Google ≥4.2」（用户 2026-12-08 同意），只设保底 4.0；
# 低于保底的只准 MART_RATING_EXCEPTIONS 里用户点名选入的那几家，且快照要有 rating_exception 写明是谁哪天选的。
# 中文店名写「千户」，不写「天户」。
# 营业时间：1/3 周日那格按平日推定，照 10:00–23:00 写，不加「推定」字样；不写价格、不写「请确认」。
MART_MAX_MIN = 30
MART_MIN_RATING = 4.0
MART_IDS = ("mart-songpa", "mart-hanaro", "mart-myeongil", "mart-cheonho")
MART_RATING_EXCEPTIONS = {"mart-cheonho": "用户 2026-12-22 选入"}
MART_BANNED_PAGE = r"Lotte Mart ?世界塔|Lotte Mart World Tower|LOTTE MART World Tower|월드타워점|食品馆|food hall|Food Hall|Zettaplex|ZETTAPLEX|제타플렉스|Traders|트레이더스|수원화서|Costco|COSTCO|코스트코|百货食品|dinner-mart|晚餐超市"
MART_BANNED_SEC = r"天户|驿三|Yeoksam|역삼|MAXX|Maxx|맥스|清溪川|Cheonggyecheon|청계천|推定|请确认|Please confirm|₩|\d+,\d{3} ?(?:韩元|won)|韩元"
MART_BANNED_ROW = r"直接下楼|地下 2 楼|level B2"


def check_dinner_mart(page, src):
    bad = []
    ma = src.find('<section id="mart">')
    mb = src.find("</section>", ma) if ma >= 0 else -1
    ia = src.find('<section id="info">')
    ib = src.find("</section>", ia) if ia >= 0 else -1
    ea = src.find('<section id="fun">')
    if ma < 0 or mb < 0 or ia < 0 or ib < 0 or ea < 0:
        return [f"{page}: 找不到 #mart／#info／#fun 区块，超市检查失效（超市要是独立一节 <section id=\"mart\">）"]
    if not (ea < ma < ia):
        bad.append(f"{page}:{line_of(src, ma)}  #mart 要放在玩乐（#fun）之后、实用资讯（#info）之前")
    mart, info = src[ma:mb], src[ia:ib]
    if not re.search(r'<div class="sec-head"><span class="no">06</span><h2><span class="cn">超市</span><span class="en">Supermarkets</span></h2>', mart):
        bad.append(f"{page}:{line_of(src, ma)}  #mart 标题要是「06 · 超市 / Supermarkets」")
    if not re.search(r'<div class="sec-head"><span class="no">07</span><h2><span class="cn">实用资讯</span>', info):
        bad.append(f"{page}:{line_of(src, ia)}  实用资讯编号要顺延成 07")
    for need in ('<a href="#mart"><span class="d"><span class="cn">超市</span><span class="en">Markets</span></span><span class="m">VI</span></a>',
                 '<a href="#info"><span class="d"><span class="cn">资讯</span><span class="en">Info</span></span><span class="m">VII</span></a>'):
        if need not in src[:src.find('<div class="wrap">')]:
            bad.append(f"{page}: 顶部目录缺 {need[:34]}…（超市 VI、资讯 VII）")
    # 超市不准留在实用资讯里
    for m in re.finditer(r'id="(?:mart-[^"]*|dinner-mart)"', info):
        bad.append(f"{page}:{line_of(src, ia + m.start())}  超市不准放在实用资讯里（要在独立的 #mart 一节）：{m.group(0)}")
    for need_cn, need_en in (("回酒店的路上让司机停一下就好；以下都是独立一栋的大型超市，买完开回酒店都在 30 分钟内。",
                              "All of these are large supermarkets in their own standalone buildings, and each is within 30 minutes of the hotel by car."),
                             ("1/4–1/7 回程直接去酒店附近的 Lotte Mart 松坡店最方便。",
                              "On 4–7 Jan, the easiest choice on the way back is Lotte Mart Songpa, near the hotel.")):
        if need_cn not in mart or need_en not in mart:
            bad.append(f"{page}: #mart 导语缺「{need_cn[:20]}…」（中英都要有）")
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    places = json.load(open(DRIVE_JSON, encoding="utf-8")).get("places", {}) if os.path.exists(DRIVE_JSON) else {}
    cards = {m.group(1): (m, m.group(2)) for m in re.finditer(r'<div class="evt" id="(mart-[a-z0-9]+)">(.*?)\n</div>\n</div>', mart, re.S)}
    if set(cards) != set(MART_IDS):
        bad.append(f"{page}:{line_of(src, ma)}  超市只准这 4 家 {sorted(MART_IDS)}，实际 {sorted(cards)}")
    for m in re.finditer(r'<div class="evt" id="(mart-[^"]+)"', src):
        if not (ma < m.start() < mb):
            bad.append(f"{page}:{line_of(src, m.start())}  超市卡 {m.group(1)} 不在 #mart 一节里")
    for cid in MART_IDS:
        if len(re.findall(r'id="%s"' % cid, src)) != 1:
            bad.append(f"{page}: 超市卡 {cid} 的 id 应恰好出现一次")
    for cid, (m, blk) in cards.items():
        ln = line_of(src, ma + m.start())
        if len(re.findall(r'<img ', blk)) != 4:
            bad.append(f"{page}:{ln}  {cid} 要恰好 4 张照片")
        g = re.search(r'<a class="btn-map" href="([^"]+)"', blk)
        if not g:
            bad.append(f"{page}:{ln}  {cid} 没有 Google 地图按钮")
            continue
        url = g.group(1)
        v = places.get(url)
        if not v:
            bad.append(f"{page}:{ln}  {cid} 的 place_url 不在 seoul-drive-times.json 里（车程要有 OSRM 数据，不准凭印象写）")
        else:
            if v["minutes"] > MART_MAX_MIN:
                bad.append(f"{page}:{ln}  {cid} 开回酒店要 {v['minutes']} 分钟，超过 {MART_MAX_MIN} 分钟（买完带回酒店食物会凉，不放进来）")
            cn = re.search(r"<strong>开回酒店：</strong>车程约 (\d+) 分钟", blk)
            en = re.search(r"<strong>Back to the hotel:</strong> about (\d+) min by car", blk)
            if not cn or not en or int(cn.group(1)) != v["minutes"] or int(en.group(1)) != v["minutes"]:
                bad.append(f"{page}:{ln}  {cid}「开回酒店」车程要中英都写 {v['minutes']} 分钟（drive-times 表的值）：{cn.group(0) if cn else None}／{en.group(0) if en else None}")
        info_s = snap.get(url) or {}
        try:
            excused = cid in MART_RATING_EXCEPTIONS and info_s.get("rating_exception") == MART_RATING_EXCEPTIONS[cid]
            if not excused and float(info_s.get("google_rating") or 0) < MART_MIN_RATING:
                bad.append(f"{page}:{ln}  {cid} Google 评分 {info_s.get('google_rating')} 低于超市保底 {MART_MIN_RATING}")
        except ValueError:
            bad.append(f"{page}:{ln}  {cid} 快照 google_rating 不是数字")
        if info_s.get("standalone") is not True:
            bad.append(f"{page}:{ln}  {cid} 快照条目没有 standalone:true（用户只要独立一栋的大型超市）")
        if "data-share onclick=\"shareCard(this)\"" not in blk:
            bad.append(f"{page}:{ln}  {cid} 没有分享按钮")
        if not re.search(r'<div class="orig">[^<]*[가-힣]', blk):
            bad.append(f"{page}:{ln}  {cid} 缺韩文原名（.orig），分享给导游时会少韩文店名")
        if len(re.findall(r'<a class="btn-map btn-map-naver"', blk)) != 2:
            bad.append(f"{page}:{ln}  {cid} 要有 Naver 导航＋中文介绍两颗按钮")
        hm = re.search(r"<strong>营业时间：</strong>([^<]*)<br>", blk)
        want_h = "24 小时营业" if cid == "mart-hanaro" else "10:00–23:00"
        if not hm or want_h not in hm.group(1):
            bad.append(f"{page}:{ln}  {cid} 营业时间要写「{want_h}」：{hm.group(1) if hm else None}")
    # 快照里每个超市条目都要有 standalone:true ＋ 证据（从研究 JSON 抄来）；超市条目＝Naver 类别是 슈퍼/마트
    mart_snap = {u: v for u, v in snap.items() if re.search(r"슈퍼|마트", v.get("naver_category") or "")}
    if len(mart_snap) != len(MART_IDS):
        bad.append(f"seoul-place-status.json 里超市条目 {len(mart_snap)} 条，应恰好 {len(MART_IDS)} 条（只留页面上的 4 家，旧的要删）")
    for u, v in mart_snap.items():
        if v.get("standalone") is not True:
            bad.append(f"seoul-place-status.json 超市条目 {v.get('title')} 缺 standalone:true")
        if len((v.get("standalone_evidence") or "").strip()) < 20:
            bad.append(f"seoul-place-status.json 超市条目 {v.get('title')} 缺 standalone_evidence（独栋证据：Naver 地址建筑名／外观照／楼层指引）")
    # Toys"R"Us 蚕室（fun-pktoys，2026-12-21）的 Google 地点页网址里本来就带 ZETTAPLEX，网址不算「页面上写了 Zettaplex」：只扫可见文字与非网址属性
    src_vis = re.sub(r'href="[^"]*"', 'href=""', src)
    for m in re.finditer(MART_BANNED_PAGE, src_vis):
        bad.append(f"{page}:{line_of(src_vis, m.start())}  超市不准出现这类（购物中心／百货里的、会员制仓储、水原 Traders）：{m.group(0)}")
    for m in re.finditer(MART_BANNED_SEC, mart):
        bad.append(f"{page}:{line_of(src, ma + m.start())}  #mart 里不准出现用户点名不要的店／价格／「请确认」／「推定」：{m.group(0)}")
    # 逐日末尾那一行：D1–D5 每天最后一个 .ev 是「傍晚 · 超市买晚餐 → 回酒店」，连到 #mart 里对应的卡
    # 2026-12-09 对调：Galaxy 在 1/3（day01），Emart 明逸店顺路改连 day01；1/5（day03）整天乐天世界，连酒店旁的 Lotte Mart 松坡店／Hanaro 良才店
    EVE = {"day01": {"mart-myeongil", "mart-cheonho", "mart-songpa"}, "day02": {"mart-songpa", "mart-hanaro"},
           "day03": {"mart-songpa", "mart-hanaro"}, "day04": {"mart-songpa", "mart-hanaro"},
           "day05": {"mart-songpa", "mart-hanaro"}}
    EVE_TEXT = {
        "mart-songpa": "回酒店路上去<a href=\"#mart-songpa\">Lotte Mart 松坡店</a>（离酒店约 6 分钟，开到 23:00）；晚一点也可以去 24 小时的 <a href=\"#mart-hanaro\">Hanaro 良才店</a>。",
        "mart-myeongil": "Galaxy 旁的<a href=\"#mart-myeongil\">Emart 明逸店</a>顺路（开回酒店约 11 分钟），或 <a href=\"#mart-cheonho\">Emart 千户店</a>（约 6 分钟），也可以回酒店附近的<a href=\"#mart-songpa\">Lotte Mart 松坡店</a>。",
    }
    for did, want in EVE.items():
        dm = re.search(r'<div class="day"[^>]* id="%s">' % did, src)
        if not dm:
            bad.append(f"{page}: 找不到 #{did}，逐日超市行检查失效")
            continue
        nd = re.search(r'<div class="day"', src[dm.end():])
        day = src[dm.start(): dm.end() + (nd.start() if nd else len(src) - dm.end())]
        ln = line_of(src, dm.start())
        tls = [m.start() for m in re.finditer(r'<div class="tl">', day)]
        if not tls:
            bad.append(f"{page}:{ln}  #{did} 没有时间轴")
            continue
        last_tl = day[tls[-1]: day.find("\n</div>\n", tls[-1])]
        evs = re.findall(r'<div class="ev(?: [a-z]+)?">.*', last_tl)
        # 2026-12-30 用户：「超市肯定是最后一站了」——1/5 可选的 Seoul Sky 也排在超市之前，没有例外
        mine = [e for e in evs if "超市买晚餐" in e or "Supermarket for dinner" in e]
        if len(mine) != 1 or not evs or evs[-1] != (mine[0] if mine else None):
            bad.append(f"{page}:{ln}  #{did} 时间轴最后一个站点要是「傍晚 · 超市买晚餐 → 回酒店」，且只有这一行（现有 {len(mine)} 行，最后一行{'是' if mine and evs and evs[-1] == mine[0] else '不是'}它）")
            continue
        e = mine[0]
        if not re.search(r'<div class="t"><span class="cn">傍晚</span><span class="en">Evening</span></div>', e):
            bad.append(f"{page}:{ln}  #{did} 超市行时间要写「傍晚／Evening」")
        if "<h4><span class=\"cn\">超市买晚餐 → 回酒店</span><span class=\"en\">Supermarket for dinner → back to hotel</span></h4>" not in e:
            bad.append(f"{page}:{ln}  #{did} 超市行标题要写「超市买晚餐 → 回酒店／Supermarket for dinner → back to hotel」")
        links = set(re.findall(r'href="#(mart-[a-z0-9]+)"', e))
        if links != want:
            bad.append(f"{page}:{ln}  #{did} 超市行要连到 {sorted(want)}，实际连到 {sorted(links)}")
        for l in links:
            if l not in cards:
                bad.append(f"{page}:{ln}  #{did} 超市行连到的 #{l} 不是 #mart 里的超市卡")
        key = "mart-myeongil" if did == "day01" else "mart-songpa"
        if EVE_TEXT[key] not in e:
            bad.append(f"{page}:{ln}  #{did} 超市行的中文要写「{plain(EVE_TEXT[key])}」")
        if re.search(r"晚餐", re.sub(r"超市买晚餐", "", e)):
            bad.append(f"{page}:{ln}  #{did} 超市行里除标题外不准再写「晚餐」（只放行「超市买晚餐」）")
        for m in re.finditer(MART_BANNED_ROW, e):
            bad.append(f"{page}:{ln}  #{did} 超市行不准再写乐天世界购物中心里的超市：{m.group(0)}")
    return bad


# ---- 29. 品牌、商场写现场招牌名（2026-12-08，用户：「乐天玛特」读起来别扭，要现场招牌上看得到的写法）----
# 连锁品牌／商场的中文侧一律写招牌上的英文名（必要时括号附中文），不写生硬音译：Lotte Mart、Emart、新世界百货（Shinsegae）。
# 华人熟悉的地名（乐天世界、爱宝乐园、明洞、汝矣岛、光化门……）不在此列——用户 2026-12-08 一度要改又改回，保持中文。
# 全页扫（正文、alt 都算），英文侧本来就是英文。
# 2026-12-08 用户：「乐天塔」与「乐天世界塔」统一成「乐天世界塔」
BRAND_TRANSLIT = r"乐天玛特|易买得|喜互惠|乐购|新世界百货(?!（Shinsegae）)|乐天塔"


def check_brand_signage(page, src):
    bad = []
    for m in re.finditer(BRAND_TRANSLIT, src):
        bad.append(f"{page}:{line_of(src, m.start())}  品牌／商场要写现场招牌名（Lotte Mart、Emart、新世界百货（Shinsegae）），不准写音译：{m.group(0)}")
    return bad


def check_no_mealbar_midday(page, src):
    """第 30 项：逐日没有「吃饭」栏；D1（1/3 乐天世界）、D2（1/4 爱宝）午餐站点写「中午／Midday」、说明里没有 12:30。"""
    bad = []
    for m in re.finditer(r'dayfoot|class="ftlb"', src):
        bad.append(f"{page}:{line_of(src, m.start())}  首尔手册不再有逐日「吃饭」栏（.dayfoot）：午餐只留时间轴上那一条（用户 2026-12-08）")
    for m in re.finditer(r'<span class="cn">吃饭</span>|<span class="en">Meals</span>|见下方「吃饭」|under “Meals”', src):
        bad.append(f"{page}:{line_of(src, m.start())}  「吃饭／Meals」栏标签或指路已不存在，不准再写：{m.group(0)}")
    for d in MIDDAY_LUNCH_DAYS:
        dm = re.search(rf'<div class="day" data-date="[^"]*" id="day0{d}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not dm:
            bad.append(f"{page}: 找不到 #day0{d}，午餐不写 12:30 检查失效")
            continue
        lunches = lunch_events(dm.group(1))
        if len(lunches) != 1:
            bad.append(f"{page}:{line_of(src, dm.start())}  D{d} 要有且只有一个午餐站点，实际 {len(lunches)} 个")
            continue
        e = lunches[0]
        at = line_of(src, dm.start(1) + e.start())
        if e.group(1) != MIDDAY_T:
            bad.append(f"{page}:{at}  D{d} 午餐站点时间栏要写「中午／Midday」，实际 {plain(e.group(1)).strip()!r}")
        if re.search(r"12[:：]30|12 ?点半|12:30", plain(e.group(0))):
            bad.append(f"{page}:{at}  D{d} 午餐站点里不准出现 12:30（孩子玩得久，吃饭时间不写死）")
    return bad



# ---- 31. 每张地点卡都有 Naver 按钮与离酒店（2026-12-08）----
# 距离写在时间轴车程段上的逐日站点：卡上不另写「离酒店」，但对应的车程段必须在 seoul-drive-times.json 的 legs 里
STOP_LEG_EXEMPT = {
    "d2-everland": "hotel_everland",
    "d2-suwon": "everland_starfield_suwon",
    "d4-bounce": "hotel_bounce",
    "d5-hyundai": "hotel_the_hyundai_seoul",
}


def check_food_from_spot(page, src):
    """餐厅写「离当天景点多远」（2027-01-01 用户：「每天的推荐餐厅 我不要离酒店多远 要离每天的景点多远 因为是从景点出发」）：
    ① 餐厅卡不准再写离酒店，要有「离景点」中英各一行；② 分钟数、data-drive 都等于 seoul-drive-times.json 的 food_from_spot 秒数 × factor 取整到 5 分钟；
    ③ 逐日午餐点名的店，店名后面直接写从当天景点过去几分钟；④ 每天点名的店，卡上要有那一天那一行。"""
    bad = []
    dj = json.load(open(DRIVE_JSON, encoding="utf-8"))
    fs, factor = dj["food_from_spot"]["seconds"], dj["_meta"]["factor"]
    r5 = lambda sec: max(5, int(sec * factor / 60 / 5 + 0.5) * 5)
    CN = {"3": "Galaxy", "4": "爱宝", "5": "乐天世界", "6": "Super Park", "7": "现代百货"}
    EN = {"3": "Galaxy", "4": "Everland", "5": "Lotte World", "6": "Super Park", "7": "The Hyundai Seoul"}
    named = {}
    for d in range(1, 6):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{d}">(.*?)(?=\n<div class="day" )', src, re.S)
        ls = lunch_events(m.group(1)) if m else []
        if len(ls) != 1:
            bad.append(f"{page}: D{d} 找不到唯一的午餐站点，离景点检查失效")
            continue
        k, sp = str(d + 2), re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', ls[0].group(3), re.S)
        for text, unit in ((sp.group(1), "分钟"), (sp.group(2), "min")):
            for cid, tail in re.findall(r'<a href="#(food-[a-z]+)">[^<]*</a>([^<]{0,12})', text):
                named.setdefault(cid, set()).add(k)
                if cid not in fs or not tail.startswith(f" {r5(fs[cid][k])} {unit}"):
                    bad.append(f"{page}:{line_of(src, m.start())}  D{d} 午餐的 #{cid} 后面要写从{CN[k]}过去「{r5(fs[cid][k]) if cid in fs else '?'} {unit}」")
    cards = list(re.finditer(r'<div class="evt" id="(food-[a-z]+)"([^>]*)>(.*?)<div class="gal">', src, re.S))
    if len(cards) < 50:
        bad.append(f"{page}: 只读到 {len(cards)} 张餐厅卡，离景点检查失效")
    for m in cards:
        cid, at, blk = m.groups()
        ln = line_of(src, m.start())
        if "离酒店" in blk or "From the hotel" in blk:
            bad.append(f"{page}:{ln}  {cid} 不准写离酒店，要写离当天景点")
        if cid not in fs:
            bad.append(f"{page}:{ln}  {cid} 在 seoul-drive-times.json 的 food_from_spot 里没有车程")
            continue
        want = ",".join(f"{k}:{r5(fs[cid][k])}" for k in CN)
        if f'data-drive="{want}"' not in at:
            bad.append(f"{page}:{ln}  {cid} data-drive 应为 {want}")
        c, e = re.search(r"<strong>离景点：</strong>([^<]*)", blk), re.search(r"<strong>From the sights:</strong>\s*([^<]*)", blk)
        gc = re.findall(r"([^；]+?)（1/(\d)）车程约 (\d+) 分钟", c.group(1)) if c else []
        ge = re.findall(r"about (\d+) min(?: by car)? from ([^(]+?) \((\d) Jan\)", e.group(1)) if e else []
        if not gc or [(k, int(n)) for _, k, n in gc] != [(k, int(n)) for n, _, k in ge]:
            bad.append(f"{page}:{ln}  {cid} 缺「离景点」一行或中英不一致")
        for nm, k, n in gc:
            if CN.get(k) != nm or int(n) != r5(fs[cid][k]):
                bad.append(f"{page}:{ln}  {cid} 离景点写「{nm}（1/{k}）{n} 分钟」，应是 {CN.get(k)} {r5(fs[cid][k])} 分钟")
        for n, nm, k in ge:
            if EN.get(k) != nm:
                bad.append(f"{page}:{ln}  {cid} 英文景点名「{nm}」应是 {EN.get(k)}")
        miss = named.get(cid, set()) - {k for _, k, _ in gc}
        if miss:
            bad.append(f"{page}:{ln}  {cid} 是 1/{'、1/'.join(sorted(miss))} 点名的店，卡上要写那天离景点多远")
    if "想吃日料，最晚 13:30 离园" not in src:
        bad.append(f"{page}: 1/4 两家日料离爱宝 30 分钟、14:30／15:00 就停止点餐，要写明最晚几点离园")
    if "离行程直线" in src or "km from the route" in src:
        bad.append(f"{page}: 首页午餐卡要写从当天景点过去几分钟，不写离行程直线公里")
    return bad


def check_card_completeness(page, src):
    """第 31 项（见文件头）：逐张查 Naver 导航＋介绍／菜单按钮、离酒店一行、两边评分。"""
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    legs = json.load(open(DRIVE_JSON, encoding="utf-8")).get("legs", {}) if os.path.exists(DRIVE_JSON) else {}
    bad, seen = [], 0
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'<div class="(?:evt|stop)" id="([^"]+)"[^>]*>', body)]
    hotel = body.find('<div class="hotel">')
    if hotel < 0:
        bad.append(f"{page}: 找不到酒店卡，第 31 项检查失效")
    items = [(st, cid) for st, cid in starts]
    if hotel >= 0:
        items.append((hotel, "hotel"))
    items.sort()
    ends = [x[0] for x in items[1:]] + [len(body)]
    for (st, cid), en in zip(items, ends):
        blk = body[st:en]
        if cid == "hotel":
            blk = body[st:body.find('<section id="itinerary"', st)]
        g = re.search(r'<a class="btn-map" href="([^"]+)"', blk)
        ln = line_of(body, st)
        if not g:
            bad.append(f"{page}:{ln}  {cid} 没有 Google 地图按钮")
            continue
        seen += 1
        info = snap.get(g.group(1).replace("&amp;", "&")) or {}
        title = info.get("title") or cid
        missing = (info.get("naver_missing_note") or "").strip()
        navs = re.findall(r'class="btn-map btn-map-naver" href="https://nmap\.place\.naver\.com/launchApp/route\?', blk)
        infos = re.findall(r'class="btn-map btn-map-naver" href="https://m\.place\.naver\.com/', blk)
        rate = re.search(r'<div class="rate"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', blk)
        if not rate:
            bad.append(f"{page}:{ln}  「{title}」({cid}) 没有评分行")
        else:
            if "Google" not in rate.group(1) or "Naver" not in rate.group(1) or "Google" not in rate.group(2) or "Naver" not in rate.group(2):
                bad.append(f"{page}:{ln}  「{title}」({cid}) 评分行要同时有 Google 和 Naver 两边：{rate.group(1)}")
            unlisted = "Naver 无收录" in rate.group(1) or "Not listed on Naver" in rate.group(2)
            if unlisted and not missing:
                bad.append(f"{page}:{ln}  「{title}」({cid}) 评分行写了「Naver 无收录」，但快照没有 naver_missing_note（要写清换过哪几种搜法都查不到）")
            if missing and not unlisted:
                bad.append(f"{page}:{ln}  「{title}」({cid}) 快照写了 naver_missing_note，评分行却没写「Naver 无收录／Not listed on Naver」")
        if missing:
            if navs or infos:
                bad.append(f"{page}:{ln}  「{title}」({cid}) 快照写了 naver_missing_note（Naver 查不到），卡上却放了 Naver 按钮")
        else:
            if not info.get("naver_id"):
                bad.append(f"{page}:{ln}  「{title}」({cid}) 快照没有 naver_id，也没有 naver_missing_note：Naver 要么补上，要么写明换了哪几种搜法都查不到")
            if len(navs) != 1:
                bad.append(f"{page}:{ln}  「{title}」({cid}) 缺 Naver 导航按钮（launchApp/route），实际 {len(navs)} 颗")
            if len(infos) != 1:
                bad.append(f"{page}:{ln}  「{title}」({cid}) 缺 Naver 中文介绍／菜单按钮（m.place），实际 {len(infos)} 颗")
        if cid == "hotel":
            continue
        has_cn = re.search(r"<strong>(?:离酒店|离景点|开回酒店)：</strong>[^<]+(?:<br>|</span>)", blk)
        has_en = re.search(r"<strong>(?:From the hotel|From the sights|Back to the hotel):</strong>\s*[^<]+(?:<br>|</span>)", blk)
        if cid in STOP_LEG_EXEMPT:
            key = STOP_LEG_EXEMPT[cid]
            if key not in legs:
                bad.append(f"{page}:{ln}  {cid} 的距离靠逐日车程段 {key}，但 seoul-drive-times.json 的 legs 里没有它")
            continue
        if not has_cn or not has_en:
            bad.append(f"{page}:{ln}  「{title}」({cid}) 缺「离酒店」一行（中文 {'有' if has_cn else '无'}／英文 {'有' if has_en else '无'}）：步行可达写「直线约 X 公里」，其余写车程")
    for cid in STOP_LEG_EXEMPT:
        if f'id="{cid}"' not in body:
            bad.append(f"{page}: STOP_LEG_EXEMPT 里的 {cid} 在页面上已不存在，清单要同步删掉")
    if seen < 80:  # 2026-12-21 移除 10 张活动卡后原 91 张剩 81，再加 8 张宝可梦卡店
        bad.append(f"{page}: 第 31 项只读到 {seen} 张地点卡，检查本身可能失效")
    return bad


def check_lunch_window_d2d3(page, src):
    """第 38 项：爱宝（D2，1/4）、乐天世界（D3，1/5）离园时间与午餐点名的店不准进午休
    （用户 2026-12-09：「在园内也不会待那么久，正常 1–2 点就走了，最高 3 点」＋「那个餐厅推荐你也要看一下午休时间」）。
    ① D2、D3 时间轴写明 13:00–14:00 离园／离开、「最晚 15:00」（中英），D2 在园写「约 2–3 小时」，不再有旧的「约 17:30」「6 个半小时」；
    ② 午餐点名的每一家，用卡上当天营业时间核：开门 ≤13:00、13:00–16:00 不进午休（午休起点 ≥16:00）、收档 ≥16:00、最后点餐 ≥15:30；
       例外（2026-12-09）：名字链接后面紧跟「（15:00 前点餐）」／" (order before 15:00)"（中英都要有）的店，午休起点 ≥15:00（或不午休）、
       最后点餐 ≥15:00 即放行（Yangsando、Mike 下午 15:00 进午休）；午休早于 15:00 的店标了也照样红；没标的店一律照上面严格的线；
    ③ 点名店名后面若写了营业／午休时刻，要等于卡上写的（写成事实、不叫读者自己去看）。"""
    bad = []
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    food = src[fa:fb]
    early = early_order_ids(src)
    for n, dd, name in ((2, 4, "爱宝"), (3, 5, "乐天世界")):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{n}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        if not m:
            bad.append(f"{page}: 找不到 #day0{n}，第 38 项失效")
            continue
        body, ln = m.group(1), line_of(src, m.start())
        t = plain(body)
        if "最晚 15:00" not in t or "15:00 at the latest" not in t.replace("by 15:00 at the latest", "15:00 at the latest"):
            bad.append(f"{page}:{ln}  D{n}（{name}）要写明「最晚 15:00」离园／离开（中英；用户 2026-12-09：正常 1–2 点走、最高 3 点）")
        if "13:00–14:00" not in t:
            bad.append(f"{page}:{ln}  D{n}（{name}）要写 13:00–14:00 离开")
        for old in ("约 17:30", "About 17:30", "6 个半小时", "6.5 hours"):
            if old in t:
                bad.append(f"{page}:{ln}  D{n} 还留着旧的离园安排「{old}」")
        if n == 2 and not ("约 2–3 小时" in t and "2–3 hours" in t):
            bad.append(f"{page}:{ln}  D2 要写在园约 2–3 小时（11:00 入园、13:00–14:00 离园，最晚 15:00）")
        lunches = lunch_events(body)
        if len(lunches) != 1:
            continue   # 其他检查会报
        cn = re.search(r'<span class="cn">(.*?)</span>', lunches[0].group(3), re.S).group(1)
        early_ids = early.get(dd, set())
        sp_all = re.search(r'<span class="cn">(.*?)</span><span class="en">(.*?)</span>', lunches[0].group(3), re.S)
        cn_tagged = set(re.findall(r'<a href="#(food-[a-z]+)">[^<]*</a>' + EARLY_CN, sp_all.group(1)))
        en_tagged = set(re.findall(r'<a href="#(food-[a-z]+)">[^<]*</a>' + EARLY_EN, sp_all.group(2)))
        if cn_tagged != en_tagged:
            bad.append(f"{page}:{ln}  D{n} 「15:00 前点餐」标注中英两边要标同一批店，实际 中文 {sorted(cn_tagged)}／英文 {sorted(en_tagged)}")
        for mm in re.finditer(r'<a href="#(food-[a-z]+)">([^<]*)</a>', cn):
            cid = mm.group(1)
            tagged = cid in early_ids
            i = food.find(f'<div class="evt" id="{cid}"')
            j = food.find('<div class="evt" id=', i + 10)
            blk = food[i:j if j > 0 else len(food)]
            h = re.search(r"<strong>营业时间：</strong>(.*?)<br>", blk)
            info = hours_by_day(h.group(1)).get(dd) if h else None
            if not isinstance(info, dict):
                bad.append(f"{page}:{ln}  D{n} 点名的 {cid} 在 1/{dd} 没有可用的营业时间（公休或解析不了）")
                continue
            if info["open"] > 13.0:
                bad.append(f"{page}:{ln}  D{n} 点名的 {cid} 1/{dd} {info['open']:g} 点才开门，13:00 吃不上（午餐在 13:00–16:00）")
            no_break_until = EARLY_ORDER_UNTIL if tagged else NAMED_NO_BREAK_UNTIL
            last_order_min = EARLY_ORDER_UNTIL if tagged else NAMED_LAST_ORDER_MIN
            if info["brk"] and info["brk"][0] < no_break_until:
                bad.append(f"{page}:{ln}  D{n} 点名的 {cid} 1/{dd} 午休 {int(info['brk'][0])}:{round(info['brk'][0] % 1 * 60):02d} 起，" + (f"早于 {EARLY_ORDER_UNTIL:g}:00，标了「15:00 前点餐」也来不及" if tagged else "落在 13:00–16:00 内（离园后才吃会撞上午休；要点这家须标「15:00 前点餐」且午休不早于 15:00）"))
            if info["close"] < NAMED_NO_BREAK_UNTIL:
                bad.append(f"{page}:{ln}  D{n} 点名的 {cid} 1/{dd} {info['close']:g} 点就收档")
            if info["lo"] is not None and info["lo"] < last_order_min:
                bad.append(f"{page}:{ln}  D{n} 点名的 {cid} 1/{dd} 最后点餐 {info['lo']:g} 点，早于 {last_order_min:g}:{'00' if tagged else '30'}")
    return bad


def check_swap_d1_d3(page, src):
    """第 32 项：1/3（D1）与 1/5（D3）对调后的行程骨架（见文件头第 32 项）。"""
    bad = []
    def day(n):
        m = re.search(rf'<div class="day" data-date="([^"]*)" id="day0{n}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        return (m.group(1), m.group(2), line_of(src, m.start())) if m else ("", "", 0)
    date1, d1, l1 = day(1)
    date3, d3, l3 = day(3)
    if date1 != "2027-01-03" or date3 != "2027-01-05":
        bad.append(f"{page}: D1／D3 的日期要是 2027-01-03／2027-01-05，实际 {date1}／{date3}")
    # 骨架（2026-12-22 旅行社 12-18 版）：D1 ＝ Galaxy → 午餐 → 超市；D3 ＝ 乐天世界 → 午餐 → 明洞 → Seoul Sky（可选）→ 超市最后
    def order(body, marks):
        pos = [body.find(x) for x in marks]
        return all(p >= 0 for p in pos) and pos == sorted(pos)
    if not order(d1, ['id="d1-galaxy"', "午餐 · Galaxy 附近", "超市买晚餐"]):
        bad.append(f"{page}:{l1}  D1（1/3）要是 Galaxy（#d1-galaxy）→ 午餐 · Galaxy 附近 → 傍晚超市")
    if not order(d3, ['id="d3-lotte"', "午餐 · 蚕室", "明洞商圈</span>", 'id="d3-myeongdong"', "乐天世界塔 Seoul Sky 展望台（可选）", 'id="d3-seoulsky"', "超市买晚餐"]):
        bad.append(f"{page}:{l3}  D3（1/5）要是 乐天世界（#d3-lotte）→ 午餐 · 蚕室 → 下午明洞（#d3-myeongdong）→ 傍晚 Seoul Sky（可选，#d3-seoulsky）→ 超市最后")
    # 各自不准出现对方的内容
    for pat, where in ((r"d1-lotte|d1-seoulsky|Lotte World Adventure|乐天世界探险|Seoul Sky|d3-lotte", "D1"),):
        for m in re.finditer(pat, d1):
            bad.append(f"{page}:{l1 + d1[:m.start()].count(chr(10))}  D1（1/3）已改去 Galaxy，不该再有乐天世界／Seoul Sky 内容：{m.group(0)}")
    for m in re.finditer(r"Galaxy|草莓|[Ss]trawberr|d3-galaxy|d3-berry|d1-berry", d3):
        bad.append(f"{page}:{l3 + d3[:m.start()].count(chr(10))}  D3（1/5）已改成整天乐天世界，不该再有 Galaxy／草莓内容：{m.group(0)}")
    for old in ('id="d1-lotte"', 'id="d1-seoulsky"', 'id="d3-galaxy"', 'id="d3-berry"', 'id="d1-berry"', 'id="d4-myeongdong"'):
        if old in src:
            bad.append(f"{page}:{line_of(src, src.find(old))}  旧 id {old} 不准回来（现为 d1-galaxy／d3-lotte／d3-myeongdong／d3-seoulsky／d4-berry）")
    # 标题与总览同字
    ov = re.search(r'<section id="overview">(.*?)</section>', src, re.S)
    for n, body, ln in ((1, d1, l1), (3, d3, l3)):
        h3 = re.search(r"<h3>(.*?)<span class=\"today-tag\">", body, re.S)
        ovm = re.search(rf'href="#day0{n}"><span class="ov-dn">D{n}</span>.*?<span class="ov-dt">(.*?)</span></a>', ov.group(1), re.S) if ov else None
        if not h3 or not ovm or h3.group(1).strip() != ovm.group(1).strip():
            bad.append(f"{page}:{ln}  D{n} 的 h3 标题要和总览「7 天一览」那一行同字：{h3.group(1)[:60] if h3 else None!r} vs {ovm.group(1)[:60] if ovm else None!r}")
    t1 = re.search(r"<h3>(.*?)<span class=\"today-tag\">", d1, re.S)
    t3 = re.search(r"<h3>(.*?)<span class=\"today-tag\">", d3, re.S)
    if not t1 or "Galaxy" not in t1.group(1) or "抵达首尔" not in t1.group(1):
        bad.append(f"{page}:{l1}  D1 标题要有「抵达首尔」与 Galaxy")
    if not t3 or "乐天世界" not in t3.group(1) or "Galaxy" in t3.group(1):
        bad.append(f"{page}:{l3}  D3 标题要是乐天世界")
    # 徽章：D3 不再是「郊外一天」
    if "郊外一天" in src or "Countryside day" in src:
        bad.append(f"{page}: D3 已是乐天世界，徽章不准再写「郊外一天／Countryside day」")
    b3 = re.search(r'<div class="badge">(.*?)</div>', d3, re.S)
    if not b3 or "乐天世界" not in b3.group(1):
        bad.append(f"{page}:{l3}  D3 徽章要写「乐天世界日」")
    # 午餐筛选基准
    if MEAL_REF[1][1] != ("Galaxy Robot Park",) or MEAL_REF[3][1] != (HOTEL_TITLE,):
        bad.append("MEAL_REF 要是 1/3＝Galaxy Robot Park、1/5＝酒店（对调后）")
    pill3 = re.search(r'data-lf-day="3" data-ref-cn="([^"]*)" data-ref-en="([^"]*)"', src)
    pill5 = re.search(r'data-lf-day="5" data-ref-cn="([^"]*)" data-ref-en="([^"]*)"', src)
    if not pill3 or pill3.groups() != ("Galaxy Robot Park", "Galaxy Robot Park"):
        bad.append(f"{page}: 日期钮 1/3 的基准要是 Galaxy Robot Park，实际 {pill3.groups() if pill3 else None}")
    # 2026-12-30 读者视角：只写酒店名读者看不懂（那天去乐天世界），改写「酒店一带（乐天世界就在旁边）」，基准点坐标仍是酒店
    if not pill5 or pill5.groups() != PILL5_NAME:
        bad.append(f"{page}: 日期钮 1/5 的基准要是 {PILL5_NAME[0]}（乐天世界就在酒店旁），实际 {pill5.groups() if pill5 else None}")
    # 旧的「顺路」说法
    for m in re.finditer(r"1/5 顺路|Fits 1/5|1/5 备用方案|5 Jan backup|1/5 离 Galaxy 最近|Closest to Galaxy on 1/5|顺路 · 1/5|On the way · 5 Jan|1/5 从 Galaxy|1/5（二）从酒店去 Galaxy|1/5（二）去 Galaxy|Tue 1/5 it works before or after Galaxy|On Tue 1/5, before or after Galaxy|on the way back to the hotel on 5 Jan|1/3 刚好在乐天世界", src):
        bad.append(f"{page}:{line_of(src, m.start())}  1/3、1/5 对调后这句旧说法不准回来：{m.group(0)}")
    # 营业日写对：Galaxy 周日写在 1/3、乐天世界周二写在 1/5
    gal = re.search(r'<div class="stop" id="d1-galaxy">(.*?)\n</div>\n', d1, re.S)
    if gal and "<strong>1/3（日） 10:00–21:00</strong>" not in gal.group(1):
        bad.append(f"{page}:{l1}  Galaxy 卡要写「1/3（日） 10:00–21:00」（周日营业时间）")
    lot = re.search(r'<div class="stop" id="d3-lotte">(.*?)\n</div>\n', d3, re.S)
    if lot and "<strong>1/5（二） 10:00–21:00</strong>" not in lot.group(1):
        bad.append(f"{page}:{l3}  乐天世界卡要写「1/5（二） 10:00–21:00」（周二营业时间，Naver 周表：周日至周四 10:00–21:00）")
    sky = re.search(r'<div class="stop" id="d3-seoulsky">(.*?)\n</div>\n', d3, re.S)
    if sky and "<strong>1/5（二） 10:30–22:00</strong>" not in sky.group(1):
        bad.append(f"{page}:{l3}  Seoul Sky 卡要写「1/5（二） 10:30–22:00」")
    # 寒冷备用方案跟着乐天世界走到 D3；D1 是郊外雪天方案
    r1 = re.search(r'<div class="rainplan"><span class="cn">(.*?)</span>', d1, re.S)
    r3 = re.search(r'<div class="rainplan"><span class="cn">(.*?)</span>', d3, re.S)
    if not r3 or "Seoul Sky 展望台在楼里" not in r3.group(1):
        bad.append(f"{page}:{l3}  D3 的天气备用方案要是乐天世界／Seoul Sky 的寒冷备用方案")
    if not r1 or "雪天路滑" not in r1.group(1):
        bad.append(f"{page}:{l1}  D1 的天气备用方案要是雪天路滑方案")
    return bad


def check_fast_pass(page, src):
    """第 33 项：快速通道（爱宝 Q-Pass、乐天世界 Magic Pass），见文件头第 33 条。"""
    bad = []
    def block(start_marker, end_marker):
        a = src.find(start_marker)
        if a < 0:
            bad.append(f"{page}: 找不到 {start_marker}，第 33 项检查本身可能失效")
            return "", 0
        b = src.find(end_marker, a + 10)
        return src[a:b if b > 0 else len(src)], a
    def texts(blk, lang):
        return re.sub(r"<[^>]+>", "", " ".join(re.findall(rf'<span class="{lang}">(.*?)</span>', blk, re.S)))
    # 爱宝
    ev, a = block('<div class="stop" id="d2-everland">', '<div class="stop" id="d2-suwon">')
    ln = line_of(src, a)
    m = re.search(r'<h5><span class="cn">Dream Tour 精选行程（Select Tour）</span><span class="en">Dream Tour · Select Tour</span></h5>\s*<p>(.*?)</p>', ev, re.S)
    if not m:
        bad.append(f"{page}:{ln}  爱宝介绍要有「Dream Tour 精选行程（Select Tour）」一段（h5＋p，英文标题 Dream Tour · Select Tour）")
    else:
        cn, en = texts(m.group(1), "cn"), texts(m.group(1), "en")
        for need in ("Q-Pass", "Everland App", "每人", "一部手机", "当天在现场选", "5 项", "休息室", "Dream Tour 专用入口", "没有人全程陪同"):
            if need not in cn:
                bad.append(f"{page}:{ln}  爱宝 Select Tour 那段（中）缺「{need}」")
        for need in ("Q-Pass", "Everland App", "each person", "one phone", "chosen on the day", "5 rides", "lounge", "Dream Tour entrance", "no one stays with you"):
            if need not in en:
                bad.append(f"{page}:{ln}  爱宝 Select Tour 那段（英）缺「{need}」")
        for pat in (r"待确认|请确认|to be confirmed|TBC|\d+ ?(韩元|원|KRW|₩)|￦",):
            for t in (cn, en):
                if re.search(pat, t):
                    bad.append(f"{page}:{ln}  爱宝 Select Tour 那段不准写待确认／价格：{re.search(pat, t).group(0)}")
    # 爱宝卡整体与 10:00 出发那条都要点名 Select Tour（中英；1/4 是 Select Tour，不是 Private Tour）
    for lang, lbl in (("cn", "中"), ("en", "英")):
        if "Select Tour" not in texts(ev, lang):
            bad.append(f"{page}:{ln}  爱宝卡（{lbl}）没写 Select Tour")
    d2t, a4 = block('<div class="day" data-date="2027-01-04" id="day02">', '<div class="day" data-date="2027-01-05" id="day03">')
    dm = re.search(r'<h4><span class="cn">出发 → 龙仁 Everland</span>.*?</div></div>', d2t, re.S)
    if not dm:
        bad.append(f"{page}:{line_of(src, a4)}  D2 找不到「出发 → 龙仁 Everland」那条时间轴")
    else:
        for lang, lbl, need in (("cn", "中", "Select Tour"), ("en", "英", "Select Tour")):
            if need not in texts(dm.group(0), lang):
                bad.append(f"{page}:{line_of(src, a4 + dm.start())}  D2 出发那条（{lbl}）要提 Dream Tour 精选行程（{need}）")
    # 全页禁用：Private Tour 才有的服务（旅行社 2026-12-10：1/4 是 Select Tour，不是 Private Tour）。
    # 「没有人全程陪同」是合法否定句，放行；其余的「全程陪同」不行。
    body = re.sub(r"<script.*?</script>|<style.*?</style>", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    vis2 = re.sub(r"<[^>]+>", lambda m: " " * len(m.group(0)), body)
    for pat in (r"(?<!没有人)(?<!没人)(?<!不)全程陪同", r"团体合照", r"冲印", r"(?i)private tour", r"(?i)group (photo|picture)"):
        for mm in re.finditer(pat, vis2):
            bad.append(f"{page}:{line_of(vis2, mm.start())}  整页不准写「{mm.group(0)}」（1/4 是 Dream Tour Select Tour，没有全程陪同／团体合照／冲印，旅行社 2026-12-10）")
    # 乐天世界
    lt, a2 = block('<div class="stop" id="d3-lotte">', '<div class="stop" id="d3-seoulsky">')
    ln2 = line_of(src, a2)
    dm = re.search(r'<div class="desc">(.*?)</div>', lt, re.S)
    dcn, den = (texts(dm.group(1), "cn"), texts(dm.group(1), "en")) if dm else ("", "")
    for need in ("Magic Pass", "每人可快速搭 5 项设施", "当天在现场选"):
        if need not in dcn:
            bad.append(f"{page}:{ln2}  乐天世界卡（中）缺「{need}」")
    for need in ("Magic Pass", "5 rides", "chosen on the day"):
        if need not in den:
            bad.append(f"{page}:{ln2}  乐天世界卡（英）缺「{need}」")
    for pat in (r"待确认|请确认|to be confirmed|TBC|\d+ ?(韩元|원|KRW|₩)|￦",):
        for t in (dcn, den):
            mm = re.search(pat, t)
            if mm and "Magic Pass" in t:
                bad.append(f"{page}:{ln2}  乐天世界 Magic Pass 那句不准写待确认／价格：{mm.group(0)}")
    # 动物区优先入场已换掉：D2 整天不准再有
    d2, a3 = block('<div class="day" data-date="2027-01-04" id="day02">', '<div class="day" data-date="2027-01-05" id="day03">')
    for pat in (r"优先入场", r"(?i)priority entry"):
        for mm in re.finditer(pat, d2):
            bad.append(f"{page}:{line_of(src, a3 + mm.start())}  D2 不准再写「{mm.group(0)}」（动物区优先入场已换成游乐设施 Q-Pass，用户 2026-12-09；Dream Tour 字样 2026-12-10 起允许，指 Select Tour）")
    return bad


def check_hotel_club(page, src):
    """第 35 项：酒店一节的楼层、房型与 Club Millésime 行政酒廊说明（见文件头第 35 条）。"""
    bad = []
    ha = src.find('<section id="hotel">'); hb = src.find("</section>", ha) if ha >= 0 else -1
    if ha < 0 or hb < 0:
        return [f"{page}: 找不到 #hotel，第 35 项检查失效"]
    hot = src[ha:hb]; hl = line_of(src, ha)
    plain = re.sub(r"<[^>]+>", "", hot)
    for m in re.finditer(r"Deluxe|one king bed\)|37 ㎡，一张 King", plain):
        bad.append(f"{page}:{hl}  酒店一节不准出现「{m.group(0)}」（③ 是 Luxury Room，确认信 2026-12-10；Deluxe／King 床是旧版）")
    for need in ("29 楼", "29th floor", "Luxury Room", "Club Millésime", "Fait Maison", "不含酒廊", "does not include the lounge",
                 "07:00–10:00", "12:00–17:00", "14:00–16:00", "17:30–19:30", "21:30", "1 小时", "未满 12 岁", "12 岁及以上算大人"):
        if need not in plain:
            bad.append(f"{page}:{hl}  酒店一节缺「{need}」")
    # 早餐时间（2026-12-30 用户：「这些你要写进去哦 别出错」；Sofitel 官网 Fait Maison 页：周一至五 06:30–10:30，周末与假日三场）
    for need in ("1/3（日）分三场：06:30–07:45、08:00–09:15、09:30–10:45<br>", "1/4–1/7（一至四）：06:30–10:30，不分场<br>", "1/8（五）：06:30 就出发去机场，早餐是三明治和饮料",
                 "Sun 3 Jan, three sittings: 06:30–07:45, 08:00–09:15, 09:30–10:45<br>", "Mon–Thu 4–7 Jan: 06:30–10:30, no sittings<br>", "you leave for the airport at 06:30, so breakfast is a sandwich and a drink"):
        if need not in hot:
            bad.append(f"{page}:{hl}  住宿节早餐时间要写「{need}」")
    d1 = src[src.find('id="day01"'):src.find('id="day02"')]
    if "最晚一场 09:30–10:45" not in d1 or "the last one is 09:30–10:45" not in d1:
        bad.append(f"{page}: 1/3 要写周日早餐最晚一场 09:30–10:45（中英）")
    for d in range(2, 6):
        blk = src[src.find(f'id="day0{d}"'):src.find(f'id="day0{d + 1}"')]
        if "在 4 楼 Fait Maison（06:30 开始供应），10:00 出发前吃完" not in blk or "4th floor (from 06:30); finish before you leave at 10:00" not in blk or not 0 < blk.find('<span class="cn">早餐</span>') < blk.find('<div class="t">10:00</div>'):
            bad.append(f"{page}: 1/{d + 2} 出发前要有「早餐」一条，写 4 楼 Fait Maison、06:30 开始、10:00 前吃完（中英）")
    # 早餐地点（Sofitel 官网，2026-12-10）：Fait Maison 在 4 楼；中英都要写到「4 楼」／「4th floor」且和 Fait Maison 挨在一起
    if not re.search(r"(?<!\d)4 楼[^。]{0,12}Fait Maison|Fait Maison[^。]{0,12}(?<!\d)4 楼", plain):
        bad.append(f"{page}:{hl}  酒店一节要写明早餐在 4 楼 Fait Maison 餐厅（中文「4 楼」＋「Fait Maison」）")
    if not re.search(r"Fait Maison[^.]{0,40}(?<!\d)4th floor", plain):
        bad.append(f"{page}:{hl}  酒店一节要写明早餐在 4 楼 Fait Maison 餐厅（英文「Fait Maison」＋「4th floor」）")
    # 酒廊说明不写楼层（确认信没写酒廊在几楼）
    for m in re.finditer(r"<strong>Club Mill[^<]*</strong>(.*?)</span>", hot, re.S):
        if re.search(r"\d+\s*楼|\d+(st|nd|rd|th) floor", re.sub(r"<[^>]+>", "", m.group(1))):
            bad.append(f"{page}:{hl}  酒廊说明不准写楼层（确认信没写酒廊在几楼）")
    # 公开仓库：整页不准有房号／确认号（它们只放老板 App）
    body = re.sub(r"<script.*?</script>|<style.*?</style>", lambda m: "\n" * m.group(0).count("\n"), src, flags=re.S)
    # 房号只在可见文字里找（去掉标签与属性，图片网址里的随机字母数字串里常有 29xx，会误伤）
    vis = re.sub(r"<[^>]+>", lambda m: " " * len(m.group(0)), body)
    for m in re.finditer(r"(?<![\w.,:/%-])29\d{2}(?![\w.,:/%-])", vis):
        bad.append(f"{page}:{line_of(vis, m.start())}  疑似房号「{m.group(0)}」——房号不放公开手册，只写楼层")
    for m in re.finditer(r"(?<!\d)52078\d{4}(?!\d)", body):
        bad.append(f"{page}:{line_of(body, m.start())}  疑似确认号「{m.group(0)}」——确认号不放公开手册")
    return bad


AGENCY_PAGE = "seoul-trip/agency.html"
AGENCY_DATA = os.path.join(REPO, "tools", "lib", "seoul-agency.json")
AGENCY_JP = ("food-samgang", "food-marusim")   # 鳗鱼／日式放日本料理组，其余 5 家放韩式烤肉组
AGENCY_TAG = '<div class="agtag"><b><span class="cn">旅行社推荐</span><span class="en">Agency pick</span></b></div>'


def agency_card_ids(src):
    """旅行社推荐、可以豁免选店标准的餐厅卡 id：卡上有「旅行社推荐／Agency pick」标签 **且** 快照有 agency_pick 注记，两样缺一不放行。"""
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    res = set()
    for m in re.finditer(r'<div class="evt" id="(food-[a-z]+)"[^>]*>(.*?)\n</div>\n</div>', src, re.S):
        g = re.search(r'class="btn-map" href="([^"]+)"', m.group(2))
        if AGENCY_TAG in m.group(2) and g and (snap.get(g.group(1).replace("&amp;", "&")) or {}).get("agency_pick"):
            res.add(m.group(1))
    return res


def check_agency(page, src):
    """第 36 项：旅行社推荐的 7 家并在餐厅区（2026-12-23 用户：「如果把旅行社的也整合进去我那边呢 但是标注旅行社找的」，
    混在各组里加「旅行社推荐」标签；取代 2026-12-15 的「我的跟他们的不要混」）；agency.html 只是跳转页。"""
    bad = []
    ap = os.path.join(REPO, AGENCY_PAGE)
    if not os.path.exists(ap):
        return [f"{AGENCY_PAGE}: 页面不存在（旧链接发出去过，要留跳转页）"]
    a = open(ap, encoding="utf-8").read()
    shops = json.load(open(AGENCY_DATA, encoding="utf-8"))["shops"]
    snap = json.load(open(SNAP, encoding="utf-8"))
    fa, fb = src.find('<section id="food">'), src.find('<section id="fun">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #food／#fun 区块，第 36 项失效"]
    food = src[fa:fb]
    gj = food.find('<div class="grp" id="grp-jp">')
    want = {"food-" + s["id"][3:]: s for s in shops}

    # ① 7 张卡都在 #food、都有标签、链接指对店、分组对
    urls = set()
    for cid, s in want.items():
        m = re.search(rf'<div class="evt" id="{cid}"[^>]*>(.*?)\n</div>\n</div>', food, re.S)
        if not m:
            bad.append(f"{page}: 餐厅区缺旅行社推荐的 #{cid} 卡")
            continue
        blk, ln = m.group(1), line_of(src, fa + m.start())
        if blk.count(AGENCY_TAG) != 1 or blk.find(AGENCY_TAG) > blk.find("<h3>"):
            bad.append(f"{page}:{ln}  {cid} 标题上方要有一个「旅行社推荐／Agency pick」标签")
        g = re.search(r'<a class="btn-map" href="([^"]+)"', blk)
        url = g.group(1).replace("&amp;", "&") if g else ""
        urls.add(url)
        hexid = s["google_id"]
        if not (hexid in url or url.endswith("?cid=" + str(int(hexid.split(":")[1], 16)))):
            bad.append(f"{page}:{ln}  {cid} Google 链接的地点 id 不是 {hexid}（链接指到别家了）")
        if f"did={s['naver_id']}&" not in blk.replace("&amp;", "&"):
            bad.append(f"{page}:{ln}  {cid} Naver 导航的 did 不是 {s['naver_id']}")
        info = snap.get(url) or {}
        note = info.get("agency_pick") or ""
        if "旅行社推荐" not in note or "不套用" not in note:
            bad.append(f"{page}:{ln}  {cid} 快照缺 agency_pick 注记（旅行社推荐，不套用 Google 4.2 门槛与选店标准）")
        if (info.get("google_rating"), info.get("google_reviews")) != (s["google_rating"], s["google_reviews"]):
            bad.append(f"{page}:{ln}  {cid} 快照的 Google 评分／评论数与 seoul-agency.json 不一致")
        grp = "jp" if 0 <= gj < m.start() else "bbq"
        if grp != ("jp" if cid in AGENCY_JP else "bbq"):
            bad.append(f"{page}:{ln}  {cid} 放在 {grp} 组（鳗鱼／日式放日本料理，排骨、白切肉、冷面、韩国料理放韩式烤肉）")

    # ② 标签与注记只给这 7 家（别的店不能靠它绕过选店标准）
    n_tag = len(re.findall(r'class="agtag"', food))
    if n_tag != len(want):
        bad.append(f"{page}: 餐厅区「旅行社推荐」标签 {n_tag} 个，应正好 {len(want)} 个")
    for url, info in snap.items():
        if info.get("agency_pick") and url not in urls:
            bad.append(f"{os.path.relpath(SNAP, REPO)}  「{info.get('title')}」不是旅行社那 7 家，却带 agency_pick 放行注记")
    if not re.search(r"\.agtag b \{[^}]*background", src):
        bad.append(f"{page}: 缺 .agtag b 的标签样式（要跟类型标签明显区分）")

    # ③ 餐厅区开头说明标签是什么；不再有另一页入口
    intro = food[:food.find('<div class="note amber">')]
    if "旅行社推荐" not in intro or "Agency pick" not in intro:
        bad.append(f"{page}:{line_of(src, fa)}  餐厅区开头要说明「旅行社推荐／Agency pick」是旅行社找的")
    if 'href="agency.html"' in src:
        bad.append(f"{page}: 不要再链到 agency.html（已并进餐厅区）")

    # ④ agency.html 是跳转页（旧链接点开不能坏）
    if not re.search(r'<meta http-equiv="refresh" content="0; ?url=index\.html#food"', a):
        bad.append(f"{AGENCY_PAGE}  要用 meta refresh 跳到 index.html#food")
    if 'href="index.html#food"' not in a or 'class="cn"' not in a or 'class="en"' not in a or "siteLangUser" not in a:
        bad.append(f"{AGENCY_PAGE}  跳转页要有一行中英双语的手动链接（href=index.html#food，语言认 siteLangUser）")
    if 'class="evt"' in a:
        bad.append(f"{AGENCY_PAGE}  跳转页不该再放餐厅卡（两处内容会对不上）")

    # ⑤ 离线缓存清单
    sw = open(os.path.join(REPO, "seoul-trip", "sw.js"), encoding="utf-8").read()
    if not re.search(r"BOOKS\s*=\s*\[[^\]]*agency\.html", sw):
        bad.append("seoul-trip/sw.js  BOOKS 预缓存清单里要有 ./agency.html")
    return bad


def _haversine_km(a, b):
    import math
    p = math.pi / 180
    h = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


# ---- 37. 玩乐区「海贼王卡」一组 3 家（2027-01-01 用户：「找球星和one peace卡 pokemon他们不要了」，原宝可梦卡 8 家整组拿掉；以下是旧说明：2026-12-21，用户：「都放进去」，含 Google 评分不到 4.2 的龙山官方店 3.6 与 Card Town 1.0）----
# 3 张卡都在、顺序固定；每张 4 张照片、两种评分、三颗按钮、分享按钮；不写价钱；组前有一句「不保证买得到」；卡店不进逐日行程。
POKE_IDS = ["fun-tcg24", "fun-pacific", "fun-cardroom"]
POKE_PRICE_RE = re.compile(r"₩|韩元|\bKRW\b|\bwon\b|价钱|价格|票价|多少钱|\bprices?\b|\bcosts?\b|\d,\d{3} ?(?:元|won)|\d+ ?元")
POKE_PICKS = {}   # 卡店只放玩乐区，不放逐日行程



def check_diorama(page, src):
    """第 41 项的 3D 沙盘部分（2026-12-23）。沙盘自己一个文件夹 seoul-trip/diorama/，手册改了行程／店家链接，它不会自己跟着变，靠这里对账：
    ① 海报、程序、地图数据、卫星底图都在，旧海报 diorama-full-poster.jpg 不准再引用；
    ② 每个地点的 Google 链接都要是手册里出现过的精准链接（改店没改沙盘就红），不准搜索链接、短链；
    ③ 点了跳回手册的锚点（#day01～#day05、#hotel、#mart-…）手册里都要有；
    ④ 不准写步行（用户：「都是做车」）；⑤ 不准有「说明」按钮与制作口吻（用户 2026-12-23：「说明也可以去掉了 不是给读者看的」）；
    ⑥ 地图与卫星图的署名要在（授权要求）；⑦ 每句中文都要有英文；⑧ 超市回酒店的分钟数跟车程快照一致。"""
    bad, d = [], os.path.join(REPO, "seoul-trip", "diorama")
    rd = lambda n: open(os.path.join(d, n), encoding="utf-8").read() if os.path.exists(os.path.join(d, n)) else ""
    need = ["index.html", "app.js", "core.js", "marks.js", "street.js", "over.js", "data.js", "data2.js", "lang.js", "dist.js",
            "three.module.min.js", "OrbitControls.js", "BufferGeometryUtils.js", "sat.jpg", "sat_s.jpg", "over.json"]
    need += [k + ".json" for k in re.findall(r"site: '(\w+)'", rd("data2.js"))]
    for n in sorted(set(need)):
        if not os.path.exists(os.path.join(d, n)):
            bad.append(f"seoul-trip/diorama/{n}: 3D 沙盘缺这个文件")
    if not os.path.exists(os.path.join(REPO, "seoul-trip", "diorama-poster.jpg")) or "diorama-poster.jpg" not in src:
        bad.append(f"{page}: 缺 3D 沙盘海报 diorama-poster.jpg")
    if "diorama-full-poster" in src:
        bad.append(f"{page}: 旧的平面沙盘海报已换掉，不准再引用 diorama-full-poster.jpg")
    html, app, lang = rd("index.html"), rd("app.js"), rd("lang.js")
    data = rd("data.js") + rd("data2.js")
    book = html_mod.unescape(src)
    links = [u for u in re.findall(r"\bg: ?'(https?://[^']+)'", data)]
    if len(links) < 13:
        bad.append(f"seoul-trip/diorama/data.js: 地点链接只找到 {len(links)} 个（应有 13 个：11 处＋2 家超市），对账失效")
    for u in links:
        if re.search(r"/maps/search|goo\.gl", u) or u not in book:
            bad.append(f"seoul-trip/diorama: 地点链接不是手册里的精准链接：{u[:90]}")
    for a in [f"day0{i}" for i in range(1, 6)] + ["hotel", "mart-songpa", "mart-myeongil"]:
        if f'id="{a}"' not in src:
            bad.append(f"{page}: 3D 沙盘要跳到 #{a}，手册里找不到")
    text = html + app + lang + data
    for m in re.finditer(r"步行|走路|\b[Ww]alk(?:ing)?\b|on foot", text):
        bad.append(f"seoul-trip/diorama: 沙盘不准写步行（这团都坐包车）：{text[max(0, m.start() - 15):m.end() + 15]!r}")
    for w in ("说明", "示意", "我按", "车程估"):
        if w in html + lang or f"'{w}" in app:
            bad.append(f"seoul-trip/diorama: 有写给制作者看的字「{w}」")
    for w in ("OpenStreetMap", "Copernicus"):
        if w not in html:
            bad.append(f"seoul-trip/diorama/index.html: 少了 {w} 的来源署名（授权要求）")
    en = set(re.findall(r"'((?:[^'\\\\]|\\\\.)*)': '", lang))
    zh = re.findall(r"\['(?:stay|go)','[^']+',[\d.]+,[\d.]+,'([^']+)'", rd("data.js")) + re.findall(r"\b(?:cn|meta|t): ?'([^']+)'", data) + re.findall(r'data-[ta]="([^"]+)"', html)
    for z in sorted(set(zh)):
        if re.search(r"[\u4e00-\u9fff]", z) and z not in en:
            bad.append(f"seoul-trip/diorama/lang.js: 这句没有英文：{z}")
    dt = os.path.join(REPO, "tools", "lib", "seoul-drive-times.json")
    mins = {v.get("id"): v.get("minutes") for v in json.load(open(dt, encoding="utf-8"))["places"].values()}
    for mid, name in (("mart-songpa", "Lotte Mart 松坡店"), ("mart-myeongil", "Emart 明逸店")):
        m = re.search(re.escape(name) + r"', meta: '[^']*开回酒店约 (\d+) 分钟", data)
        if not m or int(m.group(1)) != mins.get(mid):
            bad.append(f"seoul-trip/diorama/data2.js: {name} 开回酒店的分钟数跟车程快照（{mins.get(mid)}）不一致")
    return bad


def check_today_home(page, src):
    """「今天」首页（2026-12-23）。各站时刻、车程、里程单独存在 #todayData，这里跟 3D 沙盘与手册对账：
    ① 日期是 D0–D6 七天、标题与沙盘一致；② 每段的钟点跟 diorama/data.js 的 go 段一致、公里跟 dist.js 一致、分钟跟沙盘一致；
    ③ 每个地点在手册里有卡片、Naver 导航、Google 地图、照片；④ 航班号与手册登机牌一致；⑤ 中英成对、不写步行。"""
    bad = []
    m = re.search(r'<script type="application/json" id="todayData">\s*(.*?)\s*</script>', src, re.S)
    if not m:
        return bad + [f"{page}: 缺「今天」的数据 #todayData"]
    D = json.loads(m.group(1)); ln = line_of(src, m.start())
    if [d["date"] for d in D["days"]] != [f"2027-01-0{i}" for i in range(2, 9)]:
        bad.append(f"{page}:{ln}  「今天」要恰好 1/2–1/8 七天")
    # 2026-12-23 用户：「一打开就看到那边 封面就没有存在的意义了」——封面拿掉，「今天」是整页第一块，打开就在顶端
    wrap = src.find('<div class="wrap">')
    if 'class="cover"' in src or src[wrap:src.find('<section id="today"')].count("<div") > 1 or 'class="td-top"' not in src:
        bad.append(f"{page}: 封面已拿掉，「今天」（含标题 .td-top）要是整页第一块")
    if re.search(r"Tan |Hew |Thun |Chet ", src[wrap:src.find('<section id="flights">')]) or re.search(r"[（(]1[03] ?岁[)）]", src):
        bad.append(f"{page}: 页首不写同行人全名与孩子年龄（网页是公开的；座位在飞机卡）")
    if "data-td-kr" in src:
        bad.append(f"{page}: 「给司机看」已换成 Naver／Google 两颗按钮（用户 2026-12-23），不准加回")
    for need, why in (("data-td-step", "上一站／下一站按钮（用户 2026-12-23：行程提早或延后自己按一下就对上）"), ("seoulTodayStep", "手动停的那一站要记住"), ("照时间显示", "回到照时间显示的按钮"), ('class="td-tip"', "日期条上「点日期」的提示"), ("scroll-margin-top: var(--bars", "带 # 的网址要扣掉吸顶栏高度（用户 2026-12-23：手机一打开日期被上面挡住）"), ("anchorFix", "带 # 打开后重新对位的脚本"), ('id="tdPre"', "出发前先显示 7 天一览的位置（用户 2026-12-23）"), ("function pre(T)", "出发前搬 7 天一览、1/2 起换回当天的脚本"), ("shineOnce", "能点的第一次滑到会亮（用户 2026-12-23：「不然他们肯定不会点」）"), ("导航和介绍 ▾", "每一站写明点了会怎样的按钮")):
        if need not in src:
            bad.append(f"{page}: 「今天」缺{why}（{need}）")
    # 2026-12-23 用户抓到：在餐厅弹窗里点照片没反应，关掉弹窗才看到——照片大图 .lb 的层级比弹窗 .lsh 低
    zi = {k: max([int(v) for v in re.findall(r"(?m)^\." + k + r" \{[^}]*z-index: (\d+)", src)] or [0]) for k in ("lb", "lsh")}
    if not zi["lb"] > zi["lsh"] > 0:
        bad.append(f"{page}: 照片大图 .lb 的 z-index（{zi['lb']}）要高过餐厅弹窗 .lsh（{zi['lsh']}），不然照片开在弹窗后面")
    rd = lambda n: open(os.path.join(REPO, "seoul-trip", "diorama", n), encoding="utf-8").read()
    dio, dist, app = rd("data.js"), rd("dist.js"), rd("app.js")
    LEG = json.loads(re.search(r"LEG = (\{.*?\});", dist).group(1)); PAIR = json.loads(re.search(r"PAIR = (\{.*?\}), LEG", dist).group(1))
    go = {k: (float(a), float(b), t) for k, a, b, t in re.findall(r"\['go','([^']+)',([\d.]+),([\d.]+),'([^']+)'", dio)}
    est = {k: int(v) for k, v in re.findall(r"(shop\d): (\d+)", app)}
    shown = lambda v: round(v, 1) if v < 10 else int(v + .5)
    used = set()
    for d in D["days"]:
        for x in [d["n"]] + [v for s in d["s"] for v in [s.get("w"), s.get("n"), s.get("c"), s.get("t")] + (s.get("on") or []) if v]:
            if len(x) != 2 or not all(x) or re.search(r"[\u4e00-\u9fff]", x[1]) or re.search(r"步行|走路", x[0]) or re.search(r"\b[Ww]alk", x[1]):
                bad.append(f"{page}:{ln}  「今天」{d['date']} 要中英成对且不写步行：{x}")
        for s in d["s"]:
            who = f"{d['date']} {s['w'][0]} {s.get('p', '')}"
            if s.get("leg"):
                k = s["leg"]; used.add(k)
                if k not in go:
                    bad.append(f"{page}:{ln}  「今天」{who} 的 leg {k} 在沙盘 data.js 里没有"); continue
                a, b, t = go[k]
                if abs(a - s["h"]) > .01 or abs(b - s["e"]) > .01:
                    bad.append(f"{page}:{ln}  「今天」{who} 时刻 {s['h']}–{s['e']} 跟沙盘 {a}–{b} 不一致")
                if shown(LEG[k]) != s["km"]:
                    bad.append(f"{page}:{ln}  「今天」{who} 里程 {s['km']} 跟沙盘 {LEG[k]} 不一致")
                mm = re.search(r"车程约 (\d+) 分钟", t); want = int(mm.group(1)) if mm else est.get(k)
                if not s.get("line") and s.get("min") != want:
                    bad.append(f"{page}:{ln}  「今天」{who} 车程 {s.get('min')} 分钟跟沙盘 {want} 不一致")
            elif s.get("pair") and shown(PAIR[s["pair"]][0]) != s["km"]:
                bad.append(f"{page}:{ln}  「今天」{who} 直线公里跟沙盘不一致")
            if not s.get("f") and s.get("p") and s.get("on"):
                bad.append(f"{page}:{ln}  「今天」{who} 手册没写准钟点，不准显示在路上／几点到")
            for fl in re.findall(r"CX\d+", (s.get("c") or [""])[0]):
                if fl not in src[:m.start()] and fl not in src[m.end():]:
                    bad.append(f"{page}:{ln}  「今天」航班 {fl} 手册里没有")
            # 2026-12-31 用户：「一月三日图怎么变成沙盘了」——首页大图没有照片就会退回沙盘海报；每一站都要有自己的照片来源
            if d["date"][-2:] not in ("02", "08") and not (s.get("p") or s.get("l") or s.get("g")):
                bad.append(f"{page}:{ln}  「今天」{who} 没有照片来源（p／l／g 都没写），大图会变成沙盘")
            if s.get("g") and f'id="{s["g"]}"' not in src:
                bad.append(f"{page}:{ln}  「今天」{who} 借照片的卡 {s['g']} 不存在")
            p = s.get("p")
            if p:
                a = src.find(f'id="{p}"'); blk = src[a:a + 16000] if a > 0 else ""
                nx = re.search(r'\n<div class="(?:stop|evt|ev)[ "]|</section>', blk[10:]); blk = blk[:nx.start() + 10] if nx and p != "hotel" else blk
                for need, why in ((f'id="{p}"', "卡片"), ("nmap.place.naver.com", "Naver 导航"), ('class="gal"', "照片")):
                    if need not in blk:
                        bad.append(f"{page}:{ln}  「今天」要用到的 {p} 缺{why}")
                if not re.search(r"google\.com/maps/place|maps\.google\.com/\?cid", blk):
                    bad.append(f"{page}:{ln}  「今天」要用到的 {p} 缺 Google 地图链接")
                if p not in D["names"]:
                    bad.append(f"{page}:{ln}  「今天」的 names 缺 {p}")
    # 2027-01-01 用户：「第一晚下飞机后可以推荐他们去超市 但是一般他们都会找mart 这也是固定行程」
    d1p = [s.get("p") for s in D["days"][1]["s"] if s.get("p")]
    if d1p[:2] != ["d1-cvs", "hotel"] or "便利店买东西" not in src:
        bad.append(f"{page}: 1/3 凌晨落地后第一站要是酒店附近 24 小时的便利店（#d1-cvs，用户选的），再去酒店 check in；逐日与「今天」都要有")
    if "return s.h > 5 && s.p && s.p.indexOf('mart-') === 0" not in src:
        bad.append(f"{page}: 「晚餐去超市买」那张卡要跳过凌晨那站 mart（2027-01-01 验收抓到 1/3 被 Hanaro 顶掉）")
    # 首尾两天的航线图：航班号、起降时刻要跟飞机卡一致
    for k, no, dep, arr in ((0, "CX608", "11:45", "15:30"), (1, "CX426", "20:05", "00:40"), (2, "CX417", "10:00", "13:15"), (3, "CX605", "16:00", "17:45")):
        c = re.search(rf'<span class="code">CX</span>CX {no[2:]}</span>.*?<div class="time">([\d:]+)</div>.*?<div class="time">([\d:]+)</div>', src, re.S)
        fly = re.search(r"var FLY = (.*?);\n", src)
        if not c or (c.group(1), c.group(2)) != (dep, arr) or not fly or any(f"'{v}'" not in fly.group(1) for v in (no, dep, arr)):
            bad.append(f"{page}: 「今天」航线图 {no} 的时刻要跟飞机卡一致（{dep}→{arr}）；改航班要连 FLY 与这里一起改")
    miss = {k for k in go} - used
    if miss:
        bad.append(f"{page}:{ln}  沙盘有、「今天」没有的路段：{sorted(miss)}")
    return bad


def check_film(page, src):
    """动图 seoul-trip/film/（2026-12-31 用户：「两个都留 就照这样做」）。它有自己的一份站点表，改行程不会自动跟着变，这里对账：
    ① 每天经过的地点顺序＝首页 #todayData；② 有写车程的，分钟数一致；③ 每天最后一站是超市再回酒店；
    ④ 照片都是手册里有的；⑤ 不写步行、价钱、晚上；⑥ 地图署名在；⑦ 手册里有入口。"""
    bad, p = [], os.path.join(REPO, "seoul-trip", "film")
    for n in ("index.html", "map.jpg", "route.json", "cover.jpg"):
        if not os.path.exists(os.path.join(p, n)):
            return [f"seoul-trip/film/{n}: 动图缺这个文件"]
    h = open(os.path.join(p, "index.html"), encoding="utf-8").read()
    if '<a id="back" href="../index.html">' not in h:
        bad.append("seoul-trip/film/index.html: 要有一直看得到的「回手册」按钮（2026-12-31 用户：「这个打开了你要给个按钮回去手册」）")
    if 'href="film/index.html"' not in src:
        bad.append(f"{page}: 3D 沙盘卡片里要有动图入口（film/index.html）")
    st = re.findall(r"\{ day: (\d), leg: '([\w-]+)', at: '(\w+)', pic: '(\w+)', name: (\[.*?\]), when: (\[.*?\]), say: (\[.*?\]), go: (\[.*?\]) \}", h)
    if len(st) < 20:
        return bad + [f"seoul-trip/film/index.html: 只读到 {len(st)} 站，动图对账失效"]
    ids = {"hotel": "hotel", "galaxy": "d1-galaxy", "cvs": "d1-cvs", "mart1": "mart-myeongil", "everland": "d2-everland", "suwon": "d2-suwon", "mart": "mart-songpa", "lotte": "d3-lotte",
           "myeong": "d3-myeongdong", "tower": "d3-seoulsky", "bounce": "d4-bounce", "berry": "d4-berry", "hyundai": "d5-hyundai", "seouldal": "d5-seouldal"}
    D = json.loads(re.search(r'id="todayData">\s*(.*?)\s*</script>', src, re.S).group(1))
    for k in range(5):
        want = [(s["p"], s.get("min")) for s in D["days"][k + 1]["s"] if s.get("p")]
        got = [(ids.get(x[2], x[2]), x[7]) for x in st if int(x[0]) == k]
        if [w[0] for w in want] != [g[0] for g in got]:
            bad.append(f"seoul-trip/film: 1/{k + 3} 的站点顺序 {[g[0] for g in got]} 跟手册首页 {[w[0] for w in want]} 不一致")
            continue
        if not got[-2][0].startswith("mart-") or got[-1][0] != "hotel":
            bad.append(f"seoul-trip/film: 1/{k + 3} 最后要是超市 → 回酒店")
        for n, ((i, mn), (_, go)) in enumerate(zip(want, got)):
            if n and want[n - 1][0] == "d3-seoulsky":
                continue   # 首页的超市车程从明洞算（Seoul Sky 可选），动图真的先上塔再去超市，两个数字本来就不同
            m = re.search(r"车程约 (?:(\d+) 分钟|1 小时(?: (\d+) 分钟)?)", go)
            v = None if not m else int(m.group(1)) if m.group(1) else 60 + int(m.group(2) or 0)
            if mn and v and i != "hotel" and v != mn:
                bad.append(f"seoul-trip/film: 1/{k + 3} {i} 写车程 {v} 分钟，手册是 {mn}")
    book = html_mod.unescape(src)
    for u in re.findall(r'"(https://search\.pstatic\.net/[^"]+)"', h):
        if u not in book:
            bad.append(f"seoul-trip/film: 照片不是手册里的：{u[-60:]}")
    words = " ".join(" ".join(x[4:]) for x in st)
    for m in re.finditer(r"步行|走路|晚上|今晚|\b[Ww]alk|[Tt]onight|₩|韩元|\bKRW\b", words):
        bad.append(f"seoul-trip/film: 不准写「{m.group(0)}」")
    for w in ("OpenStreetMap", "Copernicus"):
        if w not in h:
            bad.append(f"seoul-trip/film/index.html: 少了 {w} 的来源署名（授权要求）")
    return bad


def check_fun_chip_days(page, src):
    """玩乐卡小标签上的日期要跟逐日行程对得上（2026-12-23：NANTA 改到 1/5 后卡上还写「D4 晚上可选」）。
    只查逐日里有连到的卡；「休息／休馆」的日期是营业信息，不算。"""
    bad, days = [], {}
    for d in range(1, 6):
        a, b = src.find(f'id="day0{d}"'), src.find(f'id="day0{d + 1}"')
        for f in set(re.findall(r'href="#(fun-[a-z0-9]+)"', src[a:b])):
            days.setdefault(f, set()).add(d)
    if not days:
        return [f"{page}: 逐日行程里找不到任何玩乐卡链接，玩乐卡日期检查失效"]
    fa, fb = src.find('<section id="fun">'), src.find('<section id="mart">')
    for m in re.finditer(r'<div class="evt" id="(fun-[a-z0-9]+)">(.*?)(?=<div class="evt" id=|$)', src[fa:fb], re.S):
        for c in re.finditer(r'<span class="chip[^"]*"><span class="cn">([^<]*)</span>', m.group(2)):
            t = c.group(1)
            if m.group(1) not in days or re.search(r"休息|休馆", t):
                continue
            for x in re.finditer(r"\bD([1-5])\b|(?<!\d)1/([3-7])(?!\d)", t):
                d = int(x.group(1)) if x.group(1) else int(x.group(2)) - 2
                if d not in days[m.group(1)]:
                    bad.append(f"{page}:{line_of(src, fa + m.start(2) + c.start())}  {m.group(1)} 小标签写「{t}」，但行程排在 {'、'.join(f'1/{k + 2}' for k in sorted(days[m.group(1)]))}")
    return bad


def check_upgrade_1222(page, src):
    """第 41 项（2026-12-22，AI Studio 升级版转正）：
    ① 升级功能俱在：3D 沙盘（2026-12-23 用户「放进首尔手册，换掉旧海报」：海报 diorama-poster.jpg＋全屏打开 diorama/，见 check_diorama）、
       全手册搜索、可翻面登机牌（含「可翻面」提示）、「今天」首页（todayHome，2026-12-23 用户「放进首尔手册」，见 check_today_home）、餐厅「有冷面」筛选；
       更早那版 3D 沙盘页（diorama-3d.html）与 samples 页已拿掉，不准有链接。
    ② 用户抓到的错：沙盘写了「步行／Walk」——这团去哪都坐包车（用户：「我们去lotte world不会用走的 都是做车」），沙盘标签与说明不准有步行／走路／walk；
       全页不准写「X 站 N 号出口」这类地铁指路；Naver 导航按钮要写明是 Naver（用户：「那个不是navigate吧 那是naver地图」），不准只写 Navigate；
       沙盘地标的链接不准是搜索链接（map.naver.com/p/search、google.com/maps/search）；登机牌背面不准出现「CXCX」这种重复代码的写法。"""
    bad = []
    bad += check_diorama(page, src)
    bad += check_film(page, src)
    bad += check_fun_chip_days(page, src)
    bad += check_today_home(page, src)
    for need, why in (("dioramaMap", "3D 沙盘海报"), ("dioramaFull", "3D 沙盘全屏打开"), ("initGlobalSearch", "全手册搜索"),
                      ("initFlipPasses", "可翻面登机牌"), ("bp-flip-tab", "登机牌「可翻面」提示"), ("todayHome", "「今天」首页"), ("daySummary", "每天开头的今日摘要（2026-12-23 拿掉过，用户要回来）"),
                      ('data-lf-chip="cold"', "餐厅「有冷面」筛选"),
                      ('id="lsh"', "逐日餐厅名点了弹出当天候选卡（用户 2026-12-22：「要点第二家的话又要滑上去 这样会很麻烦」）"),
                      ("lunchSheet", "午餐候选弹出卡脚本"),
                      ("compactFun", "玩乐区改成一行一家的清单、点了弹出卡（2026-12-24，手机从约 75 屏缩到约 32 屏）"),
                      ("compactDays", "行程只展开今天／出发前第一天，其他天收起"),
                      (".cl-row[data-tapped] i", "能点的地方按下去都会亮（用户 2026-12-24：「那些等点的地方你都做成会发亮」）"),
                      (".bpass[data-tapped] .bp-face", "登机牌按下去会亮"),
                      (".cl-row i, .bp-flip-tab, .bp-cta-front strong, .btn-act, .kc", "玩乐清单、登机牌提示、不吃牛卡第一次滑到会亮一下"),
                      ("clGlow", "「点我展开这一天」会发亮（用户：「要做能发亮可以点开的 很多时候他们都不知道」）"),
                      ("a[href^=\"#mart-\"]", "逐日超市名点了也弹出卡（用户 2026-12-22：「超市也一样搞这个」）"),
                      ("a[href^=\"#fun-\"]", "逐日推荐玩乐点了也弹出卡（用户 2026-12-22：「每日玩乐推荐也做成卡」）"),
                      ("['超市', 'Groceries'", "今日摘要有超市一行（推荐几家＋其他几家、共几家）"),
                      ("data-lsh-more", "「今天」午餐写「附近还有 N 家（共 M 家）」，跟餐厅区筛选家数对得上（用户 2026-12-22：「上面跟下面数目不一样」）")):
        if need not in src:
            bad.append(f"{page}: 缺 {why}（{need}）")
    for m in re.finditer(r"diorama-3d\.html|samples(?:-[a-z]+)?\.html", src):
        bad.append(f"{page}:{line_of(src, m.start())}  3D 沙盘页／样本页已拿掉，不准再连 {m.group(0)}")
    vis = re.sub(r"<script.*?</script>|<style.*?</style>", " ", src, flags=re.S)
    for m in re.finditer(r"站 ?\d+ ?号出口|Station, Exit \d", vis):
        bad.append(f"{page}:{line_of(src, m.start())}  不准写地铁出口指路（这团坐包车）：{m.group(0)}")
    for m in re.finditer(r'<span class="en">Navigate</span>', src):
        bad.append(f"{page}:{line_of(src, m.start())}  Naver 导航按钮英文要写 Naver Map，不准只写 Navigate")
    # 3D 沙盘离线（2026-12-23 用户：「改手册让它自动下载」）：手册载入后背景存好 diorama/ 全部 js／json＋卫星底图，
    # 清单要跟资料夹里的文件一致（漏一个，没打开过 3D 沙盘的人到了首尔没网就打不开）
    dm = re.search(r"var DIORAMA_FILES = (\[[^\]]*\])", src)
    if "warmDiorama" not in src or not dm:
        bad.append(f"{page}: 缺 3D 沙盘背景预存（warmDiorama／DIORAMA_FILES）——没打开过 3D 沙盘的人没网会打不开")
    else:
        ddir = os.path.join(REPO, "seoul-trip", "diorama")
        want = sorted(f for f in os.listdir(ddir) if f.endswith((".js", ".json"))) if os.path.isdir(ddir) else []
        got = sorted(x for x in json.loads(dm.group(1)) if x)
        if got != want:
            bad.append(f"{page}:{line_of(src, dm.start())}  DIORAMA_FILES 跟 seoul-trip/diorama/ 的 js／json 对不上：少 {sorted(set(want) - set(got))}，多 {sorted(set(got) - set(want))}")
        for img in ("sat_s.jpg", "sat.jpg"):
            if not os.path.exists(os.path.join(ddir, img)) or img not in src[src.find("function warmDiorama"):src.find("function warmDiorama") + 800]:
                bad.append(f"{page}: 3D 沙盘背景预存要按屏幕大小存 {img}（diorama/core.js 的 small 判断）")
    if "head.textContent.replace" in src:
        bad.append(f"{page}: 登机牌背面的航班号不准用 head.textContent（会拼成 CXCX 608）")
    return bad

def check_pokemon_cards(page, src):
    bad = []
    fa, fb = src.find('<section id="fun">'), src.find('<section id="mart">')
    if fa < 0 or fb < 0:
        return [f"{page}: 找不到 #fun／#mart，海贼王卡检查失效"]
    fun = src[fa:fb]
    gm = re.search(r'<div class="grp"><span class="cn">海贼王卡（3 家）</span><span class="en">One Piece cards \(3\)</span></div>', fun)
    if not gm:
        bad.append(f"{page}:{line_of(src, fa)}  玩乐区缺「海贼王卡（3 家）／One Piece cards (3)」分组标题")
        gm_start = None
    else:
        gm_start = gm.start()
        nxt = re.search(r'<div class="grp">', fun[gm.end():])
        grp_end = gm.end() + nxt.start() if nxt else len(fun)
        sec = fun[gm.end():grp_end]
        note = re.search(r'<div class="note amber"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', sec, re.S)
        if not note or "不保证" not in note.group(1) or "not guaranteed" not in note.group(2):
            bad.append(f"{page}:{line_of(src, fa + gm.start())}  海贼王卡组前要有一句 .note.amber：现货天天变、不保证买得到（中英都要）")
        ids = re.findall(r'<div class="evt" id="(fun-[a-z0-9]+)">', sec)
        if ids != POKE_IDS:
            bad.append(f"{page}:{line_of(src, fa + gm.start())}  海贼王卡组要依序是这 3 张 {POKE_IDS}，实际 {ids}")
    snap = json.load(open(SNAP, encoding="utf-8")) if os.path.exists(SNAP) else {}
    for cid in POKE_IDS:
        cm = re.search(r'<div class="evt" id="%s">(.*?)\n</div>\n</div>' % cid, fun, re.S)
        if not cm:
            continue
        blk, ln = cm.group(1), line_of(src, fa + cm.start())
        imgs = re.findall(r"<img [^>]*>", blk)
        if len(imgs) != 4 or any(not re.search(r'alt="[^"]{6,}"', i) for i in imgs):
            bad.append(f"{page}:{ln}  {cid} 要恰好 4 张带 alt 的照片，实际 {len(imgs)} 张")
        rate = re.search(r'<div class="rate"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', blk)
        if not rate or not re.search(r"Google (\d\.\d|未显示评分)", rate.group(1)) or "Naver" not in rate.group(1) or "Naver" not in rate.group(2):
            bad.append(f"{page}:{ln}  {cid} 评分行要同时写 Google 与 Naver")
        if len(re.findall(r'<a class="btn-map" href="https://(?:maps\.google\.com/\?cid=\d+|www\.google\.com/maps/place/)', blk)) != 1:
            bad.append(f"{page}:{ln}  {cid} 要恰好一颗 Google 精准地图按钮（?cid= 或 /maps/place/）")
        if len(re.findall(r'class="btn-map btn-map-naver" href="https://nmap\.place\.naver\.com/launchApp/route\?', blk)) != 1:
            bad.append(f"{page}:{ln}  {cid} 要恰好一颗 Naver 导航（launchApp/route）")
        if len(re.findall(r'class="btn-map btn-map-naver" href="https://m\.place\.naver\.com/place/\d+/home\?locale=zh_CN" data-naver-locale', blk)) != 1:
            bad.append(f"{page}:{ln}  {cid} 要恰好一颗 Naver 中文介绍（m.place …?locale=zh_CN＋data-naver-locale）")
        if 'data-share onclick="shareCard(this)"' not in blk:
            bad.append(f"{page}:{ln}  {cid} 缺分享按钮")
        if 'class="chip hours"' in blk:
            bad.append(f"{page}:{ln}  {cid} 营业时间只写在说明里，不准再做 chip hours 标签")
        txt = re.sub(r"<[^>]+>", " ", re.sub(r'<div class="rate">.*?</div>|<div class="links">.*?</div>|<img[^>]*>', "", blk, flags=re.S))
        mm = POKE_PRICE_RE.search(txt)
        if mm:
            bad.append(f"{page}:{ln}  {cid} 不准写价钱：「{txt[max(0, mm.start() - 8):mm.end() + 8].strip()}」")
        d = re.search(r'<div class="desc"><span class="cn">(.*?)</span><span class="en">(.*?)</span></div>', blk, re.S)
        if not d:
            bad.append(f"{page}:{ln}  {cid} 缺说明")
            continue
        cn, en = plain(d.group(1).replace("<br>", "")), plain(d.group(2).replace("<br>", ""))
        if len(cn) > 302 or len(en) > 646:
            bad.append(f"{page}:{ln}  {cid} 说明太长：中文 {len(cn)} 字（≤302）、英文 {len(en)} 字（≤646）")
        if not re.search(r"<strong>营业时间：</strong>[^<]*\d{1,2}:\d{2}", d.group(1)) or "<strong>Hours:</strong>" not in d.group(2):
            bad.append(f"{page}:{ln}  {cid} 要写带钟点的营业时间（中英）")
        if not re.search(r"<strong>离酒店：</strong>(车程约 \d+ 分钟|直线约 [\d.]+ 公里)", d.group(1)):
            bad.append(f"{page}:{ln}  {cid} 要写「离酒店：车程约 X 分钟」或步行可达的「直线约 X 公里」")
        if not re.match(r"地址：[^。]+。", d.group(1)):
            bad.append(f"{page}:{ln}  {cid} 说明要以「地址：…。」开头（分享按钮读它）")
        info = snap.get((re.search(r'class="btn-map" href="([^"]+)"', blk) or [None, ""])[1]) if re.search(r'class="btn-map" href="([^"]+)"', blk) else None
        if not info:
            continue
    # 逐日推荐框
    for d_, cid in POKE_PICKS.items():
        dm_ = re.search(rf'<div class="day" data-date="2027-01-0{d_ + 2}" id="day0{d_}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        bx = re.search(r'<div class="note amber"[^>]*><span class="cn"><strong>推荐玩乐.*?</div>', dm_.group(1), re.S) if dm_ else None
        if not bx or f'href="#{cid}"' not in bx.group(0):
            bad.append(f"{page}: D{d_}（1/{d_ + 2}）的「推荐玩乐」框要连 #{cid}")
    d3 = re.search(r'<div class="day" data-date="2027-01-05" id="day03">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
    itin = src[src.find('<section id="itinerary"'):fa]
    for m in re.finditer(r'href="#(fun-(?:tcg24|pacific|cardroom|hobbykorea|fourcards|bscards))"', itin[:itin.find('<section id="food"')]):
        bad.append(f"{page}: 逐日行程不准提卡店 #{m.group(1)}（用户 2026-12-31：「别放主行程 放进小孩子玩乐推荐那边就好」）")
    for m in re.finditer(r"宝可梦卡（|Pok\u00e9mon cards \(|fun-pk|CardGem|Card Town", src):
        bad.append(f"{page}:{line_of(src, m.start())}  宝可梦卡店用户不要了（2027-01-01「pokemon他们不要了」），不准再出现「{m.group(0)}」")
    return bad


# ---- 39. 旅行社 2026-12-18 确认版行程（2026-12-22 用户同意逐项改）----
# 1/3 拿掉草莓；1/5 午餐后去明洞（旅行社行程）、Seoul Sky 改「晚上·可选」且不再写门票已含；1/6 下午改采草莓（每人 500 克＝1 盒）、
# 不再去明洞；1/7 气球「看天气，可能停飞或调整」；Opera Suite 一张 King 床另加两张床；中文导游＋Mercedes-Benz Sprinter。
# 导游姓名、手机号只放老板 App，本页（公开仓库）一个字都不准有。
# 本仓库公开：检查里也不写导游名字本身，只存它小写后的 SHA-256
GUIDE_PHONE = r"\+82[\s\-()]*0?10|(?<![\d\-])010[\s\-]\d{3,4}[\s\-]\d{4}"
GUIDE_NAME_SHA256 = "2af4c646c9969d2260615b414f63ca1c909c225d482cff1ff5261b3bd1bce770"


def check_agency_1218(page, src):
    bad = []
    def day(n):
        m = re.search(rf'<div class="day" data-date="[^"]*" id="day0{n}">(.*?)(?=\n<div class="day" |\n</section>)', src, re.S)
        return (m.group(1), line_of(src, m.start())) if m else ("", 0)
    (d1, l1), (d3, l3), (d4, l4), (d5, l5) = day(1), day(3), day(4), day(5)
    for m in re.finditer(r"草莓|[Ss]trawberr|Kkotboda|d1-berry", d1):
        bad.append(f"{page}:{l1 + d1[:m.start()].count(chr(10))}  1/3 不再采草莓（旅行社 12-18 版搬到 1/6），不准出现「{m.group(0)}」")
    # 1/5：午餐后明洞，Seoul Sky 晚上可选
    ev = {}
    for d_, body in ((3, d3), (4, d4)):
        ev[d_] = re.findall(r'<div class="ev(?: [a-z]+)?"><div class="t">(.*?)</div><h4>(.*?)</h4><div class="s">(.*?)</div></div>', body, re.S)
    mye = [e for e in ev[3] if "下午" in e[0] and "明洞" in e[1]]
    if len(mye) != 1:
        bad.append(f"{page}:{l3}  1/5 要有一条「下午 · 明洞商圈」（旅行社行程）")
    else:
        for need in ("旅行社行程", "agency itinerary"):
            if need not in mye[0][2]:
                bad.append(f"{page}:{l3}  1/5 明洞那条缺「{need}」")
    sky = [e for e in ev[3] if "Seoul Sky" in e[1]]
    if len(sky) != 1 or "傍晚" not in sky[0][0] or "可选" not in sky[0][1] or "optional" not in sky[0][1]:
        bad.append(f"{page}:{l3}  1/5 的 Seoul Sky 要是「傍晚 · …（可选）」（2026-12-29 用户：最多到傍晚，不写晚上）／optional，不再排在下午")
    i = d3.find('<div class="stop" id="d3-seoulsky">')
    for part, what in ((sky[0][2] if sky else "", "晚上那条"), (d3[i:] if i >= 0 else "", "Seoul Sky 卡")):
        mm = re.search(r"门票含在|含在旅行社|门票已含|included in the agency|Ticket included", part)
        if mm:
            bad.append(f"{page}:{l3}  旅行社新版没列 Seoul Sky 门票，{what}不准写「{mm.group(0)}」")
    if 'id="d3-myeongdong"' not in d3:
        bad.append(f"{page}:{l3}  1/5 要有明洞街卡（#d3-myeongdong）")
    # 1/6：采草莓，不再去明洞
    berry = [e for e in ev[4] if "下午" in e[0] and "采草莓" in e[1]]
    if len(berry) != 1 or any(n not in berry[0][1] + berry[0][2] for n in ("旅行社行程", "16:00 关门", "closes at 16:00", "室内")):
        bad.append(f"{page}:{l4}  1/6 要有「下午 · 采草莓（旅行社行程）」：室内草莓园，写明农场 16:00 关门，中英都写")
    if 'id="d4-berry"' not in d4:
        bad.append(f"{page}:{l4}  1/6 要有草莓农场卡（#d4-berry）")
    if any("明洞" in e[1] for e in ev[4]) or "d4-myeongdong" in src or 'id="d4-myeongdong"' in d4:
        bad.append(f"{page}:{l4}  1/6 下午已改采草莓，不再排明洞（时间轴站点与明洞街卡都要拿掉）")
    if "fun-pkgem" in d4:
        bad.append(f"{page}:{l4}  CardGem 已随明洞搬到 1/5，1/6 的推荐框不准再连它")
    # 车程对着 seoul-drive-times.json
    legs = json.load(open(DRIVE_JSON, encoding="utf-8")).get("legs", {})
    for key, entry, ln, lab in (("jamsil_myeongdong", mye, l3, "蚕室 → 明洞"), ("bounce_berry", berry, l4, "Super Park → 草莓农场")):
        want = legs.get(key, {}).get("minutes")
        if want is None:
            bad.append(f"seoul-drive-times.json 的 legs 缺 {key}（{lab}）")
        elif not entry or f"车程约 {want} 分钟" not in entry[0][2] or f"about {want} min" not in entry[0][2]:
            bad.append(f"{page}:{ln}  {lab} 要写「车程约 {want} 分钟」／about {want} min（legs.{key}）")
    for need in ("气球看天气，可能停飞或调整", "The balloon depends on the weather and may be grounded or rescheduled"):
        j = d5.find('<div class="stop" id="d5-seouldal">')
        if j < 0 or need not in d5[j:]:
            bad.append(f"{page}:{l5}  1/7 SEOULDAL 缺「{need}」")
    for need in ("一张 King 床，另加两张床", "one king bed + two extra beds", "全程有中文导游陪同", "Mercedes-Benz Sprinter",
                 "A Chinese-speaking guide is with you throughout"):
        if need not in src:
            bad.append(f"{page}: 缺「{need}」（旅行社 12-18 版：分房、导游与包车）")
    if "给保姆加一张床" in src or "extra bed for the nanny" in src:
        bad.append(f"{page}: Opera Suite 已改成另加两张床，旧说法不准回来")
    folder = os.path.dirname(os.path.join(REPO, page))
    for name in sorted(os.listdir(folder)):
        if not name.endswith((".html", ".js", ".json", ".webmanifest")):
            continue
        t = src if name == os.path.basename(page) else open(os.path.join(folder, name), encoding="utf-8").read()
        # 照片网址里有很长的数字串，只扫网址以外的文字
        t = re.sub(r'(?:src|href)="[^"]*"', '""', t)
        hits = list(re.finditer(GUIDE_PHONE, t))
        hits += [m for m in re.finditer(r"[A-Za-z]{3,}", t) if hashlib.sha256(m.group(0).lower().encode()).hexdigest() == GUIDE_NAME_SHA256]
        for m in hits:
            bad.append(f"seoul-trip/{name}:{line_of(t, m.start())}  公开页面不准有导游姓名／手机号（只放老板 App）")
    return bad


def main(argv):
    page = argv[0] if argv else PAGE
    path = page if os.path.isabs(page) else os.path.join(REPO, page)
    src = open(path, encoding="utf-8").read()
    bad = check_photo_count(page, src) + check_changsal(page, src) + check_status(page, src) + check_naver(page, src) + check_groups(page, src) + check_events(page, src) + check_lunch_only(page, src) + check_day00(page, src) + check_depart_time(page, src) + check_meals(page, src) + check_lunch_slot(page, src) + check_seat_maps(page, src) + check_ratings(page, src) + check_reader_voice(page, src) + check_overview_nav_filter(page, src) + check_precheck_moved(page, src) + check_rv1(page, src) + check_no_cheap_noodles(page, src) + check_drive_times(page, src) + check_everland_guide(page, src) + check_fun_ratings(page, src) + check_fun_not_itinerary(page, src) + check_food_desc_length(page, src) + check_0104_more(page, src) + check_food_no_price(page, src) + check_food_naengmyeon(page, src) + check_d4_berry(page, src) + check_dinner_mart(page, src) + check_brand_signage(page, src) + check_no_mealbar_midday(page, src) + check_card_completeness(page, src) + check_swap_d1_d3(page, src) + check_lunch_window_d2d3(page, src) + check_fast_pass(page, src) + check_lotte_fun_picks(page, src) + check_hotel_club(page, src) + check_agency(page, src) + check_pokemon_cards(page, src) + check_agency_1218(page, src) + check_d4_lunch(page, src) + check_upgrade_1222(page, src) + check_food_from_spot(page, src)
    if bad:
        print(f"✗ 首尔手册 {len(bad)} 处不符：")
        for b in bad:
            print("  " + b)
        return 1
    print("✓ 首尔手册：每张地点卡 4 张照片、窗棂纹带完整、所有地点状态都是 open、Naver 导航＋中文菜单／介绍按钮与快照一致且页面零 map.naver.com、餐厅分组与 Naver 类别一致、限时活动区已移除（无 #events／ev-* 卡／快照条目）、只排午餐（无晚餐建议、餐厅都有午餐时段）、1/2 出发日 D0 俱全、D2–D5 每天 10:00 出发（D1 睡饱后出发）、逐日午餐站点只引用现有餐厅（当天午餐有开、直线距离在上限内；吃饭栏已拿掉）、D1–D5 每天一个午餐站点（D1／D2／D3 写「中午」、D4–D5 12:30）且饭前先排景点、每张登机牌座位文字与座位图一一对应、每张地点卡 Google＋Naver 两种评分与快照一致（Naver 无收录的写明）、全页不叫读者自己查证／去做且不写打车地铁（只写车程或直线公里）、每张餐厅／玩乐／活动卡有分享按钮、每个逐日站点有地图按钮、全本大白话（无「不嫌幼／备案／午市」等压缩写法）、JUMP／VR Zone／国立果川科学馆三卡俱在且 1/4 休已标、总览块（7 天一览／航班住宿按钮）＋手机底部导航 5 项＋餐厅午餐筛选（每张卡的 data-lunch-days／data-km／data-trip-km 对着营业时间与快照坐标重算，data-cat／data-g／data-nrev 对着分组与卡面评分行，种类与三个开关齐全）俱全、页首确认框已拿掉（无 #precheck／#pc- 死链）、入境条在实用资讯第一条、不写订房手续（VIP 团有人代办）、没有拉面／拌面／荞麦面／炸猪排／大阪烧店（类型标签＋Naver 类别）、旅行社 rv.1 事实俱全（VE Elite Travel、Sofitel 三间分房、D1 Galaxy＋午餐、D3 乐天世界＋午餐＋明洞＋晚上可选 Seoul Sky、D4 SMOB＋午餐＋采草莓、D4 无弘大、五天 27 家午餐店、气球与简便早餐）、没有自助烤肉店、车程按新酒店重算并乘系数（每张卡「离酒店」＝OSRM 车程 × JSON 的 factor，机场与逐日各段及由它推出的到达时刻同值，「再多留三成时间」声明只写一处）、玩乐区评分门槛（只放行 Fun City 两家）与 8 家新增电玩城事实俱全、D2 爱宝乐园详细介绍的事实俱全且对得上官网资料（各类设施数、五个园区、室内清单、旅行社优先入场、停运名单、两个孩子的身高线）、每张餐厅卡说明不超过最长旧卡（中文 302 字／英文 646 字）、Naver 菜单有冷面的餐厅说明里都写了冷面（水／拌按品项）且没有冷面的不乱写、超市独立一节 4 家卡片俱全（含用户选入的 Emart 千户店；开回酒店车程 ≤30 分钟且对得上车程表、没有水原 Traders）、D1–D5 每天时间轴最后一行是「傍晚 · 超市买晚餐 → 回酒店」并连到对应超市卡、每张地点卡（含酒店）都有 Naver 导航＋介绍／菜单按钮（查不到的须在快照写 naver_missing_note 并标「Naver 无收录」）与「离酒店」一行、1/3（Galaxy→午餐）与 1/5（乐天世界→午餐→明洞→可选 Seoul Sky）的骨架／标题／总览／徽章／筛选基准／营业日俱全、爱宝 Q-Pass 与乐天世界 Magic Pass 快速通道（当天现场选）俱全且 D2 没有旧的优先入场、D2／D3 13:00–14:00 离园最晚 15:00 且午餐点名的店 13:00–16:00 不午休、乐天世界孩子段（按 140／158 厘米，不含过山车／已关闭／来源矛盾的设施）与 1/3／1/6／1/7 每天一个推荐玩乐框（连现有玩乐卡、距离与营业时间对得上）、旅行社推荐 7 家并在餐厅区两组里、每张带「旅行社推荐」标签且只有这 7 张带、agency.html 是跳到 index.html#food 的跳转页、sw 预缓存含它、旅行社 12-18 版变动俱全（草莓在 1/6、明洞在 1/5、气球看天气、Opera 两张加床、中文导游＋Sprinter、无导游姓名电话）、1/6 午餐点名往草莓园方向的 4 家日料且不点市区那 6 家、草莓农场是 아라딸기 체험농장")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
