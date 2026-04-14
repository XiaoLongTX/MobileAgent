# 手机客户端自动化测试指南

这份文档只讲手机客户端自动化测试，不包含 Web 测试内容。

当前手机客户端测试只支持：

- Android：已实现，基于 ADB
- iOS：仅保留接口，暂未实现执行链路

## 适用场景

- Android App 冒烟测试
- Android App 回归测试
- 缺陷复现脚本沉淀
- 稳定路径转 DSL
- 部分探索性 Hybrid 测试

## 环境准备

### 1. 安装 Python 依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

### 2. 安装并验证 ADB

确保你本机已安装 ADB，并完成手机 USB 调试设置。

先检查设备连接：

```bash
adb devices
```

如果能看到设备序列号，说明可以继续。

### 3. 推荐安装 ADB Keyboard

如果测试中涉及输入中文或任意文本，建议在 Android 设备里安装并启用 `ADB Keyboard`。

## 开箱即用

### 直接运行一个 Android 冒烟用例

```bash
python3 -m agent_test_platform run \
  --case test_cases/examples/android_dsl_smoke.json
```

这个用例会：

1. 打开系统设置
2. 校验页面中是否出现 `Wi-Fi`

## Android 用例结构

一个最小可运行示例：

```json
{
  "id": "android-settings-search",
  "name": "Android Settings Search Smoke",
  "target": "android",
  "mode": "dsl",
  "instruction": "Open Android Settings and verify Wi-Fi is visible.",
  "config": {
    "adb_path": "adb"
  },
  "steps": [
    {
      "kind": "dsl",
      "action": "open_app",
      "params": {
        "package": "com.android.settings"
      }
    }
  ],
  "assertions": [
    {
      "type": "android_text_contains",
      "params": {
        "text": "Wi-Fi"
      },
      "required": true
    }
  ]
}
```

## Android 常用动作

- `open_app`
- `tap`
- `tap_text`
- `tap_description`
- `tap_resource_id`
- `type_text`
- `swipe`
- `long_press`
- `system_button`
- `wait`

### 动作说明

`open_app`

```json
{
  "kind": "dsl",
  "action": "open_app",
  "params": {
    "package": "com.android.settings"
  }
}
```

`tap_text`

```json
{
  "kind": "dsl",
  "action": "tap_text",
  "params": {
    "text": "登录"
  }
}
```

`type_text`

```json
{
  "kind": "dsl",
  "action": "type_text",
  "params": {
    "text": "alice@example.com"
  }
}
```

`system_button`

```json
{
  "kind": "dsl",
  "action": "system_button",
  "params": {
    "button": "Back"
  }
}
```

## Android 常用断言

- `android_text_contains`
- `android_package_is`
- `android_activity_contains`

示例：

```json
{
  "type": "android_text_contains",
  "params": {
    "text": "提交成功"
  },
  "required": true,
  "fallback_to_model_judge": true
}
```

## 从缺陷单生成手机客户端测试草稿

如果你的缺陷单描述的是 App 操作，建议显式指定 `--target android`：

```bash
python3 -m agent_test_platform draft-from-ticket \
  --target android \
  --text '打开设置，进入 Wi‑Fi 页面，验证能看到可用网络列表' \
  --output test_cases/drafts/android_wifi_bug.json
```

## Hybrid / AI 模式

当流程里有模糊步骤时，可以把某一步写成 AI step：

```json
{
  "kind": "ai",
  "instruction": "登录并进入个人中心页面。",
  "max_iterations": 8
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
- `ui/`

## 常见问题

### Android 用例运行失败

优先检查：

```bash
adb devices
```

### 文本输入无效

通常是设备没有安装或启用 `ADB Keyboard`。

### iOS 能不能直接跑？

现在还不行。当前仓库只有 iOS 适配器接口，没有真正的执行实现。
