# 统一手机 App / Web 自动化测试平台

这是一个面向测试团队的统一自动化测试平台，主线代码在 `agent_test_platform/`。

为了避免文档混在一起，使用说明已经拆成两份：

- [手机客户端自动化测试指南](./doc/MOBILE_APP_TESTING.md)
- [Web 自动化测试指南](./doc/WEB_TESTING.md)
- [Codex / MCP 接入说明](./doc/CODEX_MCP_SETUP.md)

## 当前支持范围

- Android：已实现，基于 ADB
- Web：已实现，基于 Playwright
- iOS：仅保留接口，暂未接入执行链路

## 平台能力

- 统一 CLI：
  - `run`
  - `draft-from-ticket`
  - `promote-trace`
  - `replay`
- 三种模式：
  - `dsl`
  - `nl`
  - `hybrid`
- 统一产物：
  - `result.json`
  - `trace.json`
  - `report.md`
  - 步骤截图

## 通用安装

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

## 快速入口

如果你要跑手机客户端测试，请直接看：

- [doc/MOBILE_APP_TESTING.md](./doc/MOBILE_APP_TESTING.md)

如果你要跑 Web 测试，请直接看：

- [doc/WEB_TESTING.md](./doc/WEB_TESTING.md)

如果你要把这个平台挂到 Codex 或其他支持 MCP 的平台，请直接看：

- [doc/CODEX_MCP_SETUP.md](./doc/CODEX_MCP_SETUP.md)

## AI / LLM 配置

以下功能依赖 OpenAI 兼容接口：

- `draft-from-ticket` 的增强草稿生成
- `hybrid` / `nl` 模式的 AI 执行
- 模型补充评审

```bash
export AGENT_TEST_PLATFORM_API_KEY="..."
export AGENT_TEST_PLATFORM_BASE_URL="https://your-endpoint/v1"
export AGENT_TEST_PLATFORM_MODEL="your-model-name"
```

不配置上述环境变量时，仍可运行纯 DSL 用例。

## 平台自测

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```
