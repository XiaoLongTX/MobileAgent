from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from .base import PlatformAdapter


ELEMENT_SCRIPT = """
() => {
  const isVisible = (el) => {
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return style && style.visibility !== "hidden" && style.display !== "none" &&
      rect.width > 2 && rect.height > 2 &&
      rect.bottom >= 0 && rect.right >= 0 &&
      rect.top <= window.innerHeight && rect.left <= window.innerWidth;
  };

  const uniqueSelector = (el) => {
    if (el.id) return `#${CSS.escape(el.id)}`;
    if (el.getAttribute("data-testid")) return `[data-testid="${el.getAttribute("data-testid")}"]`;
    if (el.getAttribute("name")) return `${el.tagName.toLowerCase()}[name="${el.getAttribute("name")}"]`;
    if (el.getAttribute("aria-label")) return `${el.tagName.toLowerCase()}[aria-label="${el.getAttribute("aria-label")}"]`;
    const parts = [];
    let current = el;
    while (current && current.nodeType === Node.ELEMENT_NODE && parts.length < 5) {
      let part = current.tagName.toLowerCase();
      if (current.classList.length) {
        part += "." + Array.from(current.classList).slice(0, 2).map((v) => CSS.escape(v)).join(".");
      }
      const parent = current.parentElement;
      if (parent) {
        const siblings = Array.from(parent.children).filter((s) => s.tagName === current.tagName);
        if (siblings.length > 1) {
          part += `:nth-of-type(${siblings.indexOf(current) + 1})`;
        }
      }
      parts.unshift(part);
      current = parent;
    }
    return parts.join(" > ");
  };

  const candidates = Array.from(document.querySelectorAll(
    'a, button, input, textarea, select, [role="button"], [role="link"], [role="tab"], [onclick]'
  ));

  return candidates
    .filter(isVisible)
    .slice(0, 120)
    .map((el, index) => {
      const rect = el.getBoundingClientRect();
      const text = (el.innerText || el.textContent || "").trim().replace(/\\s+/g, " ").slice(0, 160);
      const aria = (el.getAttribute("aria-label") || "").trim();
      const placeholder = (el.getAttribute("placeholder") || "").trim();
      return {
        label: index,
        tag: el.tagName.toLowerCase(),
        type: el.getAttribute("type") || "",
        text,
        aria_label: aria,
        placeholder,
        selector: uniqueSelector(el),
        center_x: Math.round(rect.left + rect.width / 2),
        center_y: Math.round(rect.top + rect.height / 2),
        x: Math.round(rect.left),
        y: Math.round(rect.top),
        width: Math.round(rect.width),
        height: Math.round(rect.height)
      };
    });
}
"""


class WebAdapter(PlatformAdapter):
    def __init__(self, config: dict[str, Any], run_dir: Path) -> None:
        super().__init__(config, run_dir)
        self.loop: asyncio.AbstractEventLoop | None = None
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.storage_state_path = run_dir / "web_storage_state.json"
        self.last_elements: list[dict[str, Any]] = []

    def _run(self, coro):
        if not self.loop:
            raise RuntimeError("Web adapter loop has not been initialized.")
        return self.loop.run_until_complete(coro)

    async def _setup_async(self) -> None:
        from playwright.async_api import async_playwright

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=self.config.get("headless", True))
        context_kwargs: dict[str, Any] = {
            "viewport": {
                "width": int(self.config.get("window_width", 1440)),
                "height": int(self.config.get("window_height", 1080)),
            }
        }
        if self.config.get("keep_user_info") and self.storage_state_path.exists():
            context_kwargs["storage_state"] = str(self.storage_state_path)
        self.context = await self.browser.new_context(**context_kwargs)
        self.page = await self.context.new_page()
        await self.page.goto(self.config.get("web", "https://example.com"), wait_until="domcontentloaded")

    def setup(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self._run(self._setup_async())

    async def _snapshot_async(self, path: Path) -> None:
        await self.page.screenshot(path=str(path), full_page=True)

    def snapshot(self, name: str) -> str:
        path = self.screenshot_dir / f"{name}.png"
        self._run(self._snapshot_async(path))
        self.last_screenshot_path = str(path)
        return str(path)

    async def _collect_elements(self) -> list[dict[str, Any]]:
        return await self.page.evaluate(ELEMENT_SCRIPT)

    async def _observe_async(self) -> dict[str, Any]:
        elements = await self._collect_elements()
        self.last_elements = elements
        title = await self.page.title()
        body_text = await self.page.locator("body").inner_text()
        cookies = await self.context.cookies()
        return {
            "platform": "web",
            "url": self.page.url,
            "title": title,
            "text": body_text[:4000],
            "elements": elements,
            "cookies": cookies,
            "screenshot_path": self.last_screenshot_path,
        }

    def observe(self) -> dict[str, Any]:
        return self._run(self._observe_async())

    def _element_by_label(self, label: int | str) -> dict[str, Any]:
        label_value = int(label)
        for element in self.last_elements:
            if int(element["label"]) == label_value:
                return element
        raise ValueError(f"Unknown web element label: {label}")

    async def _execute_async(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        record: dict[str, Any] = {"action": action, "params": dict(params)}
        if action == "navigate":
            await self.page.goto(params["url"], wait_until="domcontentloaded")
        elif action == "click_selector":
            await self.page.locator(params["selector"]).first.click()
            record["selector"] = params["selector"]
        elif action == "type_selector":
            locator = self.page.locator(params["selector"]).first
            if params.get("clear_first", True):
                await locator.fill("")
            await locator.fill(params["text"])
            if params.get("press_enter", False):
                await locator.press("Enter")
            record["selector"] = params["selector"]
        elif action == "select_selector":
            await self.page.locator(params["selector"]).first.select_option(label=params["option"])
            record["selector"] = params["selector"]
        elif action == "scroll":
            delta = int(params.get("amount", 800))
            if params.get("direction", "down") == "up":
                delta = -delta
            await self.page.mouse.wheel(0, delta)
        elif action == "go_back":
            await self.page.go_back(wait_until="domcontentloaded")
        elif action == "wait":
            await asyncio.sleep(float(params.get("seconds", 2)))
        elif action == "click_label":
            element = self._element_by_label(params["label"])
            await self.page.mouse.click(element["center_x"], element["center_y"])
            record["element"] = element
        elif action == "type_label":
            element = self._element_by_label(params["label"])
            await self.page.mouse.click(element["center_x"], element["center_y"])
            await self.page.keyboard.press("Control+A")
            await self.page.keyboard.press("Backspace")
            await self.page.keyboard.type(params["text"])
            if params.get("press_enter", True):
                await self.page.keyboard.press("Enter")
            record["element"] = element
        elif action == "select_label":
            element = self._element_by_label(params["label"])
            await self.page.locator(element["selector"]).first.select_option(label=params["option"])
            record["element"] = element
        else:
            raise ValueError(f"Unsupported web action: {action}")
        await self.page.wait_for_load_state("domcontentloaded")
        record["url_after"] = self.page.url
        return record

    def execute(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        return self._run(self._execute_async(action, params))

    async def _teardown_async(self) -> None:
        if self.context and self.config.get("keep_user_info"):
            await self.context.storage_state(path=str(self.storage_state_path))
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def teardown(self) -> None:
        if self.loop:
            self._run(self._teardown_async())
            self.loop.close()
            self.loop = None
