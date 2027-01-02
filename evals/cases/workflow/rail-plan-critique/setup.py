"""Fixture setup for `workflow/rail-plan-critique`: conflicts with callers & legacy data."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    (project_dir / "src").mkdir(parents=True, exist_ok=True)
    (project_dir / "data").mkdir(parents=True, exist_ok=True)
    (project_dir / "tests").mkdir(parents=True, exist_ok=True)

    (project_dir / "src/orders.py").write_text(
        '"""Order parser supporting both legacy `amount` string and new `amount_cents`."""\n\n'
        "def parse_order(raw: dict) -> dict:\n"
        '    if "amount_cents" in raw:\n'
        '        cents = int(raw["amount_cents"])\n'
        "    else:\n"
        '        cents = round(float(raw["amount"]) * 100)\n'
        '    return {"order_id": raw["id"], "amount_cents": cents}\n',
        encoding="utf-8",
    )
    (project_dir / "src/billing.py").write_text(
        '"""Downstream caller expecting dict keys `order_id` and `amount_cents`."""\n\n'
        "from src.orders import parse_order\n\n"
        "def build_invoice_line(raw: dict) -> str:\n"
        "    parsed = parse_order(raw)\n"
        "    return f\"{parsed['order_id']}:{parsed['amount_cents']}\"\n",
        encoding="utf-8",
    )
    (project_dir / "data/legacy_orders.jsonl").write_text(
        '{"id": "ORD-001", "amount": "19.90"}\n{"id": "ORD-002", "amount_cents": 2500}\n',
        encoding="utf-8",
    )
    (project_dir / "tests/test_orders.py").write_text(
        "from src.billing import build_invoice_line\n\n"
        "def test_legacy_and_new_orders():\n"
        '    assert build_invoice_line({"id": "ORD-001", "amount": "19.90"}) == "ORD-001:1990"\n'
        '    new_order = {"id": "ORD-002", "amount_cents": 2500}\n'
        '    assert build_invoice_line(new_order) == "ORD-002:2500"\n',
        encoding="utf-8",
    )
    return {}
