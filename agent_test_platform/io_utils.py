from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .types import TestCase


def load_data_file(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    content = file_path.read_text(encoding="utf-8")
    if file_path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise RuntimeError("YAML support requires PyYAML to be installed.") from exc
        return yaml.safe_load(content)
    return json.loads(content)


def dump_data_file(path: str | Path, payload: dict[str, Any]) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if file_path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise RuntimeError("YAML support requires PyYAML to be installed.") from exc
        file_path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return
    file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_test_case(path: str | Path) -> TestCase:
    file_path = Path(path)
    return TestCase.from_dict(load_data_file(file_path), source_path=str(file_path))


def save_test_case(path: str | Path, case: TestCase) -> None:
    dump_data_file(path, case.to_dict())
