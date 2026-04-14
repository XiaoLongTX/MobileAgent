# Mobile-Agent-v3.5 保留运行时说明

`Mobile-Agent-v3.5/` 不再是当前仓库的产品主入口，现在只作为统一测试平台的保留运行时/参考层存在。

## 当前保留目录

- `mobile_use/`：Android 设备交互与移动端运行时工具
- `browser_use/`：保留的浏览器 Agent 参考实现
- `web_benchmark/`：Web 自动化相关的 Playwright / 浏览器运行时组件
- `android_world_v3.5/`：AndroidWorld 评测与环境能力

## 已移除目录

以下目录已从主线移除，因为它们不属于统一测试平台主线：

- `computer_use/`
- `grounding_and_kb/`
- `cookbook/`

## 当前使用方式

当前仓库真正的产品代码位于根目录 `agent_test_platform/`。只有在以下场景下才进入本目录：

- 扩展 Android / Web 适配器
- 复用已有运行时工具
- 对齐现有 GUI Agent 的执行行为
