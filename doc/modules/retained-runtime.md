# retained-runtime 模块代码结构

> 文档更新时间: 2026-04-14 12:10:00 +0800
> 功能描述: 保留的 Mobile-Agent-v3.5 运行时能力
> 所属栈: backend

## 模块概述

当前仓库只保留 `Mobile-Agent-v3.5` 中与统一测试平台直接相关的目录，作为可复用运行时与参考实现。

## 代码结构

```text
Mobile-Agent-v3.5/
├── mobile_use/                     # Android 设备控制、截图与 VLM 消息构建
└── android_world_v3.5/             # AndroidWorld 评测与环境能力
```

## 关键入口

- `Mobile-Agent-v3.5/mobile_use/utils.py`
- `Mobile-Agent-v3.5/android_world_v3.5`

## 相关文档

- [主文档索引](../CODE_STRUCTURE.md)
