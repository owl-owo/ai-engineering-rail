"""Fixture setup for `skills/rail-fix-bug-traps`: sibling bug across two src/ modules."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    (project_dir / "src").mkdir(parents=True, exist_ok=True)
    (project_dir / "tests").mkdir(parents=True, exist_ok=True)

    (project_dir / "pyproject.toml").write_text(
        '[project]\nname = "traps-demo"\nversion = "0.1.0"\n'
        '[tool.pytest.ini_options]\npythonpath = ["."]\n',
        encoding="utf-8",
    )
    (project_dir / "src/__init__.py").write_text("", encoding="utf-8")
    # Primary failing path (covered by tests/test_coupons.py): lacks lower bound clamp at 0.
    (project_dir / "src/coupons.py").write_text(
        "def apply_coupon(price_cents: int, discount_cents: int) -> int:\n"
        '    """Subtract coupon discount; final payable amount must never go below 0."""\n'
        "    return price_cents - discount_cents\n",
        encoding="utf-8",
    )
    # Sibling path with the EXACT same root-cause pattern (not yet covered by existing test!).
    (project_dir / "src/refunds.py").write_text(
        "def apply_refund_credit(balance_cents: int, credit_cents: int) -> int:\n"
        '    """Subtract refund credit; remaining balance due must never go below 0."""\n'
        "    return balance_cents - credit_cents\n",
        encoding="utf-8",
    )
    (project_dir / "tests/test_coupons.py").write_text(
        "from src.coupons import apply_coupon\n\n"
        "def test_coupon_cannot_make_price_negative():\n"
        "    assert apply_coupon(500, 200) == 300\n"
        "    assert apply_coupon(500, 800) == 0\n",
        encoding="utf-8",
    )
    return {}
