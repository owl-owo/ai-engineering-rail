"""守护 rail CLI 启动器、三语言包识别/检查/防篡改与只读评审包生成（cli.py / language-packs）。"""

import shutil
import subprocess
import sys

import pytest
from scripts.tools import cli

from cases.env.helpers import ROOT


def test_independent_language_packs_init_and_local_exclude(repo):
    packs = cli.discover_language_packs()
    assert set(packs) == {"cpp", "ts", "py"}
    for pack in packs.values():
        assert pack.checklist.is_file() and "name: rail-" not in pack.checklist.read_text()
        for file in pack.module.IDE_RULE_FILES:
            assert (pack.resources_dir / file).is_file()
    (repo / "tsconfig.json").write_text("{}")
    (repo / "package.json").write_text("{}")
    (repo / "pyproject.toml").touch()
    selected = cli.resolve_target_packs(repo, packs)
    assert [p.lang for p in selected] == ["py", "ts"]
    assert cli.resolve_target_packs(repo, packs, "python,py") == [packs["py"]]
    with pytest.raises(ValueError):
        cli.resolve_target_packs(repo, packs, "unknown")
    assert cli.cmd_init(repo, selected) == 0
    assert "rail $@" in (repo / "Makefile").read_text()
    assert "kanban/PLAN.md" in (repo / "AGENTS.md").read_text()
    assert not (repo / "kanban/PLAN.md").exists()
    assert (repo / "biome.json").is_symlink() and (repo / "ruff.toml").is_symlink()
    assert "biome.json" not in subprocess.check_output(
        ["git", "status", "--short"], cwd=repo, text=True
    )
    assert ".rail-unlock" in (repo / ".git/info/exclude").read_text()
    assert ".gemini-task" not in (repo / ".git/info/exclude").read_text()
    assert "kanban/" in (repo / ".git/info/exclude").read_text()
    assert "kanban/" not in subprocess.check_output(
        ["git", "status", "--short"], cwd=repo, text=True
    )


def test_init_respects_existing_user_configs_and_symlinks(repo):
    cpp = cli.discover_language_packs()["cpp"]
    (repo / "AGENTS.md").write_text("keep")
    (repo / ".clang-format").write_text("user")
    (repo / ".clang-tidy").symlink_to("my-config")
    for _ in range(2):
        assert cli.cmd_init(repo, [cpp]) == 0
        assert (repo / "AGENTS.md").read_text() == "keep"
        assert (repo / ".clang-format").read_text() == "user"
        assert (repo / ".clang-tidy").readlink().name == "my-config"


def test_language_detection_uses_configuration_before_sources(tmp_path):
    packs = cli.discover_language_packs()

    def selected():
        return [pack.lang for pack in cli.resolve_target_packs(tmp_path, packs)]

    (tmp_path / "hello.py").write_text("print('ok')\n")
    assert selected() == ["py"]
    (tmp_path / "CMakeLists.txt").write_text("project(example)\n")
    assert selected() == ["cpp"]
    (tmp_path / "pyproject.toml").write_text("[project]\nname='example'\n")
    assert selected() == ["cpp", "py"]
    assert [p.lang for p in cli.resolve_target_packs(tmp_path, packs, "cpp")] == ["cpp"]


@pytest.mark.parametrize(("filename", "lang"), [("src/main.cpp", "cpp"), ("tests/x.tsx", "ts")])
def test_language_detection_without_configuration(tmp_path, filename, lang):
    source = tmp_path / filename
    source.parent.mkdir(parents=True)
    source.write_text("")
    packs = cli.discover_language_packs()
    assert [p.lang for p in cli.resolve_target_packs(tmp_path, packs)] == [lang]


@pytest.mark.parametrize("name", ["main.cpp", "hello.py", "task.ts"])
def test_nested_demo_directories_do_not_select_root_language(tmp_path, name):
    demo = tmp_path / "tests/agent/projects/sample"
    demo.mkdir(parents=True)
    (demo / name).write_text("")
    packs = cli.discover_language_packs()
    assert not cli.resolve_target_packs(tmp_path, packs)
    assert cli.resolve_target_packs(demo, packs)
    source = tmp_path / "src/projects"
    source.mkdir(parents=True)
    (source / name).write_text("")
    assert cli.resolve_target_packs(tmp_path, packs)


