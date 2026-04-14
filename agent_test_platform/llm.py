from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def _image_to_data_url(image_path: str | Path) -> str:
    raw = Path(image_path).read_bytes()
    encoded = base64.b64encode(raw).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


class OpenAICompatibleClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: int = 60,
    ) -> None:
        self.api_key = api_key or os.environ.get("AGENT_TEST_PLATFORM_API_KEY") or os.environ.get("API_KEY")
        self.base_url = base_url or os.environ.get("AGENT_TEST_PLATFORM_BASE_URL") or os.environ.get("BASE_URL")
        self.model = model or os.environ.get("AGENT_TEST_PLATFORM_MODEL") or os.environ.get("MODEL")
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    def chat(self, messages: list[dict[str, Any]], temperature: float = 0.0, max_tokens: int = 2048) -> str:
        if not self.configured:
            raise RuntimeError(
                "LLM is not configured. Set AGENT_TEST_PLATFORM_API_KEY, "
                "AGENT_TEST_PLATFORM_BASE_URL and AGENT_TEST_PLATFORM_MODEL."
            )

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url=self.base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"LLM request failed: {exc.code} {detail}") from exc

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"Unexpected LLM response: {data}")
        message = choices[0].get("message", {})
        content = message.get("content", "")
        if isinstance(content, list):
            parts = []
            for item in content:
                if item.get("type") == "text":
                    parts.append(item.get("text", ""))
            return "\n".join(part for part in parts if part)
        return str(content)

    def build_multimodal_message(
        self,
        system_prompt: str,
        user_text: str,
        image_paths: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        content: list[dict[str, Any]] = [{"type": "text", "text": user_text}]
        for image_path in image_paths or []:
            content.append({"type": "image_url", "image_url": {"url": _image_to_data_url(image_path)}})
        return [
            {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
            {"role": "user", "content": content},
        ]
