"""保存边界判定和入口链接的回归检查，不向工作树写入故障。"""

import re
from pathlib import Path

import pytest

from scripts.check_lengths import check_size, python_spans
from scripts.check_names import BRANCH, valid_title


@pytest.mark.parametrize(("soft", "hard"), [(80, 150), (200, 300), (500, 1000)])
def test_size_boundaries(soft, hard, capsys):
    def allowed(n, note=""):
        return check_size("sample", n, soft, hard, note, "function")

    assert allowed(soft)
    assert not capsys.readouterr().out
    for n in (soft + 1, hard):
        assert allowed(n)
        assert "提示 sample" in capsys.readouterr().out
    assert not allowed(hard + 1)
    assert "上限" in capsys.readouterr().out
    assert not allowed(hard + 1, "# qm: allow-function-length -- ")
    assert allowed(hard + 1, "# qm: allow-function-length -- 保留状态表的顺序")


def test_physical_lines_and_test_policy():
    assert python_spans("async def example():\n    # 说明\n\n    return 1\n") == [("example", 1, 4, False)]
    assert check_size("tests", 1001, 1000, None, "", "file")


def test_names():
    assert BRANCH.fullmatch("chore/b00a-dev-standards")
    assert not BRANCH.fullmatch("batch/B00A")
    title = "docs(b00a): " + "文" * 38
    assert valid_title(title, "b00a")
    assert not valid_title(title + "档", "b00a")
    assert not valid_title(title, "b01")
    assert not valid_title("更新说明", None)


def test_guide_index():
    entry = Path("AGENTS.md").read_text(encoding="utf-8")
    links = set(re.findall(r"\]\((guides/[^)]+)\)", entry))
    assert links == {p.as_posix() for p in Path("guides").glob("*.md")}
    assert len(links) >= 5
    assert "](AGENTS.md)" in Path("README.md").read_text(encoding="utf-8")
