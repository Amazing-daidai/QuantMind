"""在不注入 Compose 环境变量的临时容器中检查运行镜像。"""

import subprocess

image = subprocess.check_output(["docker", "compose", "images", "-q", "app"], text=True).strip()
check = """
import os
import shutil
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Image checks require assertions")
assert sys.version_info[:2] == (3, 12)
assert sys.prefix == '/app/.venv'
assert not shutil.which('node') and not shutil.which('npm')
assert not any('PASSWORD' in key or 'API_KEY' in key for key in os.environ)
root = Path('/app')
assert {p.name for p in root.iterdir()} == {'.venv', 'backend', 'frontend'}
assert {p.name for p in (root / 'backend').iterdir()} == {'app.py', 'worker.py'}
for p in root.rglob('*'):
    assert p.name not in {'doc', 'secrets', 'node_modules', 'synthetic.json'}, p
    assert not p.name.startswith('.env'), p
    assert p.suffix not in {'.parquet', '.duckdb', '.key', '.csv', '.sql', '.bak'}, p
    if p.is_file() and '.venv' not in p.parts:
        data = p.read_bytes()
        for marker in (b'local-development-only', b'PRIVATE KEY-----', b'postgresql://'):
            assert marker not in data, p
print('Runtime image OK', sys.version.split()[0])
"""
subprocess.run(["docker", "run", "--rm", "--network=none", image, "python", "-c", check], check=True)
