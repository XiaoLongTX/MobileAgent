# Jira Bugfix Helper

## Skill 简介

`jira-bugfix-helper` 是一个面向 Jira bug 修复场景的公共 skill，用来承接从“贴 issue 信息”到“分析定位、直接修复、等待提交确认、整理 bugfix 文档、生成或发送 commit 评论”的整条链路。

它适合团队内统一使用：先从 Jira 复制关键字段给 AI，让 AI 结合当前项目代码先分析、定位并尽量直接修复；只有在用户明确要求“提交修复代码”或确认继续后，才进入提交阶段。

## 适用场景

适合这些请求：

- 帮我分析这个 Jira bug
- 根据 issue 信息定位对应代码
- 先修复 bug，但先不要提交代码
- 请提交这个 bug 的修复代码
- 修好后先停在 commit 前等我确认
- 帮我整理 bugfix 总结
- 给这个 commit 生成评论内容，或者自动发到 GitLab

## 推荐输入模板

建议尽量按下面的格式粘贴 Jira 信息：

```text
issue_key：DYDX-14393
summary：dreame书城滑动查看栏目，明显会有一些卡顿感，相对于短剧项目，网文这块的卡顿指数都是高。包括ios和Android。希望查下原因，能优化一下。
description：未提供
project：Dreame-阅读线
issue_url：http://jira.stary.ltd/browse/DYDX-14393
影响版本：不跟版需求、线上问题
所属团队：iOS
```

如果你只有一段 Jira 原文，也可以直接贴，skill 会先尝试抽取字段。

## 标准 Jira 示例

### 只分析，不提交

```text
帮我分析这个 bug，先不要提交代码。
issue_key：DYDX-14393
summary：dreame书城滑动查看栏目，明显会有一些卡顿感，相对于短剧项目，网文这块的卡顿指数都是高。包括ios和Android。希望查下原因，能优化一下。
description：未提供
project：Dreame-阅读线
issue_url：http://jira.stary.ltd/browse/DYDX-14393
影响版本：不跟版需求、线上问题
所属团队：iOS
```

### 分析完成后进入提交

```text
请提交这个 bug 的修复代码。
issue_key：DYDX-14393
summary：dreame书城滑动查看栏目，明显会有一些卡顿感，相对于短剧项目，网文这块的卡顿指数都是高。包括ios和Android。希望查下原因，能优化一下。
issue_url：http://jira.stary.ltd/browse/DYDX-14393
```

## 工作流程说明

这个 skill 固定分成两个阶段：

1. 分析/修复阶段
2. 提交阶段

### 阶段 1：分析/修复

这个阶段会做这些事：

- 解析你提供的 Jira 信息
- 先总结 bug 现象、影响范围、当前缺失信息
- 先读 `AI_CONTEXT.md`、`AGENTS.md`、`doc/CODE_STRUCTURE.md`
- 借助 `code-structure-finder` 的思路定位模块、入口、关键文件、调用链
- 能直接修复时优先推进代码修改
- 不能安全修改时，先触发提问门槛，再向你补问少量高价值问题

### 什么时候必须先问

出现以下任一情况，skill 必须先问，不能直接猜改：

- 不同修法会改变业务行为或用户感知
- 缺少复现条件，且改动涉及核心链路、缓存、并发、状态机、性能策略
- 需要日志、截图、录屏、账号条件、灰度状态或接口返回差异才能区分根因
- 可能影响数据口径、埋点、协议兼容、接口行为或跨端一致性
- 当前只能给出猜测性修复，且无法给出可信验证方式

如果信息不够，skill 只会追问最多 3 个高价值问题，例如：

- 稳定复现步骤
- 出现版本、机型、系统、网络环境
- 日志、截图、录屏、性能指标

### 修复完成的判定

只有满足以下条件，skill 才会认为“修复完成”，并停在提交前等待你确认：

- 已给出问题理解
- 已给出定位结论
- 已完成代码修改，或说明为什么当前无法安全修改
- 已完成最小验证，或说明验证受限原因
- 已列出关键文件
- 已明确不继续执行 commit / push / 评论回写

### 阶段 2：提交

只有当你明确说出类似下面的话，skill 才会进入提交阶段：

- “请提交这个 bug 的修复代码”
- “可以帮我提交这次修复了”
- “把这个 bug 修复提交上去”

