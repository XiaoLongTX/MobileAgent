from __future__ import annotations

from pathlib import Path
from typing import Any

from .base import PlatformAdapter


class IOSAdapter(PlatformAdapter):
    def __init__(self, config: dict[str, Any], run_dir: Path) -> None:
        super().__init__(config, run_dir)

    def setup(self) -> None:
        raise NotImplementedError(
            "iOS adapter is a reserved interface for a future Appium + WebDriverAgent integration."
        )

    def snapshot(self, name: str) -> str:
        raise NotImplementedError("iOS snapshot is not implemented yet.")

    def execute(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("iOS execution is not implemented yet.")

    def observe(self) -> dict[str, Any]:
        raise NotImplementedError("iOS observation is not implemented yet.")

    def teardown(self) -> None:
        return
