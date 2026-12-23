"""Verify the lock check in an isolated Docker build context."""

import shutil
import subprocess
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    context = Path(folder)
    for name in ("Dockerfile", ".dockerignore", ".python-version", "uv.lock"):
        shutil.copyfile(name, context / name)
    project = Path("pyproject.toml").read_text(encoding="utf-8")
    (context / "pyproject.toml").write_text(
        project.replace("dependencies = [", 'dependencies = ["click",', 1),
        encoding="utf-8",
    )
    build = subprocess.run(
        ["docker", "build", "--progress=plain", "--target", "deps", "."],
        cwd=context, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace",
    )
    print(build.stdout)
    if not build.returncode or "needs to be updated" not in build.stdout:
        raise SystemExit("Expected uv to reject the stale lock file")
