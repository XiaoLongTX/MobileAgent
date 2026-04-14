# test-cases 模块代码结构

> 文档更新时间: 2026-04-14 12:10:00 +0800
> 功能描述: 示例用例、草稿用例和回归测试入口
> 所属栈: backend

## 模块概述

`test_cases/` 用于承载测试团队的 DSL / Hybrid 用例；`tests/` 用于承载平台自身的单元测试与回归验证。

## 代码结构

```text
test_cases/
└── examples/                       # Android / Web / Hybrid 示例用例

tests/
├── test_assertions.py              # 断言测试
├── test_draft_planner.py           # 缺陷单起草与 trace 提升测试
└── test_runner.py                  # 执行引擎测试
```

## 相关文档

- [主文档索引](../CODE_STRUCTURE.md)
