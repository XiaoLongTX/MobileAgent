from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class PlatformAdapter(ABC):
    def __init__(self, config: dict[str, Any], run_dir: Path) -> None:
        self.config = config
        self.run_dir = run_dir
        self.screenshot_dir = run_dir / "screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.last_screenshot_path: str = ""

    @abstractmethod
    def setup(self) -> None:
        pass

    @abstractmethod
    def snapshot(self, name: str) -> str:
        pass

    @abstractmethod
    def execute(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def observe(self) -> dict[str, Any]:
        pass

    @abstractmethod
    def teardown(self) -> None:
        pass
