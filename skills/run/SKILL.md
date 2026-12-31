---
name: rail-run
description: Guide native Plan for a new requirement, save an approved plan, start authorized work or resume a specific task across sessions. 原生规划、获批开工、继续昨天批准的任务。Do not start development for status queries, casual questions or standalone tool requests.
---

# 从需求到交付

主 Agent 组织全程。先区分用户这次要什么，再读对应说明。只发现看板、询问进度或普通问答时，只读回答，不认领、不派发。单独评审、修复、初始化、提交或复盘按相应工具的授权独立处理。

- **新需求进入原生 Plan**。先读[规划](./references/plan.md)，只读澄清并准备评审稿。宿主决定模式和写入权限，不模拟用户批准。
- **用户确认**。只确认内容就在对话交付。允许保存时先读[保存和变更](./references/plan.md)，核对原文件后保存；只授权保存就停止。开发也获批且交接一致才进入执行。
- **开工或明确续做**。先读[执行与恢复](./references/run.md)，按原卡、授权与现场证据继续。不要重新规划或把「继续」当作解锁、换人或扩权。判断不了原委派结果就暂停，不重复发送。

从本 Skill 的真实目录向上两级得到插件根目录 `RAIL_ROOT`。脚本从业务项目根运行。缺少阶段说明时指出缺口，仅提供只读建议。
