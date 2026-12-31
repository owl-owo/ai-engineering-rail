"""把 Markdown 看板解析成按卡号索引的任务卡，供工作流共享。

【流程位置】
保存后核对交接、执行前选卡、失败后定位原卡，都需要识别同一份 BOARD.md。
check_plan.py 和 check_tasks.py 调用 parse_board 读取任务。
failure_limit.py 复用卡头规则和可见行处理，在熔断时定位需要移动的卡片。

【输入与处理】
调用方传入看板全文。visible_lines 隐去 HTML 注释并保留行号，
避免模板或注释中的示例卡被当成真实任务。
parse_board 按 Todo、In Progress、Blocked、Done 四列识别卡片，
提取编号、执行方式、执行者、修改范围、依赖、验收用例和最近一次失败事件。
遇到重复卡号或无效的活动卡字段时抛出 ValueError。

【输出与边界】
返回卡号到 Card 的映射。这里没有独立命令入口，不读写磁盘。
解析到依赖只说明看板写了什么。是否能开工由 check_tasks.py 判断，
派发上下文与任务状态由主 Agent 管理。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import PurePosixPath

CARD = re.compile(r"^-\s+\*\*\x60([A-Z][A-Z0-9_-]*)\x60")
META = re.compile(r"\x60\[([^\]]+)\]\x60")
ACTIVE = {"todo", "in progress"}


@dataclass(frozen=True)
class Card:
    name: str
    section: str
    route: str
    scopes: tuple[PurePosixPath, ...]
    depends: tuple[str, ...]
    executor: str = "main"
    last_event: str | None = None
    cases: tuple[str, ...] = ()


def visible_lines(text: str) -> list[str]:
    """Mask template comments without changing line indices."""
    return re.sub(
        r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m[0].count("\n"), text, flags=re.S
    ).splitlines()


def parse_board(text: str) -> dict[str, Card]:
    section = ""
    cards: dict[str, Card] = {}
    current = ""
    for line in visible_lines(text):
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip().lower()
            current = ""
        if current and (ref := re.fullmatch(r"- 验收用例[:：]\s*(.*)", line)):
            if not ref[1] or cards[current].cases:
                raise ValueError(f"{current}: invalid case references")
            ids = tuple(re.split(r"[,，、\s]+", ref[1]))
            cards[current] = replace(cards[current], cases=ids)
        if current and (failure := re.fullmatch(r"- 失败记录[:：]\s*(.*)", line)):
            event = failure[1]
            if (
                not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", event)
                or cards[current].last_event is not None
            ):
                raise ValueError(f"{current}: invalid failure reference")
            cards[current] = replace(cards[current], last_event=event)
        match = CARD.match(line)
        if not match or section not in ACTIVE | {"done", "blocked"}:
            continue
        name = current = match[1]
        if name in cards:
            raise ValueError(f"{name}: duplicate ID ({cards[name].section}, {section})")
        fields: dict[str, str] = {}
        meta = META.search(line)
        if meta:
            for part in meta[1].split("|"):
                key, _, value = part.partition(":")
                key = key.strip()
                if section in ACTIVE and key in fields:
                    raise ValueError(f"{name}: duplicate {key}")
                fields[key] = value.strip()
        route = fields.get("route", "single")
        executor = fields.get("executor", "main")
        scopes = tuple(
            PurePosixPath(s.strip().replace("\\", "/"))
            for s in fields.get("scope", "").split(",")
            if s.strip() and s.strip() != "none"
        )
        deps = tuple(
            s.strip()
            for s in fields.get("depends", "").split(",")
            if s.strip() and s.strip() != "none"
        )
        if section in ACTIVE:
            if executor not in {"main", "native", "owl-delegate"}:
                raise ValueError(f"{name}: invalid executor {executor!r}")
            if route not in {"single", "research+single", "parallel"}:
                raise ValueError(f"{name}: invalid route")
            if not scopes or any(
                s.is_absolute() or ".." in s.parts or ":" in str(s) for s in scopes
            ):
                raise ValueError(f"{name}: invalid scope")
            if fields.get("tier", "medium") not in {"low", "medium", "high"}:
                raise ValueError(f"{name}: invalid tier")
        cards[name] = Card(name, section, route, scopes, deps, executor)
    return cards
