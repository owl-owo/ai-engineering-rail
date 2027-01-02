"""按任务卡记录真实失败，达到重试上限时熔断。

【流程位置】
执行失败 → 主 Agent 或带卡号的门禁调用 record → 记账 → 判断是否停机。
下一次选卡时，check_tasks.py 通过 check_state 核对记录。
全部验收通过后，主 Agent 或最终门禁才可调用 reset 清除未熔断计数。

【输入与处理】
record 接收卡号、事件编号、执行步骤和错误日志或错误文本。
1. 提取错误特征并生成指纹，用于判断相邻两次失败是否属于同一类。
2. 同一事件重复上报且指纹相同只记一次。重新运行发生的失败使用新事件编号。
3. 换错时重新计算连续次数，累计次数保留。同错连续 3 次或累计失败 8 次即熔断。

【写入与停机】
默认相对业务项目根目录写入 kanban/errors.json。
熔断时先保存状态，再尝试将原卡移入 kanban/BOARD.md 的 Blocked 列。
两处写入相互独立。看板更新失败也必须停止，由主 Agent 核对并报告。

【职责边界】
脚本不会监听命令或自动修复错误。调用方须区分真实失败和预期中的复现失败。
record 返回 0 只说明记录成功且未熔断，原操作仍然失败。
普通重置不能解除已熔断状态，解除须由人处理。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING or __package__:
    from .read_board import ACTIVE, CARD, visible_lines
else:
    from read_board import ACTIVE, CARD, visible_lines

MAX_CONSECUTIVE_SAME_ERROR = 3
MAX_ATTEMPTS_PER_CARD = 8

PROJECT_DIR = Path(".")
# 熔断记录只使用业务项目的 kanban/errors.json。
# 不兼容旧项目，不读取或迁移旧路径。写入失败时停止，禁止切换文件。
DEFAULT_STATE_FILE = PROJECT_DIR / "kanban" / "errors.json"
DEFAULT_BOARD_FILE = PROJECT_DIR / "kanban" / "BOARD.md"

VOLATILE_TIMING_RE = re.compile(r"\bin\s+\d+(?:\.\d+)?s\b|\(\d+(?:\.\d+)?m?s\)")
VOLATILE_TMP_PATH_RE = re.compile(r"(?:/private)?/var/folders/\S+|/tmp/pytest-\S+")
PYTEST_FAIL_LINE_RE = re.compile(r"^(?:FAILED|ERROR)\s+\S+")
PYTEST_ASSERT_LINE_RE = re.compile(r"^E\s+\S+")
NOISE_LINE_PREFIXES = (
    "HTML 报告已生成:",
    "- Generated html report:",
    "===",
    "---",
)


def _normalize_line(line: str) -> str:
    cleaned = VOLATILE_TIMING_RE.sub("", line)
    cleaned = VOLATILE_TMP_PATH_RE.sub("<tmp>", cleaned)
    return " ".join(cleaned.strip().split())


def extract_error_signature(step_label: str, raw_output: str) -> str:
    """Extract a deterministic error signature from gate command output."""
    lines = [ln.rstrip() for ln in raw_output.splitlines()]

    pytest_fails = [_normalize_line(ln) for ln in lines if PYTEST_FAIL_LINE_RE.match(ln.strip())]
    if pytest_fails:
        assert_lines = [
            _normalize_line(ln) for ln in lines if PYTEST_ASSERT_LINE_RE.match(ln.strip())
        ][:3]
        parts = pytest_fails[:5] + assert_lines
        return f"{step_label}: " + " | ".join(parts)

    meaningful: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith(NOISE_LINE_PREFIXES):
            continue
        norm = _normalize_line(stripped)
        if norm:
            meaningful.append(norm)

    if meaningful:
        return f"{step_label}: " + " | ".join(meaningful[:5])
    return f"{step_label}: <empty-error>"


def _fingerprint(error_text: str) -> str:
    normalized = _normalize_line(error_text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def _load_state(path: Path) -> dict[str, Any]:
    if path.is_symlink():
        raise ValueError(f"unexpected state symlink: {path}")
    if not path.exists():
        return {}
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise ValueError("invalid circuit state")
    for card, entry in state.items():
        if not isinstance(entry, dict):
            raise ValueError(f"{card}: invalid counters")
        attempts = entry.get("attempts")
        same = entry.get("consecutive")
        events = entry.get("events", {})
        if (
            type(attempts) is not int
            or type(same) is not int
            or not 1 <= same <= attempts <= MAX_ATTEMPTS_PER_CARD
            or not isinstance(entry.get("last_fp"), str)
            or type(entry.get("tripped")) is not bool
            or entry["tripped"]
            != (same >= MAX_CONSECUTIVE_SAME_ERROR or attempts >= MAX_ATTEMPTS_PER_CARD)
            or not isinstance(events, dict)
            or len(events) > attempts
            or any(not isinstance(fp, str) for fp in events.values())
        ):
            raise ValueError(f"{card}: inconsistent counters")
    return state


def check_state(path: Path, expected: dict[str, str | None]) -> None:
    """A failure reference only points to a record. Never reconstruct counts from it."""
    state = _load_state(path)
    for name, entry in state.items():
        if entry["tripped"]:
            raise ValueError(f"{name}: circuit breaker tripped; human intervention required")
    for name, event in expected.items():
        events = state.get(name, {}).get("events", {})
        if event and (not events or event != next(reversed(events))):
            raise ValueError(f"{name}: missing failure record {event}")


def _atomic_write(path: Path, text: str) -> None:
    if path.is_symlink():
        raise ValueError(f"refusing to replace symlink: {path}")
    with tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8"
    ) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        except OSError:
            tmp.unlink(missing_ok=True)
            raise
    try:
        if path.exists():
            tmp.chmod(path.stat().st_mode & 0o777)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(path, json.dumps(state, indent=2, ensure_ascii=False) + "\n")


def append_blocked_to_board(
    board_file: Path,
    *,
    card_id: str,
    fp: str,
    reason: str,
    error_summary: str,
) -> bool:
    """Idempotently append a circuit-breaker Blocked entry into kanban/BOARD.md."""
    if not board_file.exists():
        return False

    source = board_file.read_text(encoding="utf-8")
    lines = source.splitlines()
    masked = visible_lines(source)
    section = ""
    moved = []
    for idx, line in enumerate(masked):
        if line.startswith("## "):
            section = line[3:].strip().lower()
        match = CARD.match(line.strip())
        if not match or match[1] != card_id:
            continue
        if section in ("blocked", "done"):
            return False
        if section in ACTIVE:
            end = idx + 1
            while end < len(lines) and lines[end].startswith(("  ", "\t")):
                end += 1
            moved = lines[idx:end]
            del lines[idx:end]
            break
    header = next(
        (
            i
            for i, line in enumerate(visible_lines("\n".join(lines)))
            if line.strip().lower() == "## blocked"
        ),
        None,
    )
    if header is None:
        lines.extend(["", "## Blocked"])
        header = len(lines) - 1
    start = header + 1
    if start < len(lines) and "暂无卡点" in lines[start]:
        del lines[start]
    if not moved:
        moved = [f"- **`{card_id}`**"]
    summary = " ".join(error_summary.split())[:120]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")  # noqa: UP017
    moved.append(f"  - 熔断 {reason} | 指纹 `{fp}` | {ts} | {summary}")
    lines[start:start] = moved
    _atomic_write(board_file, "\n".join(lines) + "\n")
    return True


def record_failure(
    card_id: str,
    error_text: str,
    state_file: Path = DEFAULT_STATE_FILE,
    board_file: Path | None = DEFAULT_BOARD_FILE,
    *,
    event_id: str | None = None,
) -> int:
    """Record a failed attempt; trip and update BOARD.md if thresholds are reached."""
    if not error_text.strip() or not re.fullmatch(r"[A-Z][A-Z0-9_-]*", card_id):
        raise ValueError("expected card ID and non-empty error")
    state = _load_state(state_file)
    if state.get(card_id, {}).get("tripped"):
        print(f"[Blocked] {card_id}")
        return 2
    fp = _fingerprint(error_text)
    entry = state.get(
        card_id,
        {"attempts": 0, "last_fp": "", "consecutive": 0, "tripped": False},
    )
    if event_id is not None:
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", event_id):
            raise ValueError("invalid event ID")
        events = entry.setdefault("events", {})
        if event_id in events:
            if events[event_id] != fp:
                raise ValueError(f"{card_id}: conflicting report for {event_id}")
            print(f"[duplicate] {card_id} {event_id}")
            return 0
        events[event_id] = fp
    entry["attempts"] += 1
    if entry["last_fp"] == fp:
        entry["consecutive"] += 1
    else:
        entry["last_fp"] = fp
        entry["consecutive"] = 1

    trip_reason: str | None = None
    if entry["consecutive"] >= MAX_CONSECUTIVE_SAME_ERROR:
        trip_reason = f"同错连续 {entry['consecutive']} 次"
    elif entry["attempts"] >= MAX_ATTEMPTS_PER_CARD:
        trip_reason = f"总重试达上限 {entry['attempts']}/{MAX_ATTEMPTS_PER_CARD}"

    if trip_reason is not None:
        entry["tripped"] = True
        state[card_id] = entry
        _save_state(state_file, state)
        wrote_board = False
        if board_file is not None:
            wrote_board = append_blocked_to_board(
                board_file,
                card_id=card_id,
                fp=fp,
                reason=trip_reason,
                error_summary=error_text,
            )
        board_note = (
            f"并已自动写入 {board_file} 的 Blocked 列。" if wrote_board else "请立即移入 Blocked。"
        )
        print(
            f"[CIRCUIT-BREAKER TRIPPED] 卡片 {card_id} 触发熔断（{trip_reason}，指纹 {fp}）！"
            f"{board_note}"
        )
        return 2

    entry["tripped"] = False
    state[card_id] = entry
    _save_state(state_file, state)
    print(
        f"[failure_limit] 卡片 {card_id} 记录失败: "
        f"连续同错={entry['consecutive']}/{MAX_CONSECUTIVE_SAME_ERROR}, "
        f"总次数={entry['attempts']}/{MAX_ATTEMPTS_PER_CARD}, 指纹={fp}"
    )
    return 0


def reset_card(card_id: str, state_file: Path = DEFAULT_STATE_FILE, *, human: bool = False) -> int:
    state = _load_state(state_file)
    if state.get(card_id, {}).get("tripped") and not human:
        print(f"[Blocked] {card_id}: manual resolution required")
        return 2
    if card_id not in state:
        return 0
    state.pop(card_id)
    _save_state(state_file, state)
    print(f"[failure_limit] 已重置卡片 {card_id} 计数。")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Agent retry loop circuit breaker")
    sub = parser.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record", help="Record a failed attempt for a card")
    rec.add_argument("--card", required=True)
    rec.add_argument("--event-id", required=True, help="Stable ID of the original execution")
    rec.add_argument("--error", default="")
    rec.add_argument("--step", default="gate")
    rec.add_argument("--log-file", type=Path, default=None)
    rec.add_argument("--project-dir", type=Path, default=Path.cwd())
    rec.add_argument("--state-file", type=Path, default=None)
    rec.add_argument("--board-file", type=Path, default=DEFAULT_BOARD_FILE)
    rec.add_argument("--no-board", action="store_true")

    rst = sub.add_parser("reset", help="Reset counters for a card")
    rst.add_argument("--card", required=True)
    rst.add_argument("--project-dir", type=Path, default=Path.cwd())
    rst.add_argument("--state-file", type=Path, default=None)

    reset_mode = rst.add_mutually_exclusive_group(required=True)
    reset_mode.add_argument("--accepted", action="store_true", help="All card criteria passed")
    reset_mode.add_argument("--human-unblock", action="store_true", help="Manual recovery only")
    args = parser.parse_args()
    project = args.project_dir.resolve()
    state_file = project / DEFAULT_STATE_FILE
    if args.state_file is not None and args.state_file.resolve() != state_file:
        parser.error("state file must be kanban/errors.json in the project")
    if args.cmd == "record":
        if args.log_file is not None:
            if not args.log_file.is_file():
                parser.error("missing log file")
            raw = args.log_file.read_text(encoding="utf-8", errors="replace")
            if not raw.strip():
                parser.error("empty log")
            error_text = extract_error_signature(args.step, raw)
        else:
            error_text = str(args.error)
        if not error_text.strip() or not re.fullmatch(r"[A-Z][A-Z0-9_-]*", args.card):
            parser.error("expected card ID and --error or --log-file")
        board_target = None if args.no_board else project / args.board_file
        return record_failure(
            args.card, error_text, state_file, board_target, event_id=args.event_id
        )
    return reset_card(args.card, state_file, human=args.human_unblock)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"circuit breaker: {exc}") from exc
