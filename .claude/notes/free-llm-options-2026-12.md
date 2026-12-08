# 免费大脑选项研究笔记（2026-12-08）

目的：butler-bot 的 AI 把中文写成「提醜我跟老東娲名取韩国签证打即」（字被换成形近生僻字）。
问：还有哪些免费大脑可接？是否只要给 Workers AI 换个更会中文的模型？

## 结论（5 行）
1. **最省事：只改 `WORKERS_AI_MODEL` 一行**，换成 `@cf/google/gemma-4-26b-a4b-it`（官方目录标 vision＋function calling；约 18 neurons/次，免费 10,000/天够 ~370-560 次）。次选 `@cf/qwen/qwen3.8-27b`（Qwen 中文最强、也能看图，但约 105 neurons/次，一天仅 ~70-95 次）。
2. **两个模型默认都开「思考模式」**，必须在请求里关掉（`chat_template_kwargs.enable_thinking=false`），否则输出 token 暴增，免费额度一天只够 ~20 次（官方 schema 写明默认 true）。
3. **回应格式不同**：现用 Llama 4 Scout 回 `{response: "..."}`；Gemma 4 / Qwen3.8 / GLM 回 OpenAI 风格 `choices[0].message.content`。只改 toml 一行可能让解析失效，需查 butler-bot 代码（私有仓库，本次未读）。
4. 推测（非官方原文）：现用 Llama 4 Scout 官方支持语言不含中文（12 种：阿/英/法/德/印地/印尼/意/葡/西/他加禄/泰/越），与「形近生僻字」症状吻合，Workers AI 这一环很可能就是肇事者；以考试结果为准。
5. 其它免费来源（Gemini、Groq、OVH 等）都能当备援，但额度/条款有「官方没写数字」或「第三方互相矛盾」之处，见表。**没有一家是不用动手就能接的**，Workers AI 换模型是唯一零注册方案。

## 证据读取说明（重要）
本沙盒出网白名单很窄：**以下域名读不到原文（DNS/403）**：developers.cloudflare.com、ai.google.dev、openrouter.ai、console.groq.com、cerebras.ai、siliconflow、bigmodel.cn、docs.z.ai、alibabacloud.com、api-docs.deepseek.com、platform.moonshot.*、together.ai、docs.github.com、huggingface.co、docs.mistral.ai。
- **A 部分（Workers AI）是官方原文**：读的是 Cloudflare 官方文档仓库原始档（`raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/...`，即 developers.cloudflare.com 页面的源码与模型目录 JSON），非搜索摘要。
- **B、C 部分是 WebSearch 摘要＋第三方聚合站**（含 open-free-llm-api/awesome-freellm-apis 于 2026-12-07 更新的 README；该站为自动抓取的聚合，带推广性质，模型名有我无法核实的）。凡标「官方」处，指搜索结果里引到官方页面的内容，我没能读原文；数字请上官方页面复核。
- 旧版 `cheahjs/free-llm-api-resources` 的原仓库读不到（404），其 fork `lloydchang/...` 是 2024 年旧快照，已弃用不引。

## A. Cloudflare Workers AI（官方原文）
- 免费额度：10,000 neurons/天，UTC 00:00 重置；超出需 Workers Paid（$0.011/千 neurons）。超额后调用直接报错。
  来源：https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform/pricing.mdx （对应 https://developers.cloudflare.com/workers-ai/platform/pricing/）。「10,000/天」的说法**现在仍对**。
- 文本生成限速：300 请求/分钟（免费可用模型）。来源：…/docs/workers-ai/platform/limits.mdx（同上仓库）。
- **官方写明「需要付费」不能用于免费方案的模型**：kimi-k2.6、kimi-k2.7-code、glm-5.2、glm-5.3、glm-5.3-flash、deepseek-v4-flash-0731、deepseek-v4.1-flash-1017、deepseek-v4-pro-0813、inkling-2-small。
- **已下架（2026-05-30 官方公告）**：gemma-3-12b-it、llama-3.1-8b、llama-3-8b、mistral-7b 等；定价表里仍残留这些行，别被骗。来源：…/src/content/release-notes/workers-ai.yaml。
- `qwen3-30b-a3b-fp8` 的模型档标注 planned_deprecation_date 2026-11-20（已过期，别选它）。

### 候选模型（单价来自官方定价表；次数为我的推算）
推算假设（**我的假设，非官方**）：文字请求 输入 1500 token＋输出 150 token（JSON）；带图请求输入 2500＋输出 150；关闭思考。bot 实际 prompt 长度请用真实日志校正。

