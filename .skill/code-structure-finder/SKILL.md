---
name: code-structure-finder
description: 当用户想要查找某个功能代码、理解代码结构、定位模块边界、补齐或维护 doc/CODE_STRUCTURE.md 文档时使用。适用于前端、后端、Android、iOS、Flutter、React Native 等项目。会先检查已有结构文档，再按项目栈搜索源码，并维护 doc/ 目录下的结构文档。
---

# Code Structure Finder

## Overview

此技能用于两个场景：

1. 用户想快速知道某个功能、模块、页面、接口、服务在哪里
2. 项目需要建立或更新 `doc/CODE_STRUCTURE.md` 与 `doc/modules/*.md`

默认先读文档，文档不足时再搜索源码，最后补全文档。

## Workflow

### Execution Mode

默认执行模式为“定位 + 文档落盘”：

- 只要触发本 skill，就必须执行到文档维护完成后才算结束
- 仅当用户明确要求“只定位、不写文档”时，才允许跳过文档更新
- 若跳过文档更新，回复里必须写明“跳过原因 + 用户原话摘录”

### Step 1: Read Existing Structure Docs

优先检查：

1. `AI_CONTEXT.md`
2. `AGENTS.md`
3. `doc/CODE_STRUCTURE.md`
4. `doc/modules/*.md`

如果已有文档足够回答问题，优先基于文档回答，并用源码抽样校验。

### Step 2: Detect Project Stack

先识别项目大类，再决定搜索策略：

- `frontend`
- `backend`
- `android`
- `ios`
- `flutter`
- `react-native`
- `unknown`

如果项目里同时存在多个栈，优先围绕用户问题相关的那一层搜索。

### Step 3: Search By Stack

搜索时优先使用快速文件/文本搜索工具。

#### Frontend

优先查看：

- `src/`
- `app/`
- `pages/`
- `components/`
- `hooks/`
- `stores/`
- `services/`
- `api/`

重点搜索：

- 页面名
- 路由名
- 组件名
- hook 名
- API 调用名

#### Backend

优先查看：

- `src/`
- `cmd/`
- `internal/`
- `pkg/`
- `controllers/`
- `routes/`
- `handlers/`
- `services/`
- `repositories/`
- `models/`

重点搜索：

- 路由
- controller / handler
- service
- repository / dao
- schema / model

#### Android

优先查看：

- `settings.gradle`
- `app/build.gradle`
- `app/src/main/AndroidManifest.xml`
- `app/src/main/java/`
- `app/src/main/kotlin/`
- `features/`
- `core/`

重点搜索：

- `Activity`
- `Fragment`
- `ViewModel`
- `Repository`
- `Manager`
- `UseCase`

#### iOS

优先查看：

- `*.xcodeproj`
- `*.xcworkspace`
- `Package.swift`
- `Podfile`
- `Sources/`
- `Modules/`
- `Features/`

重点搜索：

- `ViewController`
- `ViewModel`
- `Coordinator`
- `Service`
- `Repository`

#### Flutter / React Native

优先查看：

- `lib/`
- `android/`
- `ios/`
- `src/`
- `screens/`
- `widgets/`
- `services/`

重点搜索：

- 页面
- 状态管理
- 路由
- 原生桥接

### Step 4: Summarize Structure

定位代码后，至少整理出：

- 模块或子系统
- 目录路径
- 关键文件
- 核心类/组件/服务
- 入口或调用链

### Step 5: Maintain Docs (Required By Default)

默认必须执行文档维护；当文档缺失或过时时至少执行：

1. 确保存在 `doc/` 和 `doc/modules/`
2. 创建或更新 `doc/CODE_STRUCTURE.md`
3. 为相关模块创建或更新 `doc/modules/{module}.md`
4. 更新文档中的日期与模块索引

对于“仅查询功能位置”的请求，也要至少同步：

1. 在 `doc/CODE_STRUCTURE.md` 模块索引补充或校正该模块入口
2. 在对应 `doc/modules/{module}.md` 补充关键路径/关键符号/入口链路

### Step 6: Completion Gate (Must Pass Before Reply)

回复用户前必须自检全部通过：

1. 代码定位结果已给出（模块、路径、关键文件、入口）
2. 文档已落盘（至少 `doc/CODE_STRUCTURE.md` 或 `doc/modules/{module}.md` 有变更）
3. 回复中已列出“本次写入了哪些文档”
4. 若未写文档，已给出用户明确授权的跳过依据

## Documentation Rules

### Main Index

主索引文件位置固定为：

- `doc/CODE_STRUCTURE.md`

参考模板：

- `assets/index_template.md`

### Module Docs

模块文档位置固定为：

- `doc/modules/{module-name}.md`

参考模板：

- `assets/module_template.md`

## Output Expectations

回答用户时优先给出：

```text
功能位置
- 模块:
- 路径:
- 文件:
- 关键符号:

结构说明
- 上游入口:
- 核心职责:
- 相关文件:
```

如果顺手补了文档，要说明更新了哪些结构文档。

默认不允许“只回答路径，不落盘文档”。

## Path Rules

- 所有源码路径使用相对项目根目录路径
- 结构文档统一放在 `doc/`
- 不要假设项目一定是 Android
- 不要把平台特定目录写死到通用结论里
