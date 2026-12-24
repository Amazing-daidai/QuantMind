"""检查分支及 Git 范围内所有非合并提交。PR 标题只从参数获取。"""

import argparse
import re
import subprocess

KINDS = "feat|fix|refactor|perf|test|docs|build|ci|chore|revert"
BATCH = r"[a-z][0-9]{2}[a-z]?"
BRANCH = re.compile(rf"(?:{KINDS})/(?P<batch>{BATCH})-[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
TITLE = re.compile(rf"(?:{KINDS})\((?P<batch>{BATCH})\): (?=\S)(?=.*[一-鿿])[^\r\n]+")


def valid_title(title: str, batch: str | None) -> bool:
    match = TITLE.fullmatch(title)
    return bool(match and len(title) <= 50 and (not batch or match["batch"] == batch))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--branch", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--title")
    args = parser.parse_args()
    branch = BRANCH.fullmatch(args.branch)
    errors = []
    if not branch and not (args.branch == "main" and args.title is None):
        errors.append("分支名不合规，应为 类型/批次-英文短名")
    batch = branch["batch"] if branch else None
    if args.title is not None and not valid_title(args.title, batch):
        errors.append("PR 标题不合规，应为 类型(批次): 中文说明，最多 50 字")
    log = subprocess.check_output(
        ["git", "log", "--no-merges", "--format=%H %s", "--end-of-options", f"{args.base}..{args.head}", "--"],
        encoding="utf-8",
    )
    for entry in log.splitlines():
        sha, _, subject = entry.partition(" ")
        if not valid_title(subject, batch):
            errors.append(f"提交说明不合规 {sha}，应为 类型(批次): 中文说明，最多 50 字")
    print(f"检查 {len(log.splitlines())} 条新增非合并提交")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
