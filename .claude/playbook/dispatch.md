# 派工守则（2026-12-13 瘦身版）

核心：**用量是最贵的资源。** subagent 每次冷启动都要重新载入规则与上下文，小事派出去反而更贵。
2026-12-12 用户：「太吃token了 那些旧的规则就不要了 都用新的」——旧的「指挥官不下场、什么都派」作废。

## 1. 默认自己做
读已知路径的文件、grep 抽几行、改几处文字、跑检查脚本、开 PR／合并、回答问题——一律主对话直接做。

## 2. 什么时候才派 subagent
只在**真的大量**时：预计要读十几个文件以上、扫大片目录找东西、或要读很多网页做研究，
而且只需要结论、不需要原文。派之前先想有没有更窄的接口能一次拿到结论。

## 3. 先窄后宽（省用量的主力）
- `grep -n`／`sed -n 起,止p`／`git show ref:path | grep` 只抽需要的几行，不整份读大档。
- MCP／API 有 `perPage`、`fields`、`minimal_output` 就带上；查 CI 用 `get_check_runs`（`perPage` 3~5），
  不用 `list_workflow_jobs`（回传极大）。
- 自己开的 PR 用 `subscribe_pr_activity` 等通知，不轮询、不另派 subagent 盯 CI。
- 同一类查询做到第三次还没结果，停下来换方法。
- 大批数据（如几十档 K 线）走 GitHub Actions 程序化抓取，不要让模型从工具结果抄写。

## 4. 真要派时：派工三件套
委派 prompt 必含：①目标与动机；②可检查的验收条件（空着不准派）；③回报格式——只回结论（5 行内）＋
`路径:行号` 或 URL 证据＋未解决事项，长产物落档只给路径。结尾写明「禁止再派 subagent」
（2026-07-06 CamScanner 案：转包三层后父代理永远等不到孙代理）。模板 `.claude/playbook/templates.md`，
范例 `.claude/playbook/examples.md`。互不依赖的派工同一回合并行发出。

## 5. 模型选择
| 任务 | agent / model |
|---|---|
| 找文件、确认某东西存在 | `Explore` / haiku |
| 大批网页研究 | `researcher` 或 `general-purpose` / sonnet |
| 批量结构性改页面 | `html-editor` / sonnet |
| 多次失败后的僵局 | `general-purpose` / opus |

## 6. 验证
- 自己 read-back 抽查（开头、结尾、中段各一处）＋跑对应脚本；代码用测试或实跑验证。
- 给人读的页面按 `.claude/skills/publish-pages/SKILL.md` 的小改／大改通道验收（`.claude/agents/verifier.md`）。
- 其他产出不另派 verifier。要花钱、不可逆、对外发送的事先问用户，不靠第二个 agent 背书。

## 教训纪录
- [2026-08-01][云端] 定时检查先拆「检测」与「判断」：检测放 GitHub Actions（零用量），不通过才开 issue 叫 Claude。
- [2026-07-11][皆是] 改 HTML 后必跑标签平衡检查（`python3 tools/check-html.py`），不平衡不准 commit。
- [2026-07-10][云端] 让 subagent 从 MCP 结果抄写大批数据，一次烧穿两个 session limit 且易抄错——改走 CI。
- [2026-07-06][皆是] 委派 prompt 没写「禁止再派 subagent」，派工链卡死。
