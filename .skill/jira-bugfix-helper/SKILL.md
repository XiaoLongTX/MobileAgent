---
name: jira-bugfix-helper
description: 当用户提供 Jira bug 信息，希望结合当前项目代码分析问题、定位代码、直接推进修复，并在用户确认后再执行 bugfix 文档、commit、push、GitLab commit 评论回写时使用。适用于“先修复、后确认提交”的 Jira bugfix 协作流程，以及需要把关键追问和修复经验沉淀到本地文档的场景。
---

# Jira Bugfix Helper

## Overview

这个技能用于处理从 Jira issue 到代码修复提交的完整协作流程，默认分成两个阶段：

1. 分析/修复阶段
2. 提交阶段

默认策略是：

- 先基于当前项目代码最大化排查并直接修复
- 修复完成后先输出简短结论
- 除非用户明确确认，否则不执行 `git add`、`git commit`、`git push`、评论 commit 等提交流程

如果用户显式要求“先不要提交”或“修完先等我确认”，必须停在提交阶段之前。

## Supported Inputs

优先识别两类输入：

### Structured Fields

- `issue_key`
- `summary`
- `description`
- `project`
- `issue_url`
- `影响版本`
- `所属团队`

### Raw Jira Text

用户也可能直接粘贴 Jira 文本。先从文本里提取上述字段。

如果 `issue_key`、`summary`、`issue_url` 缺失，优先补问；其他字段缺失可先进入分析，但要明确哪些信息仍未知。

## Workflow

### Phase 1: Analyze And Drive The Fix

先做这些事：

1. 复述 bug 核心现象
2. 标出平台范围、严重度线索、影响范围和缺失信息
3. 根据项目约定定位代码
4. 判断是否能直接开始修复，还是需要进一步信息

### Phase 1.1: Ground In Project Context

在做 broad search 或代码修改前，先读：

1. `AI_CONTEXT.md`
2. `AGENTS.md`
3. `doc/CODE_STRUCTURE.md`

如果问题明显落在某个模块，也要补读对应的 `doc/modules/*.md`。

### Phase 1.2: Locate Code With Existing Structure Guidance

定位代码时，复用现有 `code-structure-finder` 的工作方式：

1. 先看已有结构文档
2. 再按当前项目栈搜索相关模块、入口、关键类、调用链
3. 输出至少这些结果：
   - 模块
   - 路径
   - 关键文件
   - 关键符号
   - 上游入口或调用链

如果用户明确要求“查找某个页面/功能/服务代码”，优先按 `code-structure-finder` 的回答格式给出定位结论。

### Phase 1.3: Stop And Ask Gate

出现以下任一情况时，必须先向用户提问，不得直接修改代码：

1. 存在两个以上修复路径，且不同修法会改变业务行为、用户感知或默认策略
2. 缺少复现条件，且改动涉及核心链路、缓存、并发、状态机、性能优化策略
3. 需要日志、截图、录屏、账号条件、灰度状态、接口返回差异等信息才能区分根因
4. 可能影响数据口径、埋点、协议兼容、接口行为或跨端一致性
5. 当前只能给出“猜测性修复”，且无法提供可信的最小验证方式

触发提问门后，输出必须包含：

1. 当前判断
2. 为什么还不能安全修改
3. 最多 3 个高价值问题
4. 每个问题将影响哪项修复决策

### Phase 1.4: Ask Only High-Value Questions

当信息不足以可靠修复时，只提最多 3 个高价值问题，优先级如下：

1. 稳定复现路径或操作步骤
2. 出现版本、机型、系统、账号、网络环境
3. 日志、截图、录屏、性能指标、埋点、崩溃栈

不要泛泛追问，也不要把能从代码里确认的问题丢给用户。

### Phase 1.5: Repair Collaboration Style

在分析或修复过程中：

- 先总结判断，再给出下一步动作
- 如果原因尚不确定，要明确列出当前假设
- 如果改动风险较高，要先说明影响面
- 如果已经能修复，就直接推进代码修复，不要停在纯分析
- 在用户未要求提交前，不执行提交阶段动作

### Phase 1.6: Fix Completion Gate

只有同时满足以下条件，才算“修复完成”，可以向用户汇报结果并等待下一步确认：

1. 已给出问题理解
2. 已给出定位结论
3. 已完成代码修改，或已明确说明为什么当前无法安全修改
4. 已完成最小验证，或已明确说明验证受限的原因
5. 已列出涉及的关键文件
6. 已明确停在 `git commit`、`git push`、commit 评论回写之前，等待用户确认

### Phase 1.7: Capture Local Experience

如果用户补充的信息直接改变了定位判断、根因判断或修复方案，必须把经验沉淀到本地文档。

优先更新：

1. 项目根目录 `doc/BUGFIX_MEMORY.md`
2. 若项目已有模块化文档体系，也可同步更新 `doc/modules/*.md`

记录格式参考：

- `references/bugfix-memory-template.md`

