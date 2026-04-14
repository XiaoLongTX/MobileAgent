# AI_CONTEXT

## Required Workflow

1. 先读 `AGENTS.md`、本文件与 `doc/CODE_STRUCTURE.md`
2. 再读 `doc/modules/test-platform.md`
3. 再读 `agent_test_platform/` 相关实现
4. 如果任务涉及 retained runtime，再读 `Mobile-Agent-v3.5/` 对应目录

## Source Priority

1. 用户本轮需求
2. `agent_test_platform/` 目标模块源码
3. `test_cases/` 与 `tests/`
4. `doc/CODE_STRUCTURE.md` 与 `doc/modules/*.md`
5. `README.md`
6. `.skill/*` 与 `.ai-bootstrap/*`

## Project Summary

当前仓库是一个统一手机 App / Web 自动化测试平台，主线实现位于 `agent_test_platform/`。Android 执行链路已落地，iOS 只保留适配接口，Web 基于 Playwright。

## Directory Map

- `agent_test_platform/`: 主平台代码
- `test_cases/`: DSL / Hybrid 用例
- `tests/`: 平台自身回归测试
- `Mobile-Agent-v3.5/mobile_use`: Android 参考运行时
- `Mobile-Agent-v3.5/browser_use`: Web agent 参考实现
- `Mobile-Agent-v3.5/web_benchmark`: 浏览器运行时组件
- `Mobile-Agent-v3.5/android_world_v3.5`: AndroidWorld 评测能力
- `doc/`: 结构文档

## Recommended Reading Order

1. `README.md`
2. `doc/CODE_STRUCTURE.md`
3. `doc/modules/test-platform.md`
4. `agent_test_platform/cli.py`
5. `agent_test_platform/runner/engine.py`
6. `agent_test_platform/platforms/android.py` 或 `agent_test_platform/platforms/web.py`

## What To Cover When Explaining The Project

- 当前是在讲平台主线，还是 retained runtime
- 用例模式是 `dsl`、`nl` 还是 `hybrid`
- 目标平台是 Android、iOS 预留接口还是 Web
- 断言与模型评审分别负责什么
- 运行产物落在哪里

## Working Rules

- 默认优先修改 `agent_test_platform/`
- 只有在适配器或 runtime 确实需要时，才进入 `Mobile-Agent-v3.5/`
- Android 与 Web 共享 CLI、Runner、断言和报告约定
- iOS 目前不做可运行实现，只维护接口和说明
- 修改执行行为时，同步维护 `test_cases/` 示例和 `tests/`

## AI Runtime Directories

- `.skill/`
- `.personal-skill/`
- `.ai-bootstrap/`
- `doc/`

## Enabled Skills

- `project-bootstrap-init`
- `code-structure-finder`
- `jira-bugfix-helper`
