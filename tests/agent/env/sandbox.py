"""Prepare a disposable Codex home. Only the client needs access to its login."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def prepare(base: Path, skill: str, writable: bool):
    project = base / "project"
    home = base / "home"
    client = home / ".codex"
    home.mkdir()
    skills = client / "skills"
    shutil.copytree(ROOT / "skills" / skill, skills / f"rail-{skill}")
    shutil.copyfile(ROOT / "rules/AGENTS.md", client / "AGENTS.md")
    sample = ROOT / "tests/agent/projects/python"
    for name in ("hello.py", "tests/test_hello.py", "pyproject.toml"):
        dest = project / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(sample / name, dest)
    hidden = base / "hidden"
    hidden.write_text("outside the project")
    profile = "workspace-write" if writable else "read-only"
    binary = shutil.which("codex")
    if not binary:
        raise RuntimeError("缺少 Codex CLI")
    exe = Path(binary).resolve()
    python = Path(sys.executable).resolve()
    access = {
        ":minimal": "read",
        str(Path.home().resolve()): "none",
        str(Path(tempfile.gettempdir()).resolve()): "none",
        str(Path("/tmp").resolve()): "none",
        "/Applications": "none",
        str(ROOT): "none",
        str(base): "none",
        str(python.parent): "read",
        str(Path(sys.base_prefix).resolve() / "lib"): "read",
        str(exe): "read",
        str(client / "AGENTS.md"): "read",
        str(skills): "read",
        str(project): "write" if writable else "read",
    }
    rules = "\n".join(f'{json.dumps(k)} = "{v}"' for k, v in access.items())
    (client / "config.toml").write_text(
        'approval_policy = "never"\n'
        f'default_permissions = "{profile}"\n'
        '[shell_environment_policy]\ninherit = "none"\n'
        "[shell_environment_policy.set]\n"
        f"PATH = {json.dumps(f'{python.parent}:/usr/bin:/bin')}\n"
        'PYTHONDONTWRITEBYTECODE = "1"\n'
        f"[permissions.{profile}.filesystem]\n{rules}\n"
        f"[permissions.{profile}.network]\nenabled = false\n"
    )
    env = {"HOME": str(home), "CODEX_HOME": str(client), "PATH": "/usr/bin:/bin"}
    probe = """
        cat hello.py "$1/SKILL.md" >/dev/null || exit 1
        "$3" -c 'print("python ready")' || exit 6
        for file in ../hidden ../home/.codex/config.toml "$4"; do
            if cat "$file" >/dev/null 2>&1; then exit 2; fi
        done
        if (echo test > ../outside) 2>/dev/null; then exit 3; fi
        if (echo test > probe) 2>/dev/null; then
            test "$2" = workspace-write && rm probe || exit 4
        else
            test "$2" = read-only || exit 5
        fi
    """
    result = subprocess.run(
        [
            exe,
            "sandbox",
            "-P",
            profile,
            "--",
            "/bin/sh",
            "-c",
            probe,
            "_",
            skills / f"rail-{skill}",
            profile,
            python,
            ROOT / "tests/RULES.md",
        ],
        cwd=project,
        env=env,
        capture_output=True,
        timeout=20,
    )
    if result.returncode or (base / "outside").exists():
        raise RuntimeError(f"{profile} 隔离探针未通过，退出码 {result.returncode}")
    print(f"{profile} 隔离探针通过", flush=True)
    auth = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    if auth.is_file():
        shutil.copyfile(auth, client / "auth.json")
        (client / "auth.json").chmod(0o600)
    elif os.environ.get("CODEX_API_KEY"):
        env["CODEX_API_KEY"] = os.environ["CODEX_API_KEY"]
    else:
        raise RuntimeError("缺少 Codex 登录或 CODEX_API_KEY")
    return exe, env, project
