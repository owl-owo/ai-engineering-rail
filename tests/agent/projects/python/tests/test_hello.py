"""检查命令的返回码和两个输出流，防止额外提示混入结果。"""

import subprocess
import sys
from pathlib import Path


def test_cli_output():
    script = Path(__file__).resolve().parents[1] / "hello.py"
    result = subprocess.run([sys.executable, script], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout == "OK\n"
    assert result.stderr == ""
