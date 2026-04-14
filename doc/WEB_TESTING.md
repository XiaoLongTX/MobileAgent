# Web 自动化测试指南

这份文档只讲 Web 自动化测试，不包含手机客户端测试内容。

当前 Web 测试基于：

- Playwright
- 统一 CLI
- DSL / Hybrid / NL 三种模式

## 适用场景

- Web 冒烟测试
- 页面回归测试
- 表单、搜索、筛选、跳转测试
- 缺陷单转测试草稿
- 探索性 Hybrid 测试

## 环境准备

### 1. 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

## 开箱即用

### 直接运行一个 Web 冒烟用例

```bash
python3 -m agent_test_platform run \
  --case test_cases/examples/web_dsl_smoke.json
```

这个用例会：

1. 打开 `https://example.com`
2. 校验页面里是否包含 `Example Domain`
3. 校验 URL 是否包含 `example.com`

## Web 用例结构

最小可运行示例：

```json
{
  "id": "web-example-home",
  "name": "Web Example Home Smoke",
  "target": "web",
  "mode": "dsl",
  "instruction": "Open Example.com and verify the Example Domain text.",
  "config": {
    "web": "https://example.com",
    "headless": true,
    "window_width": 1440,
    "window_height": 1080
  },
  "steps": [
    {
      "kind": "dsl",
      "action": "navigate",
      "params": {
        "url": "https://example.com"
      }
    }
  ],
  "assertions": [
    {
      "type": "web_text_contains",
      "params": {
        "text": "Example Domain"
      },
      "required": true
    }
  ]
}
```

## Web 常用动作

- `navigate`
- `click_selector`
- `type_selector`
- `select_selector`
- `click_label`
- `type_label`
- `select_label`
- `scroll`
- `go_back`
- `wait`

### 动作说明

`navigate`

```json
{
  "kind": "dsl",
  "action": "navigate",
  "params": {
    "url": "https://example.com/login"
  }
}
```

`click_selector`

```json
{
  "kind": "dsl",
  "action": "click_selector",
  "params": {
    "selector": "#submit"
  }
}
```

`type_selector`

```json
{
  "kind": "dsl",
  "action": "type_selector",
  "params": {
    "selector": "input[name=\"email\"]",
    "text": "alice@example.com"
  }
}
```

`select_selector`

```json
{
  "kind": "dsl",
  "action": "select_selector",
  "params": {
    "selector": "select[name=\"country\"]",
    "option": "China"
  }
}
```

## Web 常用断言

- `web_text_contains`
- `web_url_contains`
- `web_title_contains`
- `web_selector_exists`

示例：

```json
{
  "type": "web_url_contains",
  "params": {
    "text": "/dashboard"
  },
  "required": true,
  "fallback_to_model_judge": false
}
```

## 从缺陷单生成 Web 测试草稿

如果缺陷单描述的是网页操作，建议显式指定 `--target web`：

```bash
python3 -m agent_test_platform draft-from-ticket \
  --target web \
  --text '打开 https://example.com/login，输入账号 alice@example.com，点击登录，验证页面出现 Dashboard' \
  --output test_cases/drafts/web_login_bug.json
```

## Hybrid / AI 模式

当流程一部分稳定、一部分模糊时，可以写成 Hybrid：

```json
{
  "id": "hybrid-bug-ticket-example",
  "name": "Hybrid Bug Ticket Example",
  "target": "web",
  "mode": "hybrid",
  "instruction": "Open the login page, sign in, and verify the dashboard is visible.",
  "config": {
    "web": "https://example.com/login",
    "headless": true
  },
  "steps": [
    {
      "kind": "dsl",
      "action": "navigate",
      "params": {
        "url": "https://example.com/login"
      }
    },
    {
      "kind": "ai",
      "instruction": "Sign in and reach the dashboard.",
      "max_iterations": 8
    }
  ]
}
```

使用 Hybrid / NL 之前，需要先配置 LLM：

```bash
export AGENT_TEST_PLATFORM_API_KEY="..."
export AGENT_TEST_PLATFORM_BASE_URL="https://your-endpoint/v1"
export AGENT_TEST_PLATFORM_MODEL="your-model-name"
```

## 运行结果

默认会输出到：

```text
test_runs/<case-id>/
```

常见产物：

- `result.json`
- `trace.json`
- `report.md`
- `screenshots/`

## 常见问题

### Web 用例跑不起来

优先检查：

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

### 页面依赖登录态怎么办

当前仓库还没有完整的登录态管理方案，建议先把登录流程显式写进用例里，或者后续补统一的 session 管理。

### 什么时候用 selector，什么时候用 label

- 稳定页面、可维护回归场景：优先用 `selector`
- 临时探索、AI 辅助步骤：可以用 `label`
