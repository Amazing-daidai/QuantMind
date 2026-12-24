# QuantMind

开发前请先读 [AGENTS.md](AGENTS.md)，按入口准备环境、执行两档回归。下文保留 B00 的逐步验收命令。

本机运行的工程骨架。FastAPI 同源提供首页、存活和就绪检查。worker 只等待退出信号。两者共用一个 Python 3.12 镜像。PostgreSQL 17 只在 Compose 内部可见。没有业务表或外部数据调用。

## 一条命令启动

在仓库根目录运行，需已启动 Docker 并安装支持 `--wait` 的 Compose，且本机 8000 端口空闲。

```sh
docker compose up -d --build --wait
```

初次构建需要下载镜像和依赖。`--wait` 会等到健康检查通过，避免启动时过早访问。命令完成后打开 [系统状态](http://127.0.0.1:8000)。宿主机只绑定 127.0.0.1:8000。首页每 5 秒读取一次同源 /ready，也可手动刷新。/health 只检查应用进程。/ready 每次新建数据库连接并执行 SELECT 1，失败返回 HTTP 503。

无需 .env、真实密钥或数据。默认口令是公开的本机开发占位值，只供本地隔离测试。若要覆盖，请在首次创建卷前按 .env.example 配置 .env。更改环境变量不会修改已有卷中的口令。带私密配置时用 `docker compose config --quiet` 校验，避免输出变量值。

## B00-N01 · 空环境验收

使用干净代码副本和未使用过的 Compose 项目名，确保没有 .venv、frontend/node_modules 或历史卷。可在 PowerShell 中用 `$env:COMPOSE_PROJECT_NAME="quantmind-b00-$(Get-Date -Format yyyyMMddHHmmss)"` 指定独立项目名，以下命令在同一终端、仓库根目录执行。使用 uv 0.14.0、Node.js 24 LTS 和 npm 11。Windows 如禁用 npm.ps1，可将 npm 写成 npm.cmd。uv 按 .python-version 获取 Python 3.12。

```sh
uv lock --check
uv sync --locked
uv run --locked pytest -q
git diff --exit-code -- uv.lock
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run browser
docker compose config
docker compose up -d --build
docker compose ps
# 等待 app 和 postgres 都显示 healthy，再请求接口。
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/ready
npm --prefix frontend run e2e
```

Windows PowerShell 可用 curl.exe。等 app、postgres 健康且 worker 运行后检查接口，首次启动可能需要几秒。预期 /health 返回 200 和 ok，/ready 返回 200、ready 和 connected。Playwright 使用 Chromium，桌面为 1440×900，手机为 390×844，截图在 frontend/test-results 下。后续 Playwright 运行会清理上次结果，需留存时先复制到仓库外。Linux 缺浏览器系统库时安装命令加 `-- --with-deps`。

依赖和浏览器下载完成后，单测不依赖外部网络，端到端测试只访问本机。tests/fixtures/synthetic.json 包含九类虚构样本，仅供测试。Python 依赖变更使用 `uv add`、`uv add --dev` 或 `uv remove`，同时提交 pyproject.toml 和 uv.lock。Mac 参数见 [deploy/mac.md](deploy/mac.md)。

## B00-F01 · 断库与恢复

仅在本次验收项目运行。自动验收命令会停止并在 finally 中启动该项目的 postgres，验证原页面轮询、整页刷新、恢复、接口、进程和日志。

```sh
npm --prefix frontend run recovery
```

手工复验时保持首页打开。按顺序执行，停库后等待一轮轮询再刷新网页。恢复后等待数据库可连接并观察同一页面。

```sh
curl -i http://127.0.0.1:8000/ready
docker compose stop postgres
docker compose ps
curl -i http://127.0.0.1:8000/ready
curl -i http://127.0.0.1:8000/health
docker compose logs --tail 100 app worker
docker compose start postgres
docker compose ps
curl -i http://127.0.0.1:8000/ready
```

中断时 /health 仍返回 200，/ready 返回 503、not_ready 和 unavailable，首页显示“数据库不可用”。app 和 worker 应继续运行，页面和日志不能显示口令或连接串。恢复后 /ready 回到 200，首页自动恢复“系统运行正常”。

## 镜像与锁文件

```sh
uv run --locked python tests/check_image.py
uv run --locked python tests/check_build.py
```

第一条从当前 app 对应的镜像启动无网络的临时容器，检查解释器、Node、环境变量、应用文件和敏感标记。第二条在临时构建上下文增加一项未锁定的直接依赖，仅当 Docker 在 uv lock --check 明确拒绝旧锁时测试才成功。预期输出包含 Docker 构建失败信息。正常构建检查通过后使用 uv sync --frozen --no-dev。

验收结束运行 `docker compose down`，保留数据库卷。代码回退时停掉本批容器，在干净工作区切回基线或用 `git revert <本批提交号>` 追加回退提交。
