# 分支、提交与 PR

## 创建分支

从最新 main 创建批次分支。main 只接收 PR 合并。通常一批一个分支、一个 PR。
分支用 `类型/批次-英文短名`，全小写，用连字符分词，例如 `chore/b00a-dev-standards`。
分支取主要类型，提交按实际内容选类型。

| 类型 | 用途 |
| --- | --- |
| feat | 新功能 |
| fix | 修复缺陷 |
| refactor | 不改变功能的代码调整 |
| perf | 性能优化 |
| test | 只改测试 |
| docs | 说明或规范 |
| build | 依赖、镜像或构建配置 |
| ci | 流水线 |
| chore | 其他维护 |
| revert | 回退提交 |

提交和 PR 标题均为 `类型(批次): 中文说明`，不超过 50 字。批次与分支一致。
例如 `docs(b00a): 增加开发规范入口与细则`。PR 标题概括整批，必要时在正文解释原因。

## 提交前

一次只做一件事。依赖声明与对应锁文件同时提交。
按文件执行 git add，用以下命令逐项核对暂存清单、实际差异和空白错误。
遵守[入口红线](../AGENTS.md#不可违反的规则)和[文件范围](files.md)。

```sh
git diff --cached --name-status
git diff --cached
git diff --cached --check
```

按[回归命令](../AGENTS.md#回归命令)验证。禁止跳过检查、强推或改写已审提交。

## 命名复核

示例在 B00A 分支根目录运行，基线可替换成已核对的 main 提交号。

```sh
uv run --locked python scripts/check_names.py --branch chore/b00a-dev-standards --base origin/main --head HEAD --title "chore(b00a): 建立开发规范与回归入口"
```

检查 base..head 内所有非合并提交，不回查基线中的 B00 历史。main 更新用推送前后 SHA，省略 --title。
脚本只读 Git，不会替你创建提交或 PR。

## 送审与交付

1. A 本地提交并交付，B 在独立副本复验。退回后仅对相关问题追加 fix 提交。
2. B 本地通过且用户授权后才推送，核对远端完整提交号，向 main 提 PR。失败时注明“已本地提交，待推送”。
3. PR 正文写改动、实测结果、B 的结论和所审提交号、未验项、回滚方式。
4. 依[流水线细则](ci.md)确认远端结果。B00A 另经授权验证一次性故障 PR，记录结果后关闭，禁止合并。
5. 由用户使用 Create a merge commit 合并，保留提交号。合并后确认祖先关系再清理分支。
6. 合并后发现缺陷，另开 fix 分支和 PR。需要回滚时用 git revert 追加提交。
