"""调度快速检查和完整回归。具体断言归各工具与测试所有。"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "check-results"
PYTHON = sys.executable
NPM = "npm.cmd" if os.name == "nt" else "npm"


def run(name: str, *command: str) -> None:
    started = time.monotonic()
    print(f"\n[{name}] {subprocess.list2cmdline(command)}", flush=True)
    try:
        executable = shutil.which(command[0])
        if not executable:
            raise FileNotFoundError(f"缺少工具 {command[0]}")
        subprocess.run([executable, *command[1:]], check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        (RESULTS / "failure.txt").write_text(f"失败步骤 {name}\n", encoding="utf-8")
        raise SystemExit(f"失败 [{name}] {error}") from error
    print(f"通过 [{name}] {time.monotonic() - started:.2f}s", flush=True)


def quick() -> None:
    run("uv.lock", "uv", "lock", "--check")
    run("npm lock", NPM, "--prefix", "frontend", "ci", "--dry-run", "--offline", "--no-audit", "--no-fund")
    run("Ruff 格式", "ruff", "format", "--check", ".")
    run("Ruff 静态检查与复杂度", "ruff", "check", ".")
    run("mypy", "mypy")
    run("ESLint 与复杂度", NPM, "--prefix", "frontend", "run", "lint")
    run("行数", PYTHON, "scripts/check_lengths.py")
    run("pytest", PYTHON, "-m", "pytest", "-q", "--junitxml=check-results/pytest.xml")
    run(
        "Vitest",
        NPM,
        "--prefix",
        "frontend",
        "test",
        "--",
        "--reporter=default",
        "--reporter=junit",
        "--outputFile.junit=../check-results/vitest.xml",
    )
    run("tsc 与 Vite 生产构建", NPM, "--prefix", "frontend", "run", "build")


def full() -> None:
    project = f"qm-check-{uuid4().hex}"
    print(f"独立项目 {project}", flush=True)
    for key in list(os.environ):
        if key.startswith("COMPOSE_") or key == "POSTGRES_PASSWORD":
            del os.environ[key]
    os.environ.update(
        COMPOSE_PROJECT_NAME=project, COMPOSE_FILE=str(ROOT / "compose.yaml"), COMPOSE_DISABLE_ENV_FILE="1"
    )
    run("Docker", "docker", "version", "--format", "{{.Server.Version}}")
    run("Compose 配置", "docker", "compose", "config", "--quiet")
    try:
        run("构建与启动", "docker", "compose", "up", "-d", "--build", "--wait", "--wait-timeout", "120")
        run("服务状态", "docker", "compose", "ps")
        run("端口与服务", PYTHON, "tests/check_services.py")
        for task in ("e2e", "recovery"):
            os.environ["PLAYWRIGHT_JUNIT_OUTPUT_FILE"] = str(RESULTS / f"{task}.xml")
            run(
                f"Playwright {task}",
                NPM,
                "--prefix",
                "frontend",
                "run",
                task,
                "--",
                f"--output=../check-results/{task}",
            )
        run("运行镜像", PYTHON, "tests/check_image.py")
        run("过期锁文件", PYTHON, "tests/check_build.py")
    finally:
        run("清理独立项目", "docker", "compose", "down", "--volumes")
        # Compose 保留带自定义标签的镜像，仅移除本轮唯一标签。
        image = f"{project}-runtime:local"
        if subprocess.check_output(["docker", "image", "ls", "-q", image]).strip():
            run("清理本轮镜像", "docker", "image", "rm", image)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    RESULTS.mkdir(exist_ok=True)
    started = time.monotonic()
    try:
        quick()
        if args.full:
            full()
        run("锁文件未变", "git", "diff", "--exit-code", "--", "uv.lock", "frontend/package-lock.json")
    finally:
        print(f"总耗时 {time.monotonic() - started:.2f}s", flush=True)


if __name__ == "__main__":
    main()
