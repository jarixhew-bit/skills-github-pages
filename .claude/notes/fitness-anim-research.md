# 健身 App 示范动图：动作规格与关键帧审核（研究笔记）

建立：2026-11-03。规格正本：`tools/lib/fitness-anim-spec.json`（59 条，顺序＝渲染组合清单；与 `window.__fit.animCombos()` 逐一比对一致）。本档只记公开资料。

## 方法与限制（必读）

- **只用到 WebSearch**：本 session 的网络白名单不含 exrx.net、acefitness.org、pubmed.ncbi.nlm.nih.gov 等，WebFetch/curl 一律被拒（`ENOTFOUND` / proxy 403）。所以每条 `sources` 网址都是搜索结果里真实出现的网址，但**内容是搜索引擎摘要，不是我逐页读过的原文**。重要结论（肌肉分工、角度建议）以 2 个以上来源一致者为准；只有单一来源或只出现在转引里的数字，都在下文标「转引/未查证」。

- 若要更严谨：在 session 网络设定里放行 acefitness.org、exrx.net、pubmed.ncbi.nlm.nih.gov、nasm.org，再逐页核对。
  （2026-11-05 实测：acefitness.org、exrx.net 放行后仍回 403——站方挡机器人，别绕过、换来源；沙盒连不上的 PMC 全文与论文摘要改走 CI 抓取通道 `fetch-url.yml`：PMC 文章页直接读，摘要用 OpenAlex API（`api.openalex.org/works?filter=doi:…&select=abstract_inverted_index`）——PubMed 网页对 CI 回 cookie 墙，NCBI esearch／Europe PMC 当天回 500／503。）

- 例外：`deadbug` 的第三个 Hinge Health 网址是把搜索结果的 /fr/fr/、/gb/en/ 路径换成英区版本的推论路径，已在该条 note 注明。`incline` 的 doi 网址由搜索结果里的 doi 路径（10.3390/ijerph17197339）组成。

## 角度约定（审核时用的读法）

- ANIM 是侧视 2D，面向右（+x 向前，y 向下为正）。每个角是**该段的绝对方向**：0＝竖直向下、+90＝向前、180＝向上、-90＝向后。躯干 t：0＝直立、正＝前倾；t=90 俯卧头朝前、t=-90 仰卧头朝后。

- 我用 `node` 把 ANIM 那段原样执行（含 IK 解算 `H/Hn/fF`），算出每帧的关节点座标与「膝内角、髋角（躯干-大腿）、肘内角、肩-上臂夹角」，下文每个动作都附上。内角 180＝伸直。长度单位：躯干 34、大腿/小腿 24、上臂 18、前臂 17，约 1 单位≈1.5 cm（推论比例，供估距离用）。

- 2D 引擎把四肢全长投影在侧面平面，表达不了手臂/腿往两侧开合（外展）、转体与脊椎弯曲；这类动作在 JSON 标 `plane: frontal/mixed`，并在 `plane_detail` 写出 3D 该摆的关节角。

## 需要委派方决定的事

- `bridge2`（无哑铃）被三处共用：徒手臀推「背靠沙发」、健身房臀推机、热身「臀桥」（仰躺地上）。前两者上背要靠凳，后者肩膀贴地，一张图无法同时正确。建议：拆两个 key，或让 bridge2 画臀推（两处）并让热身改用另一张地板臀桥图。
- `squat` 同时是徒手深蹲（15–20 次）与热身（30 秒、不求深）；`bob` 同时是吐泡泡（10 次）与水里睁眼（5 秒）——reps 栏我把两种写法都放进去，委派方可改。
- `starfloat`：App 文字是「双手往前伸直」（俯漂），key 名是 star float（海星漂、手脚张开）。规格照 App 文字画俯漂。
- `wgs` 哪只手撑地：App 写「同侧手撑地，另一只手往天花板」；我印象中常见版本是前脚**异侧**的手撑地、前脚**同侧**的手往上转，但这个细节在本次搜索摘要里**没有查证到**，规格不替 App 改字。
- `yraise` 的 App 名称是「俯身 Y-T 字」，现有动画只有 Y；要不要做 Y、T 两段。
- `armcircle` 单张循环图只能示范一个方向（现为前→上→后）；App 要求前后各 15 秒。
- 规格多加了两个字段：`plane_detail`（frontal/mixed 的关节角）与 `note`（共用、来源注意事项），渲染器不用可忽略。


## 查证过程与来源（已搬到历史档，按需查）

原文引句、来源网址、run ID、逐条查证过程原样在 `.claude/notes/archive/fitness-anim-research-full.md`。**不必先读**；
改 App 文案、要核对某句的出处时，`grep -n` 关键词或 PMID 只读那一节。搬走的小节：

- 判定有错的关键帧（汇总）
- frontal / mixed 平面清单
- 逐个动作
