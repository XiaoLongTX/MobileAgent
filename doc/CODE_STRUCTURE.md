# 项目代码结构文档

> 文档更新时间: 2026-04-14 12:10:00 +0800
> 项目类型: backend

## 模块索引

| 模块名称 | 文档路径 | 功能描述 |
|----------|----------|----------|
| test-platform | `doc/modules/test-platform.md` | 统一手机 App / Web 自动化测试平台主实现 |
| retained-runtime | `doc/modules/retained-runtime.md` | 保留的 Mobile-Agent-v3.5 运行时能力 |
| test-cases | `doc/modules/test-cases.md` | 示例用例、草稿用例和平台回归测试 |

## 项目结构概览

```text
MobileAgent/
├── agent_test_platform/          # 统一测试平台主实现
├── test_cases/                   # DSL / Hybrid 用例
├── tests/                        # 平台自身单元测试
├── Mobile-Agent-v3.5/
│   ├── mobile_use/               # Android 运行时能力
│   ├── browser_use/              # Web agent 参考实现
│   ├── web_benchmark/            # Playwright / 浏览器运行时组件
│   └── android_world_v3.5/       # AndroidWorld 评测能力
├── doc/                          # 结构文档
├── .skill/                       # 项目启用的共享技能
├── .personal-skill/              # 个人私有技能
└── .ai-bootstrap/                # bootstrap 元数据
```

## 推荐阅读入口

- `README.md`
- `agent_test_platform/cli.py`
- `agent_test_platform/runner/engine.py`
- `agent_test_platform/platforms/android.py`
- `agent_test_platform/platforms/web.py`

## 按功能分类

### 核心模块

- [test-platform](./modules/test-platform.md)
- [retained-runtime](./modules/retained-runtime.md)

### 支撑模块

- [test-cases](./modules/test-cases.md)

## 更新日志

| 日期 | 更新内容 |
|------|----------|
| 2026-04-14 | 仓库收敛为统一手机 App / Web 自动化测试平台，补齐主线代码、测试与结构文档 |