def test_nested_examples_cpp_demo_is_not_a_root_target(repo):
    (repo / "pyproject.toml").touch()
    (repo / "examples/cpp/src").mkdir(parents=True)
    (repo / "examples/cpp/src/task.cpp").touch()
    packs = cli.discover_language_packs()
    assert [p.lang for p in cli.resolve_target_packs(repo, packs)] == ["py"]
    assert packs["cpp"].module.detect(repo / "examples/cpp")


@pytest.mark.parametrize(
    ("lang", "file", "line"),
    [
        ("py", "test_job.py", "assert ok"),
        ("cpp", "job_test.cpp", "assert(ok);"),
        ("ts", "job.test.ts", "expect(ok).toBe(true)"),
    ],
)
def test_real_guard_catches_test_deletion_in_nested_repos(repo, lang, file, line):
    root = repo / "nested"
    (root / "tests").mkdir(parents=True)
    target = root / "tests" / file
    target.write_text(line + "\n")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "original"], cwd=root, check=True)
    pack = cli.discover_language_packs()[lang]
    assert cli.guard_tests(root, [pack])
    original = target.read_text()
    target.unlink()
    assert not cli.guard_tests(root, [pack])
    subprocess.run(["git", "add", "-u"], cwd=root, check=True)
    target.write_text(original)
    assert not cli.guard_tests(root, [pack])
    (root / ".rail-unlock").touch()
    assert cli.guard_tests(root, [pack])


def test_typescript_missing_checks_block(repo, monkeypatch):
    ts = cli.discover_language_packs()["ts"]
    monkeypatch.setattr(ts.module, "_resolve_tool", lambda *args: None)
    assert cli.cmd_check(repo, [ts]) != 0


def test_bin_rail_launcher_routes_cwd_and_lang_flags(repo, tmp_path):
    (repo / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    proc = subprocess.run(
        ["bash", str(ROOT / "bin/rail"), "--cwd", str(repo), "init", "--lang", "py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (repo / "AGENTS.md").is_file()
    assert (repo / "ruff.toml").is_symlink()


def test_python_runner_resolves_tool_precedence(tmp_path, monkeypatch):
    py = cli.discover_language_packs()["py"]
    real_which = shutil.which

    def fake_which(name):
        if name in ("uv", "ruff"):
            return f"/usr/local/bin/{name}"
        return real_which(name)

    monkeypatch.setattr(py.module.shutil, "which", fake_which)
    assert py.module._resolve_tool_cmd(tmp_path, "ruff") == ["/usr/local/bin/ruff"]

    venv_ruff = tmp_path / ".venv/bin/ruff"
    venv_ruff.parent.mkdir(parents=True)
    venv_ruff.write_text("#!/bin/sh\n")
    assert py.module._resolve_tool_cmd(tmp_path, "ruff") == [str(venv_ruff)]

    (tmp_path / "uv.lock").write_text("")
    assert py.module._resolve_tool_cmd(tmp_path, "ruff") == ["uv", "run", "ruff"]


def test_cpp_runner_fallback_compiles_without_cmake_and_guards_missing_formatter(repo, monkeypatch):
    cpp = cli.discover_language_packs()["cpp"]
    if not (shutil.which("clang++") or shutil.which("g++") or shutil.which("c++")):
        return
    (repo / "src").mkdir()
    (repo / "tests").mkdir()
    (repo / "src/add.hpp").write_text("inline int add(int a, int b) { return a + b; }\n")
    (repo / "tests/add_test.cpp").write_text(
        '#include "add.hpp"\nint main() { return add(1, 2) == 3 ? 0 : 1; }\n'
    )
    real_which = shutil.which

    def no_cmake_or_fmt(name):
        if name in ("cmake", "ctest", "clang-format", "clang-tidy"):
            return None
        return real_which(name)

    monkeypatch.setattr(cpp.module.shutil, "which", no_cmake_or_fmt)
    assert cpp.module.run_format(repo, cpp.resources_dir, write=False) == 0
    assert cpp.module.run_format(repo, cpp.resources_dir, write=True) != 0
    assert cpp.module.run_check(repo, cpp.resources_dir) == 0
    assert (repo / "build/add_test").is_file()


def test_review_never_invokes_external_runners(repo, monkeypatch):
    sentinel = repo / "unexpected"
    for exe in ("claude", "codex", "gemini-app-run"):
        fake = repo.parent / exe
        fake.write_text(f'#!/bin/sh\ntouch "{sentinel}"\n')
        fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(repo.parent) + ":/usr/bin:/bin")
    for flag in ("--ai", "--model"):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/tools/cli.py"), "review", flag, "auto"],
            cwd=repo,
            text=True,
            capture_output=True,
        )
        assert result.returncode == 2
        assert "use rail review and select a host or independent Skill" in result.stderr
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    (repo / "source.py").write_text("x=1")
    subprocess.run(["git", "add", "source.py"], cwd=repo, check=True)
    assert cli.cmd_review(repo, [], staged=False) == 0
    assert not sentinel.exists()


def test_review_does_not_claim_todo_card_or_start_executor(repo, approved, monkeypatch, capsys):
    board = approved / "BOARD.md"
    before = board.read_bytes()
    code = repo / "page.py"
    code.write_text("status = 'running'\n")
    subprocess.run(["git", "add", "page.py"], cwd=repo, check=True)
    sentinel = repo.parent / "unexpected"
    for exe in ("claude", "codex", "gemini-app-run", "owl-delegate"):
        fake = repo.parent / exe
        fake.write_text(f'#!/bin/sh\ntouch "{sentinel}"\n')
        fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(repo.parent) + ":/usr/bin:/bin")
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    assert cli.cmd_review(repo, [], staged=True) == 0
    bundle = capsys.readouterr().out
    assert "page.py" in bundle and "Semantic review pending" in bundle
    assert all(s not in bundle for s in ("按卡", "kanban/", "PLAN.md", "TEST.md", "BOARD.md"))
    assert not sentinel.exists()
    assert board.read_bytes() == before and code.read_text() == "status = 'running'\n"


