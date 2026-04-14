from __future__ import annotations

from pathlib import Path
from typing import Any

from ..types import AssertionSpec


def _contains(haystack: str, needle: str) -> bool:
    return needle.strip().lower() in haystack.strip().lower()


def evaluate_assertions(assertions: list[AssertionSpec], observation: dict[str, Any]) -> list[dict[str, Any]]:
    results = []
    for assertion in assertions:
        passed = False
        detail = ""
        params = assertion.params
        if assertion.type == "android_text_contains":
            text = params["text"]
            passed = any(_contains(candidate, text) for candidate in observation.get("visible_text", []))
            detail = f"Expected Android text: {text}"
        elif assertion.type == "android_package_is":
            expected = params["package"]
            passed = observation.get("package") == expected
            detail = f"Expected package: {expected}"
        elif assertion.type == "android_activity_contains":
            text = params["text"]
            passed = _contains(observation.get("activity", ""), text)
            detail = f"Expected activity contains: {text}"
        elif assertion.type == "web_text_contains":
            text = params["text"]
            passed = _contains(observation.get("text", ""), text)
            detail = f"Expected page text: {text}"
        elif assertion.type == "web_url_contains":
            text = params["text"]
            passed = _contains(observation.get("url", ""), text)
            detail = f"Expected URL contains: {text}"
        elif assertion.type == "web_title_contains":
            text = params["text"]
            passed = _contains(observation.get("title", ""), text)
            detail = f"Expected title contains: {text}"
        elif assertion.type == "web_selector_exists":
            selector = params["selector"]
            selectors = {item.get("selector") for item in observation.get("elements", [])}
            passed = selector in selectors
            detail = f"Expected selector exists: {selector}"
        elif assertion.type == "file_exists":
            expected = Path(params["path"])
            passed = expected.exists()
            detail = f"Expected file exists: {expected}"
        else:
            detail = f"Unsupported assertion type: {assertion.type}"

        results.append(
            {
                "type": assertion.type,
                "passed": passed,
                "required": assertion.required,
                "fallback_to_model_judge": assertion.fallback_to_model_judge,
                "detail": detail,
                "params": assertion.params,
                "description": assertion.description,
            }
        )
    return results