| 模型 | neurons/百万 token（入/出） | 看图 | 估算 neurons/次 | 免费一天≈次数（文字/带图） | 备注 |
|---|---|---|---|---|---|
| @cf/meta/llama-4-scout-17b-16e-instruct（现用） | 24545 / 77273 | 是 | 48 | 207 / 137 | 官方支持语言不含中文（见证据 E1） |
| **@cf/google/gemma-4-26b-a4b-it** | 9091 / 27273 | 是（官方标 vision） | 18 | 564 / 373 | 256K 上下文，function calling，思考默认开；Gemma 4 卡片称 140+ 语言预训练、35+ 语言开箱即用 |
| **@cf/qwen/qwen3.8-27b** | 40909 / 290909 | 是 | 105 | 95 / 69 | 2026-08-17 上线；思考默认开（reasoning_effort 默认 xhigh）；开思考时约 500/次→一天 ~20 次 |
| @cf/zai-org/glm-4.7-flash | 5500 / 36400 | **否** | 14 | 729 / — | 智谱出品，中文应不差；不能看图，只能做文字备援 |
| @cf/openai/gpt-oss-120b | 31818 / 68182 | 否 | 58 | 173 | 英文强，中文非其卖点（推测） |
| @cf/mistralai/mistral-small-3.1-24b-instruct | 31876 / 50488 | 官方描述含 vision，但目录无 vision 标记 | 55 | 181 | 中文非强项（推测） |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | 26668 / 204805 | 否 | 71 | 141 | 同属 Llama，中文非官方支持 |

- JSON 输出：官方 JSON Mode 文档列出的支持模型只有 llama-3.3-70b、llama-3.1-8b、deepseek-r1-distill-qwen-32b 等旧名单（文档未随新模型更新）；但 gemma-4、qwen3.8、glm-4.7-flash、gpt-oss、llama-4-scout 的模型 schema 都含 `response_format`/`json_schema` 字段。官方也注明「不保证一定符合 schema，可能返回 `JSON Mode couldn't be met` 错误」，需处理。
- **思考模式**：qwen3.8-27b、gemma-4、glm-4.7-flash 的 schema 里 `chat_template_kwargs.enable_thinking` 默认 `true`。→ 要关。
- **回应格式**：Llama 4 Scout 输出 `{response, usage, tool_calls}`；gemma-4 / qwen3.8 / glm-4.7-flash 输出 OpenAI 格式 `{id, object, choices[], usage}`（来源：各模型 JSON 的 schema.output，…/src/content/workers-ai-models/<model>.json）。
- 中文质量依据（间接）：SuperCLUE（中文大模型测评）2026-09 Agent 榜：Qwen3.8-27B 排名在 Gemma-4-31B 之前，Gemma-4-26B-A4B 第 7，GLM-4.7-Flash 第 8（经搜索摘要转述，未读榜单原页；这是「Agent」榜，不是纯中文写作榜）。https://www.superclueai.com/ 。**没有找到 Gemma 4 26B 中文专项分数**（模型卡 MMMLU 表头未能确认）。

## B. Gemini 免费档（搜索摘要，官方页读不到）
- **官方没有公布固定数字**：rate-limits 页写「限额因模型而异，到 AI Studio 看你项目的实际额度」，不保证数值。（https://ai.google.dev/gemini-api/docs/rate-limits ，来源为搜索摘要）
- 第三方数字互相矛盾，**两说并陈**：
  - 说法一：Gemini 3.8 Flash 免费档 5 RPM、250K TPM、**20 RPD**；Flash-Lite 约 15 RPM、500 RPD（activepieces / aifreeapi 等，读数日期 2026-09-02、10-21）。https://www.aifreeapi.com/en/posts/gemini-api-rate-limits-per-tier
  - 说法二：旧文章/部分站写 Flash 250~500 RPD、3 Flash Preview「1000 次/天」；聚合站 freellm.net 写 Gemini「500 RPD」。（https://github.com/open-free-llm-api/awesome-freellm-apis ）
  - 另有单一来源称 2025-12 免费额度被砍 50~92%，我无法证实。
  - 我的推论：bot 每天几十次，选 **Flash-Lite 类**才稳；若用 Flash 且真是 20 RPD 则不够当主力。
