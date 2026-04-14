from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..llm import OpenAICompatibleClient
from ..types import AssertionSpec, StepSpec, TestCase


def _split_ticket(text: str) -> list[str]:
    text = text.replace("\r\n", "\n")
    lines = [line.strip("-* \t") for line in text.splitlines() if line.strip()]
    if len(lines) >= 2:
        return lines
    chunks = re.split(r"[。；;\n]|然后|接着|并且", text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def _guess_target(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ["http://", "https://", "网页", "web", "浏览器", "url", "页面"]):
        return "web"
    return "android"


def _extract_url(text: str) -> str:
    match = re.search(r"https?://[^\s]+", text)
    return match.group(0) if match else ""


def _heuristic_steps(target: str, chunks: list[str]) -> tuple[list[StepSpec], list[AssertionSpec]]:
    steps: list[StepSpec] = []
    assertions: list[AssertionSpec] = []
    for chunk in chunks:
        lowered = chunk.lower()
        if target == "web" and ("http://" in lowered or "https://" in lowered or "打开" in chunk and "页面" in chunk):
            url = _extract_url(chunk)
            if url:
                steps.append(StepSpec(kind="dsl", action="navigate", params={"url": url}, name="open-page"))
                continue
        if any(token in chunk for token in ["点击", "点开", "打开"]) and '"' in chunk:
            quoted = re.findall(r'"([^"]+)"', chunk)
            if target == "android" and quoted:
                steps.append(StepSpec(kind="dsl", action="tap_text", params={"text": quoted[0]}, name="tap-text"))
                continue
            if target == "web" and quoted:
                steps.append(StepSpec(kind="ai", instruction=chunk, max_iterations=4, name="click-ui"))
                continue
        if any(token in chunk for token in ["输入", "搜索", "填写"]):
            quoted = re.findall(r'"([^"]+)"', chunk)
            if quoted:
                if target == "android":
                    steps.append(StepSpec(kind="dsl", action="type_text", params={"text": quoted[0]}, name="type-text"))
                else:
                    steps.append(StepSpec(kind="ai", instruction=chunk, max_iterations=4, name="type-ui"))
                continue
        if any(token in chunk for token in ["显示", "出现", "看到", "包含", "跳转", "进入", "校验", "验证"]):
            quoted = re.findall(r'"([^"]+)"', chunk)
            if quoted:
                if target == "android":
                    assertions.append(
                        AssertionSpec(
                            type="android_text_contains",
                            params={"text": quoted[0]},
                            required=True,
                            fallback_to_model_judge=True,
                            description=chunk,
                        )
                    )
                else:
                    assertions.append(
                        AssertionSpec(
                            type="web_text_contains",
                            params={"text": quoted[0]},
                            required=True,
                            fallback_to_model_judge=True,
                            description=chunk,
                        )
                    )
                continue
        steps.append(StepSpec(kind="ai", instruction=chunk, max_iterations=6, name="ai-step"))
    return steps, assertions


def build_case_from_ticket(
    ticket_text: str,
    case_id: str,
    case_name: str = "",
    target: str | None = None,
    llm_client: OpenAICompatibleClient | None = None,
) -> TestCase:
    resolved_target = target or _guess_target(ticket_text)
    chunks = _split_ticket(ticket_text)

    if llm_client and llm_client.configured:
        try:
            schema_prompt = (
                "将下面的缺陷单或测试描述转成自动化测试草稿。"
                "输出 JSON，字段为 target, mode, instruction, steps, assertions。"
                "steps 内每项字段只允许 kind, action, params, instruction, max_iterations, name。"
                "assertions 内每项字段只允许 type, params, required, fallback_to_model_judge, description。\n\n"
                f"{ticket_text}"
            )
            response = llm_client.chat(
                [
                    {"role": "system", "content": "你是自动化测试用例起草助手，只输出 JSON。"},
                    {"role": "user", "content": schema_prompt},
                ]
            )
            import json

            payload = json.loads(response)
            return TestCase.from_dict(
                {
                    "id": case_id,
                    "name": case_name or case_id,
                    "target": payload.get("target", resolved_target),
                    "mode": payload.get("mode", "hybrid"),
                    "instruction": payload.get("instruction", ticket_text),
                    "steps": payload.get("steps", []),
                    "assertions": payload.get("assertions", []),
                    "metadata": {
                        "source": "draft-from-ticket",
                        "draft_strategy": "llm",
                    },
                }
            )
        except Exception:
            pass

    steps, assertions = _heuristic_steps(resolved_target, chunks)
    return TestCase(
        id=case_id,
        name=case_name or case_id,
        target=resolved_target,
        mode="hybrid" if any(step.kind == "ai" for step in steps) else "dsl",
        instruction=ticket_text,
        steps=steps,
        assertions=assertions,
        metadata={
            "source": "draft-from-ticket",
            "draft_strategy": "heuristic",
            "dsl_promotion_rule": "repeated-flow-3-times",
        },
    )


def promote_trace_to_case(trace_path: str | Path, case_id: str, case_name: str = "") -> TestCase:
    import json

    payload = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    target = payload["target"]
    promoted_steps: list[StepSpec] = []
    promoted_assertions: list[AssertionSpec] = []

    for item in payload.get("steps", []):
        if not item.get("success", False):
            continue
        locator = item.get("stable_locator")
        action = item.get("action")
        if target == "android":
            if locator and locator.get("resource_id"):
                promoted_steps.append(
                    StepSpec(kind="dsl", action="tap_resource_id", params={"resource_id": locator["resource_id"]}, name="promoted-tap")
                )
            elif locator and locator.get("text"):
                promoted_steps.append(
                    StepSpec(kind="dsl", action="tap_text", params={"text": locator["text"]}, name="promoted-tap")
                )
            elif action == "type_text":
                promoted_steps.append(StepSpec(kind="dsl", action="type_text", params=item.get("params", {}), name="promoted-type"))
        elif target == "web":
            selector = (locator or {}).get("selector")
            if selector and action in {"click_label", "click_selector"}:
                promoted_steps.append(StepSpec(kind="dsl", action="click_selector", params={"selector": selector}, name="promoted-click"))
            elif selector and action in {"type_label", "type_selector"}:
                params = {"selector": selector, "text": item.get("params", {}).get("text", "")}
                promoted_steps.append(StepSpec(kind="dsl", action="type_selector", params=params, name="promoted-type"))

    if payload.get("final_observation"):
        observation = payload["final_observation"]
        if target == "android" and observation.get("visible_text"):
            promoted_assertions.append(
                AssertionSpec(
                    type="android_text_contains",
                    params={"text": observation["visible_text"][0]},
                    required=False,
                    fallback_to_model_judge=True,
                    description="Promoted from final observation",
                )
            )
        if target == "web" and observation.get("title"):
            promoted_assertions.append(
                AssertionSpec(
                    type="web_title_contains",
                    params={"text": observation["title"]},
                    required=False,
                    fallback_to_model_judge=True,
                    description="Promoted from final page title",
                )
            )

    return TestCase(
        id=case_id,
        name=case_name or case_id,
        target=target,
        mode="dsl",
        instruction=payload.get("instruction", ""),
        steps=promoted_steps,
        assertions=promoted_assertions,
        metadata={
            "source": "promote-trace",
            "trace_path": str(trace_path),
        },
    )
