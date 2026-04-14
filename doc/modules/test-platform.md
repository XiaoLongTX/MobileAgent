# test-platform 模块代码结构

> 文档更新时间: 2026-04-14 12:10:00 +0800
> 功能描述: 统一手机 App / Web 自动化测试平台主实现
> 所属栈: backend

## 模块概述

`agent_test_platform/` 是当前仓库的主线实现，提供统一 CLI、测试用例 DSL、自然语言草稿生成、Android/Web 适配器、显式断言、模型补充评审和结果报告。

## 代码结构

```text
agent_test_platform/
├── cli.py                          # 统一 CLI 入口
├── types.py                        # TestCase / Step / Assertion 数据模型
├── io_utils.py                     # JSON / YAML 读写
├── llm.py                          # OpenAI 兼容接口客户端
├── platforms/
│   ├── android.py                  # Android ADB 适配器
│   ├── ios.py                      # iOS 预留接口
│   └── web.py                      # Playwright Web 适配器
├── planner/
│   ├── draft.py                    # draft-from-ticket / promote-trace
│   └── runtime.py                  # AI 运行时单步规划
├── runner/
│   └── engine.py                   # 统一执行引擎
├── assertions/
│   ├── explicit.py                 # 显式断言
│   └── model_judge.py              # 模型补充判定
└── reporting/
    └── reporter.py                 # result / report 输出
```

## 关键入口

- `python -m agent_test_platform run --case ...`
- `python -m agent_test_platform draft-from-ticket --text "..."`
- `python -m agent_test_platform promote-trace --trace ...`
- `python -m agent_test_platform replay --result ...`

## 相关文档

- [主文档索引](../CODE_STRUCTURE.md)
