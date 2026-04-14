# Prompt Template

推荐把用户 prompt 缩成“任务目标 + 提交边界 + Jira 信息”，不要重复 skill 内部流程规则。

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
