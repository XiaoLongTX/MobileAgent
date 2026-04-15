from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .io_utils import load_test_case, save_test_case
from .llm import OpenAICompatibleClient
from .planner import build_case_from_ticket, promote_trace_to_case
from .runner import RunEngine
from .types import TestCase


class ToolAdapterError(Exception):
    """Base error for tool adapter failures."""


class UnknownToolError(ToolAdapterError):
    """Raised when a tool name is not registered."""


class InvalidArgumentsError(ToolAdapterError):
    """Raised when tool arguments do not match the declared schema."""


@dataclass
class ToolDefinition:
    name: str
    title: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], dict[str, Any]]

    def as_mcp_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.input_schema,
            "outputSchema": self.output_schema,
        }


def _default_case_id(text: str) -> str:
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in text[:40]).strip("-")
    slug = "-".join(part for part in slug.split("-") if part)
    return slug or "draft-case"


def _coerce_path(path: str | None) -> str:
    if not path:
        return ""
    return str(Path(path).expanduser().resolve())


def _serialize_text(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def _validate_arguments(arguments: dict[str, Any], schema: dict[str, Any]) -> None:
    if schema.get("type") != "object":
        return
    if not isinstance(arguments, dict):
        raise InvalidArgumentsError("Tool arguments must be a JSON object.")

    properties = schema.get("properties", {})
    required = schema.get("required", [])
    additional = schema.get("additionalProperties", True)

    for name in required:
        if name not in arguments:
            raise InvalidArgumentsError(f"Missing required argument: {name}")

    if additional is False:
        unknown = sorted(set(arguments) - set(properties))
        if unknown:
            raise InvalidArgumentsError(f"Unknown arguments: {', '.join(unknown)}")

    for name, value in arguments.items():
        definition = properties.get(name)
        if not definition:
            continue
        expected_type = definition.get("type")
        if expected_type == "string" and not isinstance(value, str):
            raise InvalidArgumentsError(f"Argument '{name}' must be a string.")
        if expected_type == "boolean" and not isinstance(value, bool):
            raise InvalidArgumentsError(f"Argument '{name}' must be a boolean.")
        if expected_type == "object" and not isinstance(value, dict):
            raise InvalidArgumentsError(f"Argument '{name}' must be an object.")
        if expected_type == "array" and not isinstance(value, list):
            raise InvalidArgumentsError(f"Argument '{name}' must be an array.")


class ToolAdapter:
    def __init__(self, engine_factory: Callable[[], RunEngine] = RunEngine) -> None:
        self.engine_factory = engine_factory
        self._tools = {
            tool.name: tool
            for tool in [
                self._build_list_example_cases_tool(),
                self._build_run_test_case_tool(),
                self._build_draft_case_tool(),
                self._build_promote_trace_tool(),
                self._build_replay_result_tool(),
            ]
        }

    def list_tools(self) -> list[dict[str, Any]]:
        return [tool.as_mcp_dict() for tool in self._tools.values()]

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        tool = self._tools.get(name)
        if not tool:
            raise UnknownToolError(f"Unknown tool: {name}")
        payload = arguments or {}
        _validate_arguments(payload, tool.input_schema)
        result = tool.handler(payload)
        return {
            "content": [
                {
                    "type": "text",
                    "text": _serialize_text(result),
                }
            ],
            "structuredContent": result,
            "isError": False,
        }

    def _build_list_example_cases_tool(self) -> ToolDefinition:
        return ToolDefinition(
            name="list_example_cases",
            title="List Example Cases",
            description="List built-in example test cases that can be executed directly.",
            input_schema={
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
            output_schema={
                "type": "object",
                "properties": {
                    "cases": {
                        "type": "array",
                    }
                },
                "required": ["cases"],
            },
            handler=self._list_example_cases,
        )

    def _build_run_test_case_tool(self) -> ToolDefinition:
        return ToolDefinition(
            name="run_test_case",
            title="Run Test Case",
            description=(
                "Run a saved mobile-app case file or an inline case object. "
                "Provide either case_path or case."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "case_path": {"type": "string"},
                    "case": {"type": "object"},
                    "output_dir": {"type": "string"},
                },
                "additionalProperties": False,
            },
            output_schema={
                "type": "object",
                "properties": {
                    "passed": {"type": "boolean"},
                    "summary": {"type": "string"},
                    "output_dir": {"type": "string"},
                    "result_path": {"type": "string"},
                    "trace_path": {"type": "string"},
                    "report_path": {"type": "string"},
                    "case_id": {"type": "string"},
                    "target": {"type": "string"},
                    "mode": {"type": "string"},
                },
                "required": [
                    "passed",
                    "summary",
                    "output_dir",
                    "result_path",
                    "trace_path",
                    "report_path",
                    "case_id",
                    "target",
                    "mode",
                ],
            },
            handler=self._run_test_case,
        )

    def _build_draft_case_tool(self) -> ToolDefinition:
        return ToolDefinition(
            name="draft_case_from_ticket",
            title="Draft Case From Ticket",
            description=(
                "Convert a mobile-app bug ticket or natural-language test description into "
                "a draft DSL or hybrid case. Save to output_path if provided."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "case_id": {"type": "string"},
                    "case_name": {"type": "string"},
                    "target": {"type": "string"},
                    "output_path": {"type": "string"},
                    "enable_llm": {"type": "boolean"},
                },
                "required": ["text"],
                "additionalProperties": False,
            },
            output_schema={
                "type": "object",
                "properties": {
                    "saved_to": {"type": "string"},
                    "case": {"type": "object"},
                },
                "required": ["saved_to", "case"],
            },
            handler=self._draft_case_from_ticket,
        )

    def _build_promote_trace_tool(self) -> ToolDefinition:
        return ToolDefinition(
            name="promote_trace_to_case",
            title="Promote Trace To Case",
            description=(
                "Convert a successful trace.json into a reusable DSL case draft. "
                "Save to output_path if provided."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "trace_path": {"type": "string"},
                    "case_id": {"type": "string"},
                    "case_name": {"type": "string"},
                    "output_path": {"type": "string"},
                },
                "required": ["trace_path", "case_id"],
                "additionalProperties": False,
            },
            output_schema={
                "type": "object",
                "properties": {
                    "saved_to": {"type": "string"},
                    "case": {"type": "object"},
                },
                "required": ["saved_to", "case"],
            },
            handler=self._promote_trace_to_case,
        )

    def _build_replay_result_tool(self) -> ToolDefinition:
        return ToolDefinition(
            name="replay_test_result",
            title="Replay Test Result",
            description="Replay a previous result.json or run directory and execute the same saved case again.",
            input_schema={
                "type": "object",
                "properties": {
                    "result_path": {"type": "string"},
                    "output_dir": {"type": "string"},
                },
                "required": ["result_path"],
                "additionalProperties": False,
            },
            output_schema={
                "type": "object",
                "properties": {
                    "passed": {"type": "boolean"},
                    "summary": {"type": "string"},
                    "output_dir": {"type": "string"},
                    "result_path": {"type": "string"},
                    "trace_path": {"type": "string"},
                    "report_path": {"type": "string"},
                    "case_id": {"type": "string"},
                    "target": {"type": "string"},
                    "mode": {"type": "string"},
                },
                "required": [
                    "passed",
                    "summary",
                    "output_dir",
                    "result_path",
                    "trace_path",
                    "report_path",
                    "case_id",
                    "target",
                    "mode",
                ],
            },
            handler=self._replay_test_result,
        )

    def _list_example_cases(self, _arguments: dict[str, Any]) -> dict[str, Any]:
        root = Path("test_cases") / "examples"
        cases = []
        if root.exists():
            for path in sorted(root.glob("*.*")):
                cases.append(
                    {
                        "name": path.stem,
                        "path": str(path.resolve()),
                    }
                )
        return {"cases": cases}

    def _run_test_case(self, arguments: dict[str, Any]) -> dict[str, Any]:
        case_path = arguments.get("case_path", "")
        case_payload = arguments.get("case")
        if bool(case_path) == bool(case_payload):
            raise InvalidArgumentsError("Provide exactly one of 'case_path' or 'case'.")

        if case_path:
            case = load_test_case(case_path)
        else:
            if not isinstance(case_payload, dict):
                raise InvalidArgumentsError("Argument 'case' must be a case object.")
            case = TestCase.from_dict(case_payload)

        run_output = arguments.get("output_dir", "")
        payload = self.engine_factory().run_case(case, run_output or None)
        output_dir = Path(payload["output_dir"]).resolve()
        return self._summarize_run_payload(payload, output_dir)

    def _draft_case_from_ticket(self, arguments: dict[str, Any]) -> dict[str, Any]:
        ticket_text = arguments["text"]
        case_id = arguments.get("case_id") or _default_case_id(ticket_text)
        enable_llm = arguments.get("enable_llm", True)
        case = build_case_from_ticket(
            ticket_text,
            case_id=case_id,
            case_name=arguments.get("case_name", ""),
            target=arguments.get("target") or None,
            llm_client=OpenAICompatibleClient() if enable_llm else None,
        )
        output_path = arguments.get("output_path", "")
        saved_to = ""
        if output_path:
            save_test_case(output_path, case)
            saved_to = _coerce_path(output_path)
        return {
            "saved_to": saved_to,
            "case": case.to_dict(),
        }

    def _promote_trace_to_case(self, arguments: dict[str, Any]) -> dict[str, Any]:
        case = promote_trace_to_case(
            arguments["trace_path"],
            arguments["case_id"],
            arguments.get("case_name", ""),
        )
        output_path = arguments.get("output_path", "")
        saved_to = ""
        if output_path:
            save_test_case(output_path, case)
            saved_to = _coerce_path(output_path)
        return {
            "saved_to": saved_to,
            "case": case.to_dict(),
        }

    def _replay_test_result(self, arguments: dict[str, Any]) -> dict[str, Any]:
        result_path = Path(arguments["result_path"])
        if result_path.is_dir():
            result_path = result_path / "result.json"

        payload = json.loads(result_path.read_text(encoding="utf-8"))
        case_path = payload["case"].get("source_path") or payload["case"].get("metadata", {}).get("replay_case_path", "")
        if not case_path:
            raise InvalidArgumentsError(
                "Replay requires a result produced from a saved case file with source_path metadata."
            )

        replay_case = load_test_case(case_path)
        replay_output = arguments.get("output_dir", "")
        if not replay_output:
            replay_output = str(Path(payload["output_dir"]).parent / f"{Path(payload['output_dir']).name}-replay")

        replay_payload = self.engine_factory().run_case(replay_case, replay_output)
        output_dir = Path(replay_payload["output_dir"]).resolve()
        return self._summarize_run_payload(replay_payload, output_dir)

    def _summarize_run_payload(self, payload: dict[str, Any], output_dir: Path) -> dict[str, Any]:
        return {
            "passed": bool(payload["passed"]),
            "summary": payload.get("summary", ""),
            "output_dir": str(output_dir),
            "result_path": str((output_dir / "result.json").resolve()),
            "trace_path": str((output_dir / "trace.json").resolve()),
            "report_path": str((output_dir / "report.md").resolve()),
            "case_id": payload["case"]["id"],
            "target": payload["case"]["target"],
            "mode": payload["case"]["mode"],
        }