- **免费档数据会用于训练**：搜索摘要引 Gemini API Additional Terms：使用 Unpaid Services（含 AI Studio 与未付费配额）时，Google 会用你提交的内容与回复来「提供、改进和开发 Google 产品与服务」，并要求勿提交敏感/机密/个人信息；Paid Services 不用于此。最新版本日期 2026-03-23。（https://ai.google.dev/gemini-api/terms ，摘要）。→ 手册里的护照/签证/行程截图走免费档有隐私代价（我的推论）。
- **柬埔寨可用**：官方「Available regions」列表在 Cabo Verde 与 Cameroon 之间列有 Cambodia（搜索摘要引官方页）。https://ai.google.dev/gemini-api/docs/available-regions
- 免费模型范围：多数来源说 Flash/Flash-Lite 免费、Pro 类付费；官方原表未读到。
- OpenAI 兼容：是（聚合站标注 Gemini 有 OpenAI Chat Completions 兼容端点）。支持看图：是。注册：Google 账号，无需信用卡。

## C. 其它免费 API（均为搜索摘要＋聚合站；没有读到官方原文）

| 候选 | 免费额度 | OpenAI 兼容 | 看图 | 注册门槛 | 中文质量依据 |
|---|---|---|---|---|---|
| OpenRouter `:free` | 20 次/分；每天 50 次（累计充值<$10）／1000 次（充值≥$10 后）；失败也计次，UTC 零点重置（OpenRouter 官方 limits 页＋Zendesk，经摘要） | 是 | 有些模型有（如 Nemotron 3.5 Super VL，摘要推测）；`openrouter/free` 路由接受图片 | 邮箱，免信用卡；但要日 1000 次得先买 $10 | 免费清单以英文向 Nemotron、实验性隐形模型为主，**没有查到中文好的 :free 模型**；热门免费模型高峰会被上游限流 |
| Groq | 官方「sample」限额：gpt-oss-120b 与 qwen/qwen3.8-27b 均 30 RPM、1K RPD、8K TPM、**200K TPD**（console.groq.com/docs/rate-limits 经摘要）；有单一来源称 2026-12-14 起降到每模型 100 RPD，未证实 | 是 | Llama 4 Scout 有图像输入（预览，不宜生产） | 邮箱，免信用卡 | Qwen3.8-27B 上 Groq 是亮点（Qwen 中文强，见 A 的 SuperCLUE）；8K TPM 对带长 prompt 的请求偏紧（推论：1500 token prompt≈每分钟 5 次） |
| Cerebras | **2026-07-21 起取消免卡免费档**；现需绑卡，一次性 $5 额度（来源称 30 天过期）；Free Trial 只有部分模型、约 5 RPM（摘要，来源间日期互相矛盾） | 是 | 未查到 | **要信用卡** | — |
| SiliconFlow（硅基流动） | 国际站 siliconflow.com：来源称只有约 $1 起始额度、无 $0 模型；$0 模型在中国站 siliconflow.cn，需中国手机号/实名（聚合站互相矛盾，未读官方页） | 是 | 部分 | 中国站要中国手机号；国际站手机验证细节不明 | 平台上有 Qwen/GLM/DeepSeek，但免费部分多为小模型（Hunyuan-MT-7B 等）|
| 智谱 Z.ai / bigmodel | GLM-4.7-Flash、GLM-4.5-Flash、GLM-4.6V-Flash 免费；**官方不公开 RPM/日上限**，聚合站称「并发 1」「约 1000 次/天」（互相不一致）；限额登录控制台才看得到 | 是（/api/paas/v4） | GLM-4.6V-Flash 有视觉 | 聚合站说免信用卡；中国站 bigmodel.cn 可能要中国手机号（摘要互相不一致）；国际站 z.ai 注册细节未证实 | 智谱本家模型，中文质量应不差（推测）；SuperCLUE Agent 榜 GLM-4.7-Flash 第 8 |
| 阿里云 Model Studio 国际站（新加坡） | 新用户每个模型约 100 万 token，部分 qwen3.6/3.7 为 500 万；开通后 **90 天**有效（2025-09-08 起）；个别模型已不发额度；重复注册不再给（官方帮助页 new-free-quota，经摘要） | 是（OpenAI 兼容模式，base_url 待官方页确认） | Qwen-VL 系有 | 阿里云国际账号，通常要手机验证＋可能要绑付款方式（未查证） | Qwen 本家，Qwen3.8-Max 在 SuperCLUE 中文综合榜 2026-07/10 第一（36Kr、llmlearner 转述）；**属试用额度，90 天后失效，不算长期免费** |
| DeepSeek | 官方价格页/FAQ 未公布免费额度；第三方称新户 500 万 token（≈$8，30 天），官方无证实；充值最低额说法不一（$2/$5） | 是 | 否（V4 文本为主，未查证） | 注册可能受限（有来源称曾暂停注册/充值） | 中文强（常识性判断，本次未查到具体评测引用）；**不算免费** |
| Moonshot / Kimi | 官方帮助页：用中国大陆手机号注册送 ¥15 代金券；另一页写「邮箱注册新用户」也有试用；二者矛盾；有来源称代金券不能用于 Kimi K3 | 是 | K2.5+ 有 | 不明（见左） | 中文强（常识性判断），一次性小额度，**不算长期免费** |
| Together AI | 官方账单页：**不提供免费试用**；首次需购买最低 $5 额度（另一页写首次 $15）；第三方 $1 额度说法与官方矛盾 | 是 | 有 | 要付费 | — → **不适合** |
| GitHub Models | 免费但「仅供原型」；官方页只写按 RPM/RPD/单次 token/并发限流；第三方数字：低档模型 15 RPM、150 RPD，高档 5 RPM、50 RPD，输入上限约 8,000 token | 是（Azure 推理 API） | 部分（如 GPT-4o 类） | GitHub 账号，免信用卡 | 模型多为英文向；8K 输入上限对带截图的长 prompt 不友好 |
| OVHcloud AI Endpoints | 匿名（无 key）每 IP 每模型 2 次/分；带 key 400 次/分（官方 docs 经摘要）；免费试用额度为一个月（官方营销页）；聚合站称上有 Qwen3.8-27B（262K）| 是 | Qwen3.8-27B 为视觉模型 | 匿名免注册；带 key 需 OVH Public Cloud 项目 | Qwen3.8-27B 同上 |
| NVIDIA NIM（build.nvidia.com） | 聚合站称 83 个免费模型、约 40 RPM；需手机验证 | 是 | 部分 | 手机验证（国际号码是否可用未证实） | 含 GLM-5.3-Flash 等（聚合站），未验证 |
| Mistral | 聚合站称免卡，**与你方实测 HTTP 402 矛盾**；聚合站另一页写「Free 账号约 $10 月度额度，按量计价」。此项不采信，已于 2026-11-27 移除 | 是 | 是 | — | — |
| Agnes（现用主力） | 聚合站：agnes-3.0-flash 动态约 30 RPM，256K，免卡 | 是 | 多模态 | — | 现状 |

