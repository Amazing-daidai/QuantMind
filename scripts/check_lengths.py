"""按物理行检查源码。测试函数不限长度，测试文件只提示。"""

import ast
import json
import re
import subprocess
from pathlib import Path

Span = tuple[str, int, int, bool]
TS = {".ts", ".tsx", ".mts", ".cts", ".mjs"}


def sources() -> list[Path]:
    files = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    return [
        p
        for name in files.decode().split("\0")
        if name
        if (p := Path(name)).is_file()
        and p.suffix in TS | {".py"}
        and not {"migrations", "generated", "__generated__"}.intersection(p.parts)
        and ".generated." not in p.name
    ]


def python_spans(text: str) -> list[Span]:
    return [
        (node.name, node.lineno, node.end_lineno or node.lineno, False)
        for node in ast.walk(ast.parse(text))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def check_size(label: str, size: int, soft: int, hard: int | None, note: str, scope: str) -> bool:
    if size <= soft:
        return True
    if hard is None or size <= hard:
        print(f"提示 {label} {size} 行，建议不超过 {soft} 行")
        return True
    if re.fullmatch(rf"\s*(?:#|//) qm: allow-{scope}-length -- \S.*", note):
        print(f"豁免 {label} {size} 行，{note.strip()}")
        return True
    print(f"错误 {label} {size} 行，超过 {hard} 行上限")
    return False


def check_file(path: Path, spans: dict[str, list[Span]]) -> bool:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        return True
    test = bool({"tests", "test", "e2e", "__tests__"}.intersection(path.parts)) or bool(
        re.search(r"(^test_|_test\.py$|\.(test|spec)\.)", path.name)
    )
    valid = check_size(str(path), len(lines), 1000 if test else 500, None if test else 1000, lines[0], "file")
    for number, line in enumerate(lines, 1):
        if len(line) > 120:
            print(f"提示 {path}:{number} 超过建议的 120 字符")
        if re.search(r"#\s*noqa:.*C901|//\s*eslint-disable.*complexity", line) and not re.search(r" -- \S", line):
            print(f"错误 {path}:{number} 复杂度豁免缺少原因")
            valid = False
    if not test:
        functions = python_spans(text) if path.suffix == ".py" else spans[path.as_posix()]
        for name, start, end, component in functions:
            soft, hard = (200, 300) if component else (80, 150)
            note = lines[start - 2] if start > 1 else ""
            valid &= check_size(f"{path}:{start} {name}", end - start + 1, soft, hard, note, "function")
    return valid


def main() -> int:
    paths = sources()
    ts_files = [p.as_posix() for p in paths if p.suffix in TS]
    output = subprocess.check_output(["node", "frontend/function-spans.mjs"], input=json.dumps(ts_files).encode())
    spans = json.loads(output)
    results = [check_file(path, spans) for path in paths]
    print(f"检查了 {len(results)} 个源文件")
    return int(not all(results))


if __name__ == "__main__":
    raise SystemExit(main())
