# Codex / MCP 接入说明

这份文档说明如何把当前项目封成 MCP Server，让 Codex 或其他支持 MCP 的平台把它当作工具来调用。

## 已提供的 MCP 能力

服务入口：

```bash
python3 -m agent_test_platform.mcp_server
```

当前暴露的工具有：

- `list_example_cases`
- `run_test_case`
- `draft_case_from_ticket`
- `promote_trace_to_case`
- `replay_test_result`

这些工具直接复用项目现有能力，不会绕过 `agent_test_platform/` 的执行逻辑。

## 启动前准备

先完成基础依赖安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

如果你需要 `hybrid`、`nl`、模型补充评审或更强的缺陷单转草稿能力，再补充 LLM 环境变量：

```bash
export AGENT_TEST_PLATFORM_API_KEY="..."
export AGENT_TEST_PLATFORM_BASE_URL="https://your-endpoint/v1"
export AGENT_TEST_PLATFORM_MODEL="your-model-name"
```

## 在 Codex 中挂载

不同 MCP Host 的配置文件位置可能不同，但核心配置都是同一件事：把这个命令注册成一个 stdio MCP server。

示例配置：

```json
{
  "mcpServers": {
    "agent-test-platform": {
      "command": "/Users/yourname/project/.venv/bin/python",
      "args": ["-m", "agent_test_platform.mcp_server"],
      "cwd": "/Users/yourname/project"
    }
  }
}
```

如果你不想写死虚拟环境路径，也可以直接用系统 Python：

```json
{
  "mcpServers": {
    "agent-test-platform": {
      "command": "python3",
      "args": ["-m", "agent_test_platform.mcp_server"],
      "cwd": "/path/to/MobileAgent"
    }
  }
}
```

建议优先使用仓库内 `.venv/bin/python`，这样 Playwright、PyYAML 和后续依赖更稳定。

## 工具使用建议

### 1. 看示例用例

先调用 `list_example_cases`，可以拿到仓库内置的示例 case 路径。

### 2. 直接跑现成用例

调用 `run_test_case`：

- 传 `case_path`：适合执行仓库里已有的 JSON / YAML case
- 传 `case`：适合让 Codex 动态拼一个 inline case 后直接执行

返回结果里会带上：

- `passed`
- `summary`
- `output_dir`
- `result_path`
- `trace_path`
- `report_path`

### 3. 从缺陷单生成草稿

调用 `draft_case_from_ticket`，传入自然语言 bug 单或复现步骤。

如果同时传 `output_path`，工具会直接把草稿保存成 case 文件。

### 4. 把成功轨迹沉淀成 DSL

调用 `promote_trace_to_case`：

- 输入 `trace_path`
- 指定 `case_id`
- 可选 `output_path`

它会把稳定定位器尽量提取出来，生成适合沉淀回归的 DSL 草稿。

### 5. 重放已有运行结果

调用 `replay_test_result`：

- 输入某次运行的 `result.json`
- 或者直接输入那次运行目录

前提是原始 case 是从文件加载的，并且结果里保留了 `source_path`。

## 适合 Codex 的典型工作流

### Web

1. `list_example_cases`
2. `run_test_case` 跑 `test_cases/examples/web_dsl_smoke.json`
3. 如果失败，让 Codex 读取 `report.md`、`trace.json`、截图再修 case

### Android

1. 先确认本机有可用设备：`adb devices`
2. `run_test_case` 跑 Android case
3. 根据 `result.json` 和截图继续修复断言或步骤

### 缺陷单转自动化

1. `draft_case_from_ticket`
2. 审核生成的 hybrid 草稿
3. `run_test_case`
4. 成功后 `promote_trace_to_case`
5. 把草稿整理成稳定回归 case

## 注意事项

- Android 执行依赖 ADB 和真实设备或模拟器
- Web 执行依赖 Playwright 浏览器安装
- iOS 目前只有接口骨架，不能直接运行
- `run_test_case` 传参时，`case_path` 和 `case` 二选一
- `replay_test_result` 依赖历史结果里可追溯到原始 case 文件
