from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


SUPPORTED_TARGETS = {"android", "ios", "web"}
SUPPORTED_MODES = {"dsl", "nl", "hybrid"}
SUPPORTED_STEP_KINDS = {"dsl", "ai"}


@dataclass
class StepSpec:
    kind: str
    action: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    instruction: str = ""
    max_iterations: int = 8
    name: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "StepSpec":
        kind = data.get("kind", "dsl")
        if kind not in SUPPORTED_STEP_KINDS:
            raise ValueError(f"Unsupported step kind: {kind}")
        return cls(
            kind=kind,
            action=data.get("action"),
            params=dict(data.get("params", {})),
            instruction=data.get("instruction", ""),
            max_iterations=int(data.get("max_iterations", 8)),
            name=data.get("name", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "action": self.action,
            "params": self.params,
            "instruction": self.instruction,
            "max_iterations": self.max_iterations,
            "name": self.name,
        }


@dataclass
class AssertionSpec:
    type: str
    params: dict[str, Any] = field(default_factory=dict)
    required: bool = True
    fallback_to_model_judge: bool = False
    description: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AssertionSpec":
        return cls(
            type=data["type"],
            params=dict(data.get("params", {})),
            required=bool(data.get("required", True)),
            fallback_to_model_judge=bool(data.get("fallback_to_model_judge", False)),
            description=data.get("description", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "params": self.params,
            "required": self.required,
            "fallback_to_model_judge": self.fallback_to_model_judge,
            "description": self.description,
        }


@dataclass
class TestCase:
    id: str
    name: str
    target: str
    mode: str
    instruction: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    preconditions: list[StepSpec] = field(default_factory=list)
    steps: list[StepSpec] = field(default_factory=list)
    assertions: list[AssertionSpec] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    source_path: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any], source_path: str = "") -> "TestCase":
        target = data["target"]
        mode = data["mode"]
        if target not in SUPPORTED_TARGETS:
            raise ValueError(f"Unsupported target: {target}")
        if mode not in SUPPORTED_MODES:
            raise ValueError(f"Unsupported mode: {mode}")
        return cls(
            id=data["id"],
            name=data.get("name", data["id"]),
            target=target,
            mode=mode,
            instruction=data.get("instruction", ""),
            config=dict(data.get("config", {})),
            preconditions=[StepSpec.from_dict(item) for item in data.get("preconditions", [])],
            steps=[StepSpec.from_dict(item) for item in data.get("steps", [])],
            assertions=[AssertionSpec.from_dict(item) for item in data.get("assertions", [])],
            artifacts=dict(data.get("artifacts", {})),
            metadata=dict(data.get("metadata", {})),
            source_path=source_path,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "target": self.target,
            "mode": self.mode,
            "instruction": self.instruction,
            "config": self.config,
            "preconditions": [item.to_dict() for item in self.preconditions],
            "steps": [item.to_dict() for item in self.steps],
            "assertions": [item.to_dict() for item in self.assertions],
            "artifacts": self.artifacts,
            "metadata": self.metadata,
            "source_path": self.source_path,
        }

    def suggested_output_dir(self) -> Path:
        root = self.artifacts.get("root", "test_runs")
        return Path(root) / self.id