## D. 逐项一句话结论
- **Workers AI gemma-4-26b-a4b-it：适合当 Workers AI 档的新默认**。便宜（~18 neurons/次）、能看图、零新注册；中文质量缺专项证据，需用考试验证。
- **Workers AI qwen3.8-27b：适合当 Workers AI 档的「中文优先」选项（仅文字/少量截图）**。Qwen 中文强；但 ~105 neurons/次，每天 ~70-95 次，必须关思考；若 bot 每天真的几十次且大多无图可行。
- **Workers AI glm-4.7-flash：适合当纯文字备援**（便宜、中文应好），不能看图。
- **Workers AI llama-4-scout（现用）：不适合**中文提醒内容（官方支持语言不含中文；推测是乱码元凶，待考试证实）。
- **Gemini（Flash-Lite 级）：适合当最终兜底**（柬埔寨可用、看图、OpenAI 兼容），但免费档数据会被训练、额度官方不公布且来源矛盾；护照/签证类截图别走它。
- **Groq（qwen3.8-27b / gpt-oss）：适合当文字备援**（免卡、30 RPM、1K RPD 为官方样例值），但 200K TPD、8K TPM 紧，且有「12-14 起降额」传闻未证实。
- **OpenRouter :free：不适合当主力**（无中文好的免费模型证据，且每天 50 次，充 $10 才 1000 次）；可作最后兜底。
- **OVHcloud Qwen3.8-27B：可当临时备援**（匿名 2 RPM 太低，需带 key）；额度细节未证实。
- **Cerebras、Together、DeepSeek、Moonshot、阿里国际站：不适合**（要卡／要付费／一次性试用额度／要中国号）。
- **SiliconFlow、智谱：不适合国际用户当稳定备援**（中国站可能要中国手机号，国际站免费价值不明），除非用户已有账号。
- **GitHub Models：不适合**（输入上限小、中文弱、仅原型）。

