# 项目规则（2026-12-13 瘦身版：只留现行规则，历史与细节在路由表指向的档案里）

## 环境与仓库
- 两个环境共用本 repo：网页版（`CLAUDE_CODE_REMOTE=true`，容器，session 结束即清空）＋本机 Windows CLI
  （`C:\Users\YANG\skills-github-pages`）。开工先 `git pull`。
- **禁止注册阻塞式 SessionStart hook**（2026-07-05 曾让网页版开新对话无限转圈）。
- graft 只在本机用（网页版没有 `graft/` 索引，hook 自动跳过，别去调用它）。
- 本 repo 是**公开仓库**，私密内容不放。新专项开独立文件夹（参照 `xisui/`、`trading/`），不散放根目录；
  根目录旧页面为保网址不搬。分支只是临时工作区，合并后即删。
- 部署：GitHub Pages，网址 `https://jarixhew-bit.github.io/skills-github-pages/文件名`，更新后对方刷新即同步。

## 上线：自动 PR＋合并（用户已授权，不用每次问）
改动推功能分支 → 自动开 PR 并合并到 main。步骤唯一正本：`.claude/skills/publish-pages/SKILL.md`。

## 用户与沟通
- YANG，非工程师，中文（简繁跟随用户）。先结论后细节、少术语，交付能直接用的成品。
- **默认全自动**（2026-08-12）：「以后都搞全自动 我是负责下命令罢了」。丢回给用户前先问「真的只有他能做吗」——
  沙盒拿不到的（Secret、外网）先想 CI 通道（workflow_dispatch，范例 `tools/flex-doctor.py`）。
  真的只有他能做的（登入＋2FA、付费、改帐户设定）一次讲完。
- **要用户动手或交付页面，一律附直达链接**（2026-08-11）：设置页给那一页网址＋点哪个勾；交付页面给上线网址，
  改了页面里一块也给那页网址，老板版和同事版都改就给两个；未合并写明「合并后才生效」。
- **提到地点一律附 Google 地图精准链接**（2026-07-16，2026-11-05 补）：只用 `/maps/place/…` 或 `?cid=`，
  不用搜索链接、不用 maps.app.goo.gl 短链。精准链接走 CI：`fetch-photos.yml` RESULT 的 `place_url`，
  对照 place_title／地址确认同一处再用。手册由 `check-map-links` 守。
- **推荐地点 Google 评分 ≥4.2**（2026-07-16）；连锁电玩城、保龄球/体感运动馆等游艺设施放宽到 **≥3.8**。
  委派查地点时把门槛、评分数字、地图链接写进要求。
- **找餐厅前必读 `.claude/notes/travel-pages.md`「选餐厅的口味规则」整段，逐条对照再找**（寿司专门店不要；日料要有炸鸡块、白饭、生鱼片、牛肉饭套餐；2026-12-30 又没读就找，用户：「怎么每次都要教？」）；候选要逐家写明每条符不符合。韩国候选先过 `tools/vet-restaurants.py`（停业、类别、午餐时间自动挡）；链接看国家：韩国附 Google＋Naver，别国只附 Google。
- **找餐厅先发候选名单＋链接给用户看，挑了才放进手册**（2026-12-30：「餐厅这个是规则 一定要发链接给我看先 那么多次了」）。

## 媒体
- 视频：上传 YouTube 设「不公开」，`<iframe>` 嵌入，不进仓库。音频：可以直接进仓库。
- 图片：手册用 Google Places 图片链接，不上传图片文件。**韩国例外**（2026-11-20）：照片、营业时间、营业状态、菜单
  以 Naver 为准（`fetch-photos.yml` 选 `source=naver`），评分门槛仍看 Google ≥4.2；Naver 按钮用 `launchApp/route`
  导航＋`m.place ?locale=zh_CN` 菜单，不用 `map.naver.com/p/entry`；餐厅分组以 Naver 业态类别为准。
- **手册卡片必须带图和中英说明**（2026-07-11）：新增/替换卡片时图片和描述一并补齐，不必询问；沙盒抓不到图走 CI，
  仍拿不到才向用户要。**照片要店＋食物，不要菜单照**（2026-09-19）。做法见 `skills/media-files.md`。

