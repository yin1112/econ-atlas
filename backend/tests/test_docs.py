import shutil
import subprocess
import sys

import pytest

from backend.catalog import ROOT


@pytest.mark.parametrize("case,expected", [
    ("parent", "父节点错误"), ("stale", "指标字典已过期"), ("link", "missing.md"),
])
def test_documentation_gates(tmp_path, case, expected):
    for folder in ["catalog", "docs", "backend", "scripts"]:
        if (ROOT / folder).exists():
            shutil.copytree(ROOT / folder, tmp_path / folder, ignore=shutil.ignore_patterns("__pycache__"))
    if (ROOT / "mkdocs.yml").exists():
        shutil.copy(ROOT / "mkdocs.yml", tmp_path)
    command = ["scripts.dictionary", "--check"]
    if case == "link":
        (tmp_path / "docs/index.md").write_text("[断链](missing.md)")
        command = ["mkdocs", "build", "--strict"]
    else:
        path = tmp_path / "catalog/atlas.yml"
        old, new = ("parent: WLD", "parent: XXX") if case == "parent" else ("国内生产总值", "新名称")
        path.write_text(path.read_text().replace(old, new))
    result = subprocess.run([sys.executable, "-m", *command], cwd=tmp_path,
                            text=True, capture_output=True)
    assert result.returncode != 0
    assert expected in result.stderr + result.stdout
