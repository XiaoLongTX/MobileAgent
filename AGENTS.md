# AGENTS

## First-Step Rule

任何 AI 在当前仓库执行任务前，必须先读：

1. `AI_CONTEXT.md`
2. `doc/CODE_STRUCTURE.md`
3. `doc/modules/test-platform.md`
4. 目标模块源码

## Repository Identity

- 仓库名: `MobileAgent`
- 当前定位: 统一手机 App / Web 自动化测试平台
- 主栈: `backend`

## Behavior Rules

- 主线实现只在 `agent_test_platform/`
- retained runtime 只作为 Android/Web 适配器的参考能力
- Android 已实现；iOS 只保留接口，不要假装已支持
- 所有新能力默认接入统一 CLI、Runner、断言和报告体系
- 修改执行逻辑后，应同步更新 `test_cases/` 示例和 `tests/`

## Suggested Entry Files

- `README.md`
- `doc/CODE_STRUCTURE.md`
- `agent_test_platform/cli.py`
- `agent_test_platform/runner/engine.py`
- `agent_test_platform/platforms/android.py`
- `agent_test_platform/platforms/web.py`

## Source Priority

1. 用户需求
2. `agent_test_platform/`
3. `test_cases/` / `tests/`
4. `Mobile-Agent-v3.5/` retained runtime
5. `doc/`