经验沉淀至少包含：

1. 触发信号
2. 关键追问
3. 用户补充的关键信息
4. 该信息为什么改变了修复判断
5. 最终根因
6. 最终修复
7. 下次遇到类似问题时的优先检查项

## Phase 2: Submit The Fix

只有当用户明确要求提交修复代码，或明确确认继续执行提交动作时，才进入这一阶段。

执行顺序固定为：

1. 生成 `bugfix/{issue_key}.md`
2. 生成固定格式 commit message
3. 执行 `git add`、`git commit`、`git push`
4. 读取当前 commit SHA
5. 尝试发送 GitLab commit 评论
6. 若评论失败，输出可直接发送的评论文案

### Step 2.1: Create Bugfix Summary File

项目根目录若不存在 `bugfix/`，默认创建。

文件名固定：

- `bugfix/{issue_key}.md`

文档固定包含以下段落：

1. 问题概述
2. 定位结论
3. 修复结论
4. 代码改动
5. 测试建议
6. 风险与后续建议

如果某部分暂时为空，也要明确写出“未补充”或“待验证”，不要省略段落。

### Step 2.2: Commit Message Template

commit message 固定使用下面的格式：

```text
ID：{issue_key}
链接：{issue_url}

标题：{summary}
```

不要追加无关前缀或额外说明，除非用户明确要求。

### Step 2.3: Push And Resolve Commit Info

push 完成后，读取当前 commit SHA，用于后续评论。

如果 push 失败：

- 明确给出失败原因
- 不伪造“已提交”或“已评论”的状态
- 在可行时给出下一步建议

## GitLab Commit Comment Strategy

默认支持双模式：自动评论 + 退化输出。

### Auto Comment Mode

优先使用以下信息推导 GitLab API 请求：

1. 从 `git remote get-url origin` 或 `git remote -v` 推导 GitLab host 与项目路径
2. API Base 默认使用 `https://{gitlab-host}/api/v4`
3. 若存在 `GITLAB_API_BASE`，优先使用它
4. token 默认读取 `GITLAB_TOKEN`

评论目标是 commit comment，不是 MR comment。

### Fallback Mode

以下任一情况发生时，直接退化为输出评论文案：

- 未提供 `GITLAB_TOKEN`
- 无法解析 GitLab host 或项目路径
- API 请求失败
- 当前环境不允许联网或权限不足

退化时必须：

1. 说明未自动评论的原因
2. 输出一段可直接发送的评论正文
3. 评论正文至少包含：
   - 修复结论
   - 代码改动
   - 测试建议
4. 评论正文必须使用真实换行，不要输出字面量 `\n`

### Comment Body Format

无论是自动评论还是退化输出，评论正文都优先整理成 Jira 可直接粘贴的纯文本格式：

```text
修复结论：{fix_summary}

代码改动：{code_change_summary}

测试建议：{test_suggestion}
```

要求：

- 各段之间保留一个空行
- 不要把多段正文压成单行
- 不要返回带转义的 `\n` 文本
- 如果某一段内容较长，仍保持同一段自然换行，不改成 JSON 或转义字符串

## Output Expectations

### Analysis Stage Output

优先按这个结构输出：

```text
问题理解
- 核心现象:
- 影响范围:
- 当前缺口:

当前假设
- 最可信判断:
- 待验证点:

代码定位
- 模块:
- 路径:
- 文件:
- 关键符号:
- 调用链:

修复动作
- 已修改:
- 已验证:

下一步
- 是否需要用户补充:
- 是否已停在提交前:
```

### Submit Stage Output

提交阶段至少说明：

- 生成了哪个 `bugfix/{issue_key}.md`
- commit message 使用了什么标题
- 是否成功 push
- 是否成功评论 commit
- 若评论失败，已输出 Jira 可直接粘贴的评论文案

## Prompt Contract

推荐用户输入尽量简短，只包含：

1. 任务目标
2. 提交边界
3. Jira 字段

不要把 skill 内部流程规则重复堆到每次 prompt 中。推荐模板参考：

- `references/prompt-template.md`

## README Alignment Rule

`README.md` 是给人的帮助文档。更新本 skill 时，要确保 `README.md` 与本文件在以下方面保持一致：

- 两阶段工作流
- 输入字段定义
- Stop And Ask Gate
- Fix Completion Gate
- 本地经验沉淀规则
- 提交触发条件
- `bugfix/{issue_key}.md` 输出格式
- commit message 模板
- GitLab 评论双模式策略
- Jira 友好的评论正文格式

## Path Rules

- 公共 skill 源码放在 `common/jira-bugfix-helper/`
- 安装到项目时，按项目约定放到 `.skill/` 或 `.personal-skill/`
- `bugfix` 文档固定放在目标项目根目录的 `bugfix/`
- 本地经验文档优先放在目标项目根目录 `doc/BUGFIX_MEMORY.md`
- 不在 skill 中写死个人 token、项目 ID 或固定 API URL
