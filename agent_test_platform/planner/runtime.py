from __future__ import annotations

import json
import re
from typing import Any

from ..llm import OpenAICompatibleClient


ANDROID_PROMPT = """# Tools

You are operating an Android app for automated testing.
Return exactly:
Action: ...
<tool_call>{"name":"android_test","arguments":{...}}</tool_call>

Allowed actions:
- click: {"action":"click","x":123,"y":456}
- long_press: {"action":"long_press","x":123,"y":456,"duration_ms":800}
- swipe: {"action":"swipe","x1":100,"y1":500,"x2":100,"y2":200,"duration_ms":800}
- type_text: {"action":"type_text","text":"keyword"}
- system_button: {"action":"system_button","button":"Back|Home|Enter|Menu"}
- open_app: {"action":"open_app","package":"com.example.app"}
- wait: {"action":"wait","seconds":2}
- answer: {"action":"answer","text":"final answer"}

Use one action only.
"""


TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*\})\s*</tool_call>", re.DOTALL)


class RuntimePlanner:
    def __init__(self, llm_client: OpenAICompatibleClient | None = None) -> None:
        self.llm_client = llm_client or OpenAICompatibleClient()

    def configured(self) -> bool:
        return self.llm_client.configured

    def plan_step(
        self,
        target: str,
        instruction: str,
        observation: dict[str, Any],
        history: list[dict[str, Any]],
        screenshot_path: str,
        final_only: bool = False,
    ) -> dict[str, Any]:
        if not self.llm_client.configured:
            raise RuntimeError("Runtime AI execution requires LLM configuration.")
        if target == "android":
            system_prompt = ANDROID_PROMPT
            user_text = self._build_android_user_text(instruction, observation, history, final_only)
        else:
            raise ValueError(f"Unsupported runtime target in mobile_only branch: {target}")
        messages = self.llm_client.build_multimodal_message(system_prompt, user_text, [screenshot_path])
        response = self.llm_client.chat(messages)
        return self.parse_response(response)

    def _build_android_user_text(
        self,
        instruction: str,
        observation: dict[str, Any],
        history: list[dict[str, Any]],
        final_only: bool,
    ) -> str:
        past = "\n".join(
            f"- step {index + 1}: {item['action']} {item.get('summary', '')}".strip()
            for index, item in enumerate(history[-8:])
        ) or "None"
        text = observation.get("visible_text_joined", "")[:2000]
        directive = "必须结束并给出答案。" if final_only else "继续完成测试任务。"
        return (
            f"任务: {instruction}\n"
            f"当前包名: {observation.get('package', '')}\n"
            f"当前页面: {observation.get('activity', '')}\n"
            f"可见文本:\n{text}\n\n"
            f"历史动作:\n{past}\n\n"
            f"{directive}"
        )

    def parse_response(self, response: str) -> dict[str, Any]:
        lines = response.strip().splitlines()
        action_line = ""
        if lines and lines[0].startswith("Action:"):
            action_line = lines[0][len("Action:") :].strip()
        match = TOOL_CALL_RE.search(response)
        if not match:
            raise RuntimeError(f"Failed to parse tool call from model response: {response}")
        payload = json.loads(match.group(1))
        arguments = payload.get("arguments", {})
        return {
            "summary": action_line,
            "tool_name": payload.get("name", ""),
            "action": arguments.get("action"),
            "params": arguments,
            "raw_response": response,
        }
