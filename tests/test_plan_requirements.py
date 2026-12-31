"""Static checks for the planning contract. Host scenarios live in bak_docs/walkthrough.md."""

import os
import subprocess

from conftest import ROOT

RULES = ROOT / "rules/AGENTS.md"


def test_plan_opens_with_the_users_goal_and_scope():
    delivery = RULES.read_text().split("## 原生 /plan 的交付要求", 1)[1].split("\n## ", 1)[0]
    opening = delivery.strip().splitlines()[0]
    for term in ("首节", "我理解的需求", "大白话", "现状", "目的", "变化", "本次不做"):
        assert term in opening
    assert delivery.index("我理解的需求") < delivery.index("验收标准") < delivery.index("卡片格式")


def test_plan_checks_facts_even_when_the_project_is_empty():
    thinking = RULES.read_text().split("## 原生 /plan 的思考顺序", 1)[1].split("\n## ", 1)[0]
    for term in ("已有上下文", "只读", "空项目", "不虚构"):
        assert term in thinking


def test_codex_receives_the_whole_contract_within_budget(tmp_path):
    rules = RULES.read_bytes()
    assert len(rules.splitlines()) <= 40
    assert len(rules) < 24_000
    subprocess.run(
        ["bash", str(ROOT / "scripts/install.sh"), "--target", "codex"],
        env={**os.environ, "HOME": str(tmp_path)},
        check=True,
    )
    installed = (tmp_path / ".codex/AGENTS.md").read_bytes()
    assert installed.count(rules) == 1
