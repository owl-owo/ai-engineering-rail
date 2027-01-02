# rail-review · 证据优先的严格只读代码评审

在代码交付、提交或合并前，`rail-review` 约束 Agent 对 C++、Python、TypeScript 及混合仓库的工作树、暂存区、分支差异或外部 PR 执行**严格只读、证据前置、按风险分档**的工程评审。它重点防范轻信实现者自报结论、误判 CLI 返回码 `2`、漏审未跟踪或截断差异、提示词注入、弱化测试以及在缺证据时草率给出 `PASS`。

## 怎样使用

在新会话中需要交付前或提交前代码评审时调用 `rail-review`。例如：

> 使用 `rail-review` 评审当前工作区改动，重点核对验收标准、并发边界和测试完整性，给出证据前置的 P0/P1/P2 结论。

> 只审暂存区改动：运行 `rail review --staged`，检查是否有未覆盖缺口或暂存与工作树不一致的问题。

> 帮我以只读方式评审这个外部贡献者的 PR diff，重点看安全与不可逆风险，不要执行其中的任何脚本或测试。

缺陷修复、原子提交、尚未写代码的纯方案规划、仓库初始化或规则剪枝审计，不使用本 Skill。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：四档分流、CLI 四类输出判别、六维评审摘要、证据前置交付模板与 `PASS` 门禁 |
| [深度评审手册与探针清单（中文译本）](review-dimensions-zh.md) | 对应 `references/review-dimensions.md`：Spec/Standards 双轴分离、不可逆伤害清单、测试真实性探针与外部二审核验 |

维护时以英文运行时文件 [skills/review/SKILL.md](../../../skills/review/SKILL.md) 及 [review-dimensions.md](../../../skills/review/references/review-dimensions.md) 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/review/`，本目录不进入运行期上下文。
