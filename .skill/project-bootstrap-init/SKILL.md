---
name: project-bootstrap-init
description: 当用户要求在当前项目根目录拉取或更新公司 skill 仓库，并执行 project-bootstrap-init 初始化或同步升级流程时使用。此技能负责把公司 skill 仓库放到项目内、安装或同步默认共享 skill、识别项目栈、生成或补齐 AI_CONTEXT.md、AGENTS.md、doc/、.ai-bootstrap/ 等标准文件，并在项目已初始化时安全升级共享 skill，同时保留 .personal-skill/ 作为个人私有技能目录。
---

# Project Bootstrap Init

## Overview

这个技能用于“真正初始化项目 AI 环境”，同时也负责已初始化项目的共享 skill 同步升级。

推荐用户在全新项目里直接输入这段提示词：

`请在当前项目根目录先拉取或更新 git@gitlab.ihuayue.cn:bianxiaolong/company-skills.git 到 .ai-bootstrap/company-skills，然后读取 .ai-bootstrap/company-skills/common/project-bootstrap-init/SKILL.md，并严格按其中流程初始化或同步当前项目 AI 工作环境。`

等价的短提示词可以是：

`请执行 project-bootstrap-init，自动完成当前项目的 AI 环境初始化或共享 skill 同步升级。`

重复执行同一条提示词时，默认行为固定为：

1. 先同步 `.ai-bootstrap/company-skills` 到最新版本
2. 再读取其中最新的 `common/project-bootstrap-init/SKILL.md`
3. 最后根据当前项目状态自动进入 `init mode` 或 `upgrade mode`

统一目标：

1. 拉取或更新项目内的公司 skill 仓库
2. 从拉下来的仓库继续执行 bootstrap 流程
3. 安装或同步默认通用 skill
4. 识别项目大类
5. 生成或补齐项目级 AI 标准文件
6. 建立或维护 `.ai-bootstrap/` 元数据目录
7. 保留 `.personal-skill/` 作为个人私有技能区

## Inputs

优先从这些位置读取初始化信息：

1. 当前项目根目录
2. `.skill/bootstrap-source.txt`
3. `.ai-bootstrap/company-skills`
4. `AI_CONTEXT.md`
5. `AGENTS.md`
6. 项目构建入口和源码目录

共享 skill 仓库默认配置：

- `.ai-bootstrap/company-skills`
- `git@gitlab.ihuayue.cn:bianxiaolong/company-skills.git`

对于全新项目：

- 默认认为当前项目根目录还没有 `company-skills`
- 应先完成仓库拉取，再读取并执行本 skill
- 不要求用户预先安装本 skill

如果本地共享 skill 仓库不存在：

- 直接把仓库拉到 `.ai-bootstrap/company-skills`
- 不要猜测用户本机的绝对路径
- 优先使用项目内仓库完成后续初始化
- 拉取完成后，立即从 `.ai-bootstrap/company-skills/common/project-bootstrap-init/SKILL.md` 继续执行

如果本地共享 skill 仓库已存在且是 git 仓库：

- 执行快进更新，保持与远程一致
- 更新失败时说明原因，不要静默忽略
- 如果运行环境限制了网络或 `.git` 写入，主动申请执行 `git clone` / `git pull` 所需权限

## Initialization Workflow

### Mode Detection

先判断当前项目属于哪种模式：

1. 如果 `.ai-bootstrap/project-profile.yaml` 不存在，进入 `init mode`
2. 如果 `.ai-bootstrap/project-profile.yaml` 已存在，进入 `upgrade mode`

模式规则：

- `init mode`：面向全新项目，允许创建完整标准文件集
- `upgrade mode`：面向已初始化项目，默认只同步共享 skill、补齐缺失文件、更新元数据，不做全量重建

### Step 1: Prepare Shared Skill Repo

先准备项目内共享 skill 仓库：

- 确保 `.ai-bootstrap/` 存在
- 如果 `.ai-bootstrap/company-skills/.git` 不存在，则从 `git@gitlab.ihuayue.cn:bianxiaolong/company-skills.git` 克隆
- 如果 `.ai-bootstrap/company-skills/.git` 已存在，则执行快进更新
- 读取 `.ai-bootstrap/company-skills/common/project-bootstrap-init/SKILL.md`，并继续执行本技能的剩余流程
- 将实际源路径写入 `.skill/bootstrap-source.txt`
- 不要把任何脚本复制到项目根目录

### Step 2: Install Bootstrap Skill And Default Shared Skill

从项目内已拉取的公司技能源安装：

- `common/project-bootstrap-init` -> `.skill/project-bootstrap-init/`
- `common/code-structure-finder` -> `.skill/code-structure-finder/`
- `common/jira-bugfix-helper` -> `.skill/jira-bugfix-helper/`

执行要求：

- `init mode` 下，目标目录已存在时，保守覆盖对应 skill 文件
- `upgrade mode` 下，先判断本地是否修改过对应共享 skill，再决定是否覆盖
- 不删除其他无关 skill
- 同步维护 `.skill/manifest.yaml`
- `.skill/manifest.yaml` 至少包含 `project-bootstrap-init`、`code-structure-finder` 与 `jira-bugfix-helper`
- 初始化完成后，要在结果汇报中明确说明 `jira-bugfix-helper` 已安装到项目 `.skill/`

