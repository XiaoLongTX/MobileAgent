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


WEB_PROMPT = """# Tools

You are operating a web page for automated testing.
Return exactly:
Action: ...
<tool_call>{"name":"web_test","arguments":{...}}</tool_call>

Allowed actions:
- click_label: {"action":"click_label","label":3}
- type_label: {"action":"type_label","label":5,"text":"keyword","press_enter":true}
- select_label: {"action":"select_label","label":2,"option":"Option Text"}
- scroll: {"action":"scroll","direction":"up|down","amount":800}
- navigate: {"action":"navigate","url":"https://example.com"}
- go_back: {"action":"go_back"}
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
        elif target == "web":
            system_prompt = WEB_PROMPT
            user_text = self._build_web_user_text(instruction, observation, history, final_only)
        else:
            raise ValueError(f"Unsupported runtime target: {target}")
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

    def _build_web_user_text(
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
        elements = observation.get("elements", [])[:40]
        element_lines = []
        for element in elements:
            label = element["label"]
            desc = " | ".join(
                value for value in [element.get("tag", ""), element.get("text", ""), element.get("aria_label", ""), element.get("placeholder", "")]
                if value
            )
            element_lines.append(f"{label}: {desc}")
        directive = "必须结束并给出答案。" if final_only else "继续完成测试任务。"
        return (
            f"任务: {instruction}\n"
            f"当前 URL: {observation.get('url', '')}\n"
            f"当前标题: {observation.get('title', '')}\n"
            f"可交互元素:\n" + ("\n".join(element_lines) or "None") + "\n\n"
            f"页面文本摘要:\n{observation.get('text', '')[:1500]}\n\n"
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
