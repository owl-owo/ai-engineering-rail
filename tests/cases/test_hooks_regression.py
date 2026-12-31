"""Regression coverage for safety hooks and test edit protection."""

import pytest
from scripts.checks import check_test_edits as guard_tests
from scripts.checks.check_tool import evaluate_tool_call


@pytest.mark.parametrize(
    "cmd",
    [
        "git reset --hard HEAD~1",
        "git push --force-with-lease",
        "git push -f",
        "git commit -n",
        "git commit --no-verify",
        "rm -rf /",
        "rm -rf ~",
        "rm -f ledger.db",
        "ALLOW_TEST_MODIFY=1 true",
        "touch .rail-unlock",
    ],
)
def test_dangerous_commands(cmd):
    for payload in (
        {"tool_name": "Bash", "tool_input": {"command": cmd}},
        {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
    ):
        assert evaluate_tool_call(payload)[0] == "deny"
    assert (
        evaluate_tool_call(
            {"tool_name": "Bash", "tool_input": {"command": "git commit -m x && git log -n 2"}}
        )[0]
        == "allow"
    )


def test_edits_respect_workspace_and_unlock(repo):
    def edit(path, new="pass"):
        return evaluate_tool_call(
            {
                "cwd": str(repo),
                "tool_name": "Edit",
                "tool_input": {
                    "file_path": str(repo / path),
                    "old_string": "assert x",
                    "new_string": new,
                },
            }
        )[0]

    for file in ("tests/a.py", "src/a.test.ts", "src/a_test.rs", "tests/io.cpp"):
        assert edit(file) == "deny"
        assert edit(file, "assert x\nassert y") == "allow"
    assert edit("scripts/checks/check_test_edits.py") == "ask"
    assert edit(".rail-unlock") == "deny"
    (repo / ".rail-unlock").touch()
    assert edit("tests/a.py") == "allow" and edit("../outside.py") == "ask"
    assert edit(".rail-unlock") == "deny"


def test_tool_and_diff_protection():
    for name, args in [
        ("edit_file", {"Edits": [{"Target": "assert x", "Replacement": "pass"}]}),
        ("write_file", {"Overwrite": True}),
    ]:
        assert (
            evaluate_tool_call(
                {"toolCall": {"name": name, "args": {"Path": "tests/test_x.py", **args}}}
            )[0]
            == "deny"
        )
    assert (
        len(
            guard_tests.check_diff_text("- assert x\n+@pytest." + "mark.xfail\n+pytest." + "skip()")
        )
        == 3
    )