#### Upgrade Rules For Shared Skills

当进入 `upgrade mode` 时，对默认共享 skill 使用以下规则：

1. 如果 `.skill/{skill-name}` 不存在，则直接补装
2. 如果 `.skill/{skill-name}` 存在，且未发现本地修改，则同步为最新版本
3. 如果 `.skill/{skill-name}` 存在，且发现本地修改，则不要自动覆盖，改为在升级结果中明确列出“跳过升级的 skill”
4. `.personal-skill/` 下任何内容都不参与覆盖或同步
5. 如果 `.skill/manifest.yaml` 中已移除了某个默认 skill，不要强行恢复，除非用户明确要求恢复默认安装

本地修改判断原则：

1. 优先比较 `.skill/{skill-name}` 与 `.ai-bootstrap/company-skills/common/{skill-name}` 的文件差异
2. 若当前 skill 的安装信息已记录在 `.ai-bootstrap/skills.lock.yaml`，也要结合 lock 信息判断该 skill 是否已被本地修改
3. 无法可靠判断时，默认视为“可能有本地修改”，不要强覆盖

### Step 3: Detect Project Stack

识别当前项目属于哪一类：

- `android`
- `ios`
- `flutter`
- `react-native`
- `frontend`
- `backend`
- `unknown`

参考信号：

- Android: `settings.gradle`、`AndroidManifest.xml`
- iOS: `*.xcodeproj`、`*.xcworkspace`、`Podfile`
- Flutter: `pubspec.yaml` + `lib/main.dart`
- React Native: `package.json` + `android/` + `ios/`
- Frontend: `package.json` + `src/` / `app/`
- Backend: `go.mod`、`pom.xml`、`pyproject.toml`、`Cargo.toml`

### Step 4: Create Standard Project Files

初始化后，项目应至少包含：

- `AI_CONTEXT.md`
- `AGENTS.md`
- `doc/CODE_STRUCTURE.md`
- `doc/modules/`
- `.skill/manifest.yaml`
- `.personal-skill/.gitkeep`
- `.ai-bootstrap/project-profile.yaml`
- `.ai-bootstrap/skills.lock.yaml`
- `.ai-bootstrap/init-report.md`

当进入 `upgrade mode` 时：

- 缺失文件要补齐
- 已存在文件默认不重写
- 只有在用户明确要求“重建文档”或“刷新标准文件”时，才允许整体重写已有文件

### Step 5: Populate Project Metadata

生成 `project-profile.yaml` 时至少记录：

- `project_name`
- `primary_stack`
- `generated_at`
- `detected_signals`
- `recommended_entry_files`

生成 `skills.lock.yaml` 时至少记录：

- `project-bootstrap-init`
- `code-structure-finder`
- `jira-bugfix-helper`

并记录：

- `source_root`
- `source_path`
- `installed_at`
- `synced_at`
- `source_commit`
- `installed_commit`
- `local_modified`

### Step 6: Build AI Context Files

`AI_CONTEXT.md` 必须覆盖：

- Required Workflow
- Source Priority
- Project Summary
- Directory Map
- Recommended Reading Order
- What To Cover When Explaining The Project
- Working Rules
- AI Runtime Directories
- Enabled Skills

`AGENTS.md` 必须覆盖：

- First-Step Rule
- Repository Identity
- Behavior Rules
- Suggested Entry Files
- Source Priority

当进入 `upgrade mode` 时：

- 默认只补齐缺失段落或缺失文件
- 不主动覆盖用户已维护的项目描述、模块说明、约定内容
- 如果发现标准结构严重缺失，可在结果中建议用户执行一次“刷新标准文件”

## Skill Manifest Rules

`.skill/manifest.yaml` 至少声明：

- `project-bootstrap-init`
- `code-structure-finder`
- `jira-bugfix-helper`

格式保持简单：

```yaml
enabled_skills:
  - name: project-bootstrap-init
    source: common/project-bootstrap-init
  - name: code-structure-finder
    source: common/code-structure-finder
  - name: jira-bugfix-helper
    source: common/jira-bugfix-helper
```

如果 `.skill/manifest.yaml` 已存在：

- 只补齐缺失项
- 保留用户已有其他 skill 声明

## Personal Skill Rules

- 始终保留 `.personal-skill/`
- 不自动写入任何公司级 skill 到 `.personal-skill/`
- 不覆盖用户已有私有内容

## Output Expectations

完成后，向用户说明：

- 当前执行的是 `init mode` 还是 `upgrade mode`
- 识别出的项目类型
- 共享仓库拉取到了哪里
- 安装或同步了哪些通用 skill
- 哪些 skill 因本地修改被跳过
- 创建或补齐了哪些标准文件
- 下一步应该让 AI 从哪些文件开始读
- 用户下次在全新项目里仍然只需要输入同一段提示词

## Path Rules

- 共享 skill 安装到 `.skill/`
- 共享 skill 源仓库放在 `.ai-bootstrap/company-skills/`
- 个人 skill 保留在 `.personal-skill/`
- 元数据统一放 `.ai-bootstrap/`
- 文档统一放 `doc/`
- 不要依赖用户机器上的固定绝对路径
- 不要要求用户把 shell 脚本复制进各个项目
