from __future__ import annotations

from typing import Any

from ..llm import OpenAICompatibleClient


def maybe_run_model_judge(
    assertion_results: list[dict[str, Any]],
    observation: dict[str, Any],
    instruction: str,
    screenshot_path: str,
    llm_client: OpenAICompatibleClient | None = None,
) -> dict[str, Any] | None:
    candidates = [item for item in assertion_results if not item["passed"] and item["fallback_to_model_judge"]]
    if not candidates:
        return None

    client = llm_client or OpenAICompatibleClient()
    if not client.configured:
        return {
            "ran": False,
            "passed": False,
            "reason": "Model judge skipped because no LLM configuration was provided.",
        }

    prompt = (
        "你是自动化测试评审器。请根据任务、最终页面状态和失败断言，判断任务是否总体完成。"
        "输出 JSON：{\"passed\": true|false, \"reason\": \"...\"}\n\n"
        f"任务: {instruction}\n"
        f"最终状态: {observation}\n"
        f"失败断言: {candidates}"
    )
    messages = client.build_multimodal_message("只输出 JSON。", prompt, [screenshot_path] if screenshot_path else [])
    response = client.chat(messages)
    import json

    payload = json.loads(response)
    return {
        "ran": True,
        "passed": bool(payload.get("passed", False)),
        "reason": payload.get("reason", ""),
    }