## “仅分析，不提交”说明

如果你只想先定位和修复，不想立刻提交，直接说：

- “帮我分析这个 bug，先不要提交代码”
- “先修复，别 commit”

在这种情况下，skill 不会执行：

- `git add`
- `git commit`
- `git push`
- GitLab commit 评论

## “提交修复代码”后会自动做什么

一旦进入提交阶段，skill 会按固定顺序执行：

1. 在项目根目录创建或复用 `bugfix/`
2. 生成 `bugfix/{issue_key}.md`
3. 使用固定格式生成 commit message
4. 提交并 push 到 GitLab
5. 读取当前 commit SHA
6. 尝试给该 commit 发送评论
7. 如果自动评论失败，改为输出可直接发送的评论正文

## 本地经验沉淀

如果你补充的信息直接改变了定位结论、根因判断或修复方案，skill 必须把经验写入本地文档。

优先更新：

- `doc/BUGFIX_MEMORY.md`

推荐记录这些内容：

- 触发信号
- 关键追问
- 用户补充的关键信息
- 该信息为什么改变了修复判断
- 最终根因
- 最终修复
- 下次类似问题的优先检查项

## 输出物说明

### 1. bugfix 文档

文件路径固定为：

- `bugfix/{issue_key}.md`

文档固定包含：

- 问题概述
- 定位结论
- 修复结论
- 代码改动
- 测试建议
- 风险与后续建议

### 2. commit message

固定格式如下：

```text
ID：{issue_key}
链接：{issue_url}

标题：{summary}
```

### 3. commit 评论内容

默认会整理成 Jira 可直接粘贴的 3 段：

- 修复结论
- 代码改动
- 测试建议

推荐格式如下：

```text
修复结论：{fix_summary}

代码改动：{code_change_summary}

测试建议：{test_suggestion}
```

注意：

- 使用真实换行和空行分段
- 不要输出字面量 `\n`
- 这段正文应该能直接复制到 Jira 评论里展示

## GitLab 评论自动化说明

skill 支持两种模式：

### 自动评论模式

如果环境里有这些信息，skill 会优先尝试自动评论：

- `origin` remote 可解析出 GitLab 项目路径
- 存在 `GITLAB_TOKEN`
- 可访问 GitLab API

可选配置：

- `GITLAB_API_BASE`

如果未设置，默认按 `origin` 对应 host 推导 `https://{gitlab-host}/api/v4`。

### 退化模式

如果没有 token、无法联网、API 失败，或者当前环境权限不足，skill 不会卡住提交流程，而是：

- 说明为什么没有自动评论
- 直接输出一段 Jira 可直接粘贴的评论正文

## 常见缺失信息清单

如果你希望 AI 更快定位问题，建议尽量补充这些信息：

- 稳定复现步骤
- 影响版本
- 平台和端类型
- 机型与系统版本
- 账号条件或内容条件
- 日志、截图、录屏
- 崩溃栈或性能指标

## 安装位置说明

作为公共 skill，本仓库中的源码位置是：

- `common/jira-bugfix-helper/`

安装到具体项目时，可以按项目约定放到：

- `.skill/jira-bugfix-helper/`
- 或 `.personal-skill/jira-bugfix-helper/`

本地经验文档建议放在项目根目录：

- `doc/BUGFIX_MEMORY.md`

## 推荐用法

最推荐的调用方式是：

```text
请使用 $jira-bugfix-helper 处理这个 Jira bug。

目标：
先结合当前项目代码定位并直接修复。修复完成后，只输出简短结论，并停在提交前等待确认。

提交边界：
未经我明确确认，不要执行 git commit、git push、commit 评论回写。

Jira 信息：
issue_key：{issue_key}
summary：{summary}
description：{description}
project：{project}
issue_url：{issue_url}
fix_version：{fix_version}
team：{team}
requirement：{requirement}

修复完成后仅输出：
- 问题理解
- 定位结论
- 修复结论
- 涉及的关键文件

最后追加一句：
“是否继续执行 git commit、git push，以及 commit 评论回写？”
```

如果团队里会频繁从 Jira 复制 issue 信息，这个 skill 可以直接承接固定输入格式，减少每次重新解释上下文的成本。
