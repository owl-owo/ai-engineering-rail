#!/usr/bin/env bash
# 按顺序验收 owl-rail 仓库本身。
#
# 【流程位置】
# 维护者或 CI 调用 → 切换到插件根目录 → 逐项执行检查 → 汇总退出状态。
# 业务项目使用 rail check 调用语言包，插件发布由独立工作流触发。
#
# 【执行顺序】
# Ruff 代码检查 → 格式检查 → mypy → check_plugin.py → check_test_edits.py → pytest。
# 每步临时保存日志，第一项失败即停止，未执行的后续步骤不能算通过。
#
# 【输入与副作用】
# 默认不写任务计数。指定 --card 或 CARD_ID 时，失败日志交给 failure_limit.py
# 按原卡记录一次。仅当其他验收条件都已满足时，才可用 --card ID --final
# 在六步全部成功后重置未熔断计数。脚本不会把任务自动移入 Done。

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$PROJECT_DIR"

CARD_ID="${CARD_ID:-}"
FINAL=0
if [[ "${1:-}" == "--card" && -n "${2:-}" ]]; then
  CARD_ID="$2"
  shift 2
  if [[ "${1:-}" == "--final" ]]; then
    FINAL=1
    shift
  fi
fi
if [[ $# -ne 0 ]]; then
  echo 'usage: check_all.sh [--card ID [--final]]' >&2
  exit 1
fi

run_step() {
  local label="$1"
  shift
  echo "==> ${label}"
  local tmp_out
  tmp_out="$(mktemp "${TMPDIR:-/tmp}/rail-gate.XXXXXXXX")"
  set +e
  "$@" 2>&1 | tee "$tmp_out"
  local rc="${PIPESTATUS[0]}"
  set -e
  if [[ "$rc" -ne 0 ]]; then
    if [[ -n "$CARD_ID" ]]; then
      set +e
      local event="gate-${tmp_out##*/}"
      echo "Failure event: $event"
      uv run python scripts/workflow/failure_limit.py record --card "$CARD_ID" --event-id "$event" \
        --step "$label" --log-file "$tmp_out"
      local cb_rc=$?
      set -e
      rm -f "$tmp_out"
      if [[ "$cb_rc" -ne 0 ]]; then
        exit "$cb_rc"
      fi
    else
      rm -f "$tmp_out"
    fi
    exit "$rc"
  fi
  rm -f "$tmp_out"
}

run_step "[1/6] ruff lint" uv run ruff check scripts language-packs tests evals/provider.py evals/runner.py evals/cases
run_step "[2/6] ruff format check" uv run ruff format --check scripts language-packs tests evals/provider.py evals/runner.py evals/cases
run_step "[3/6] mypy strict type check" uv run mypy
run_step "[4/6] plugin structure & hooks E2E validator" uv run python scripts/checks/check_plugin.py
run_step "[5/6] guard existing tests against tampering" uv run python scripts/checks/check_test_edits.py
# The CI baseline belongs to this checkout, not the temporary Git repos in pytest.
unset RAIL_GUARD_BASE RAIL_TEST_MIGRATION
run_step "[6/6] pytest" uv run python -m pytest tests/cases

if [[ "$FINAL" -eq 1 ]]; then
  uv run python scripts/workflow/failure_limit.py reset --card "$CARD_ID" --accepted
fi

echo "ALL GATES PASSED."