## 双语页面
- 首次打开读 `navigator.language`（`zh` 开头显示中文，否则英文）；手动切换后全站共用 localStorage key `siteLangUser`，
  监听 `storage` 事件同步。做法正本 `skills/bilingual-pages.md`，参考实现 `japan-trip-2026.html` 的 `initLang()`。
- **外语行话一律本地化**（2026-07-12，扫到直接改）：中文侧译成中文（个室→包厢、おでん→关东煮），英文侧罗马字译成英文
  （karaage→fried chicken）。保留：店名/品牌原文、英文通用词（sushi、ramen、izakaya、kimchi 等）。

## 做事方式
1. **小事自己直接做**：读几个已知文件、改几处、跑检查、开 PR，都在主对话完成，不派 subagent。
   只有真的大量读取（预计十几个文件以上、或大批网页研究）才派，细则 `.claude/playbook/dispatch.md`。
2. **验证**：改完自己 read-back 抽查＋跑脚本。给人读的页面（手册、老板／同事页）改了读者可见内容，
   按 publish-pages 的小改／大改两条通道验收；其他产出不另派 verifier。
3. **失败两次就换路**：同一方法失败 2 次不准原样重试第 3 次。
4. **建东西必配自检；被用户抓到的错一律变成一条自检**（2026-08-01、2026-11-02）：能脚本判定写 `tools/check-*`，
   检测放 CI（零 Claude 用量）。总跑器 `python3 tools/check-all.py`；改 `expense-tracker.html` 要跑全部。
   走完的行程不再体检也不再补图，新手册要登记 `tools/lib/trips.py`。细则与各项坑见 `.claude/playbook/checks.md`。
5. 新页面／新手册建好要在 `home/index.html` 的 `HOME_DATA` 加一条（`check-home` 守）。

## 项目入口（改之前先读对应结构笔记；笔记里的历史档按需 grep，不通读）
- `home/` 总入口首页｜`xisui/` 洗髓 App｜`fortune.html` 运势｜`game-bot/` 安卓签到脚本
- 旅游手册：`seoul-trip/`（进行中，2027-01）及已走完的 `japan-trip-2026.html`、`usj-disney-restaurants.html`、
  `boss-dinner.html`、`penang-trip/`、`xiamen-trip/`、`singapore-trip/`、`sg-jkt-trip/`、`penang-clinic/` → `.claude/notes/travel-pages.md`
  （`usj-disney-restaurants-v2.html`、`inventory/` 是跳转页，勿删）
- `expense-tracker.html` 记账 PWA → `.claude/notes/expense-tracker.md`；`staff/` 同事版由生成脚本产出
- `boss/` 老板只读 App（数据走 butler-bot 的 `/boss` 接口，不住本仓库）→ `.claude/notes/boss-app.md`
- `fitness/` 减脂训练＋游泳 App → `.claude/notes/fitness.md`
- `trading/` IBKR 脚本与看板 → `.claude/notes/trading.md`
- 独立私有仓库（要改先 add_repo，直接推 main 不走 PR）：`jarixhew-bit/butler-bot`（Telegram 管家 bot）；
  `jarixhew-bit/ai-vault`（知识库，「存进 vault／查 vault」，任务收尾有值得长期记的信息就主动存一句，规则见该仓库 CLAUDE.md）

## 路由表（遇到左边情况再读右边，不预先读）
| 情况 | 读 |
|---|---|
| 真要派 subagent | `.claude/playbook/dispatch.md` |
| 拿不准算不算完成／该不该问用户 | `.claude/playbook/judgment.md` |
| 用户要新城市手册 | skill `new-city-trip` |
| 改页面 | skill `edit-html-page` |
| 加/改自检、某项为什么红 | `.claude/playbook/checks.md` |
| 选浏览器／爬网工具 | `.claude/playbook/diagnosis.md` |
| 改制度档或本档 | `.claude/playbook/maintenance.md` |
| 金额/日期、控范围、组织新档案等具体操作 | `skills/INDEX.md` |