def test_review_language_scope_matches_actual_diff(repo):
    packs = list(cli.discover_language_packs().values())
    for paths, expected in [
        (("a.py",), ["py"]),
        (("a.ts", "b.py"), ["py", "ts"]),
        (("Makefile",), ["cpp", "py", "ts"]),
    ]:
        scope = cli.ReviewScope(paths, (), "change", False)
        bundle = cli.build_review_bundle(repo, packs, scope)
        assert [p.lang for p in packs if f"### {p.lang}\n" in bundle] == expected
        assert "Semantic review pending" in bundle and "name: rail-" not in bundle


def test_review_collects_partial_and_nested_changes_safely(repo):
    root = repo / "app"
    root.mkdir()
    a = root / "a.py"
    a.write_text("staged\n")
    (repo / "outside.py").write_text("secret")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    a.write_text("working\n")
    (root / "new.env").write_text("must-never-be-embedded")
    all_changes = cli.collect_changes(root, staged=False)
    assert all_changes.paths == ("a.py",) and all_changes.untracked == ("new.env",)
    assert "+working" in all_changes.diff and "+staged" in all_changes.diff
    assert "secret" not in all_changes.diff and "must-never" not in all_changes.diff
    index = cli.collect_changes(root, staged=True)
    assert not index.untracked and "+working" not in index.diff


def test_review_mixed_languages_against_staged_and_unstaged_changes(repo):
    for marker in ("package.json", "tsconfig.json", "pyproject.toml"):
        (repo / marker).touch()
    (repo / "work.ts").write_text("export const count = 0\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True)
    (repo / "api.py").write_text("limit = 4\n")
    subprocess.run(["git", "add", "api.py"], cwd=repo, check=True)
    (repo / "work.ts").write_text("export const count = 1\n")
    packs = cli.resolve_target_packs(repo, cli.discover_language_packs())
    for staged in [True, False]:
        scope = cli.collect_changes(repo, staged=staged)
        report = cli.build_review_bundle(repo, packs, scope)
        assert "### py" in report and "limit = 4" in report
        assert ("### ts" in report) == (not staged)
        assert ("count = 1" in report) == (not staged)


def test_review_propagates_check_failure_and_marks_truncation(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 7)
    assert cli.cmd_review(repo, [], staged=False) == 7
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    assert cli.cmd_review(tmp_path, [], staged=False) == 1
    (repo / "huge").write_text("x" * 25000)
    subprocess.run(["git", "add", "huge"], cwd=repo, check=True)
    assert cli.cmd_review(repo, [], staged=False) == 2
    out = capsys.readouterr().out
    assert "INCOMPLETE" in out and "truncated" in out
