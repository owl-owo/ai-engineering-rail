from conftest import ROOT


def test_native_planning_requires_evidence_before_clarification():
    rules = (ROOT / "rules/AGENTS.md").read_text()
    thinking, delivery = rules.split("## 原生 /plan 的交付要求")
    assert "rail-explore" not in rules
    assert thinking.index("按需只读核对") < thinking.index("只追问")
    assert "能查证的自行查证" in thinking and "用户已回答就不再问" in thinking
    assert "不把澄清当成实施批准" in thinking
    assert "审批后" in delivery.split("## 按卡执行")[0]
    for optional in ("Graphify", "GitNexus", "CodeGraph"):
        assert optional not in rules