## 建议的做法排序（用户要动手越少越靠前）
1. **只改 Workers AI 模型（用户零操作）**：在 butler-bot 的 `wrangler.toml` 把 `WORKERS_AI_MODEL` 改成 `@cf/google/gemma-4-26b-a4b-it`，**同时**：(a) 请求体加 `chat_template_kwargs: {enable_thinking: false}`；(b) 解析回应兼容 `choices[0].message.content`（原 Llama 4 Scout 是 `.response`）；(c) 用考试题（含「15号早上9点提醒我跟老板娘拿韩国签证打印」）验证不再乱码。若 Gemma 4 中文仍不稳，换 `@cf/qwen/qwen3.8-27b`（同样两项改动，额度较紧，可对「无图」请求用它、「有图」请求用 Gemma 4）。
2. **在 Workers AI 档内做两级**（仍零注册）：中文纯文字走 `qwen3.8-27b` 或 `glm-4.7-flash`，带图走 `gemma-4-26b-a4b-it`；需要在代码里按是否有图选模型。
3. **加 Groq 当文字备援**（用户要做：用邮箱注册 https://console.groq.com/keys 拿 key，存成 Worker Secret；代码：OpenAI 兼容端点 `https://api.groq.com/openai/v1`，模型 `qwen/qwen3.8-27b`）。免卡。先确认当天控制台上的实际限额。
4. **保留 Gemini 作最终兜底**（已有 key）：改用 Flash-Lite 级模型以避开可能只有 20 RPD 的 Flash；敏感截图（证件）不走此档，或在 bot 里先判断。
5. 其它（OVH、OpenRouter 等）仅在上面都不够时再说；不建议为中文质量去接 SiliconFlow／智谱／DeepSeek／Kimi（门槛高或非长期免费）。

## 未解决 / 未查证
- Cloudflare 模型目录网页（developers.cloudflare.com/workers-ai/models/）本身读不到；我用文档仓库里的模型 JSON 与定价表代替，未必含最新刚上线、尚未合并的模型。
- 各模型中文**写字准确率**没有找到权威专项评测；只有 SuperCLUE Agent 榜的间接排名。真正的判断靠你正在跑的考试。
- Gemini 官方免费额度数字、Groq 12-14 降额传闻、OpenRouter 官方 50/1000 的确切字样、Z.ai/阿里国际站国际号码注册门槛：均未读到官方原文。
- 未读 butler-bot 代码（私有仓库未接入），所以「回应格式要改」是依据 Cloudflare schema 的推论，需要对照代码确认。

## 来源清单
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform/pricing.mdx
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/platform/limits.mdx
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/docs/workers-ai/features/json-mode.mdx
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/release-notes/workers-ai.yaml
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/workers-ai-models/{qwen3.8-27b,gemma-4-26b-a4b-it,glm-4.7-flash,llama-4-scout-17b-16e-instruct,gpt-oss-120b,mistral-small-3.1-24b-instruct,qwen3-30b-a3b-fp8}.json
- https://raw.githubusercontent.com/cloudflare/cloudflare-docs/production/src/content/changelog/workers-ai/2026-08-17-qwen-3.8-27b-workers-ai.mdx
- E1 Llama 4 Scout 支持语言：https://huggingface.co/RedHatAI/Llama-4-Scout-17B-16E-Instruct 、https://docs.oracle.com/iaas/Content/generative-ai/meta-llama-4-scout.htm （摘要）
- 聚合站：https://github.com/open-free-llm-api/awesome-freellm-apis （README 与 STATUS.md，2026-12-07）
- Gemini：https://ai.google.dev/gemini-api/docs/rate-limits 、https://ai.google.dev/gemini-api/docs/available-regions 、https://ai.google.dev/gemini-api/terms 、https://www.aifreeapi.com/en/posts/gemini-api-rate-limits-per-tier （均摘要）
- OpenRouter：https://openrouter.ai/docs/api/reference/limits 、https://www.truefoundry.com/blog/openrouter-rate-limits-your-free-tier-depends-on-what-youve-already-paid
- Groq：https://console.groq.com/docs/rate-limits 、https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide
- Cerebras：https://inference-docs.cerebras.ai/support/rate-limits 、https://www.cerebras.ai/blog/cerebras-inference-now-available-via-pay-per-token
- SiliconFlow：https://freellm.net/providers/siliconflow 、https://yangmao.ai/en/providers/siliconflow/
- Z.ai：https://free-llm.com/provider/z-ai 、https://www.developersdigest.tech/models/free-api/zai
- 阿里国际：https://www.alibabacloud.com/help/en/model-studio/new-free-quota
- DeepSeek：https://api-docs.deepseek.com/faq 、https://benchlm.ai/free-tier/deepseek
- Kimi：https://www.kimi.com/en/help/kimi-api/api-free-trial
- Together：https://docs.together.ai/docs/billing
- GitHub Models：https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models
- OVH：https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities
- 中文评测：https://www.superclueai.com/ 、https://llmlearner.com/rankings/superclue
