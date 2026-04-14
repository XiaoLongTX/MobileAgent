from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..assertions import evaluate_assertions, maybe_run_model_judge
from ..platforms import AndroidAdapter, IOSAdapter, WebAdapter
from ..planner import RuntimePlanner
from ..reporting import write_markdown_report
from ..types import StepSpec, TestCase


class RunEngine:
    def __init__(self, planner: RuntimePlanner | None = None) -> None:
        self.planner = planner or RuntimePlanner()

    def _build_adapter(self, case: TestCase, run_dir: Path):
        if case.target == "android":
            return AndroidAdapter(case.config, run_dir)
        if case.target == "web":
            return WebAdapter(case.config, run_dir)
        if case.target == "ios":
            return IOSAdapter(case.config, run_dir)
        raise ValueError(f"Unsupported target: {case.target}")

    def run_case(self, case: TestCase, output_dir: str | Path | None = None) -> dict[str, Any]:
        run_dir = Path(output_dir or case.suggested_output_dir())
        run_dir.mkdir(parents=True, exist_ok=True)

        adapter = self._build_adapter(case, run_dir)
        trace_steps: list[dict[str, Any]] = []
        final_observation: dict[str, Any] = {}
        model_judge = None
        passed = False
        summary = ""

        try:
            adapter.setup()
            self._run_step_list(case.preconditions, adapter, trace_steps, phase="precondition")

            if case.mode == "dsl":
                self._run_step_list(case.steps, adapter, trace_steps, phase="step")
            elif case.mode == "nl":
                self._run_ai_instruction(case, adapter, trace_steps, case.instruction, max_iterations=case.config.get("max_iterations", 8))
            else:
                for step in case.steps:
                    if step.kind == "dsl":
                        self._run_step(step, adapter, trace_steps, phase="step")
                    else:
                        self._run_ai_instruction(case, adapter, trace_steps, step.instruction or case.instruction, max_iterations=step.max_iterations)

            adapter.snapshot("final")
            final_observation = adapter.observe()
            assertion_results = evaluate_assertions(case.assertions, final_observation)

            required_failures = [item for item in assertion_results if item["required"] and not item["passed"]]
            model_judge = maybe_run_model_judge(
                assertion_results,
                final_observation,
                case.instruction,
                final_observation.get("screenshot_path", ""),
            )
            passed = not required_failures
            if required_failures:
                summary = f"{len(required_failures)} required assertions failed."
            elif model_judge and model_judge.get("ran") and not model_judge.get("passed"):
                passed = False
                summary = model_judge.get("reason", "Model judge marked the run as failed.")
            else:
                summary = "All required assertions passed."

            payload = {
                "case": case.to_dict(),
                "passed": passed,
                "summary": summary,
                "assertions": assertion_results,
                "model_judge": model_judge,
                "trace": {
                    "target": case.target,
                    "instruction": case.instruction,
                    "steps": trace_steps,
                    "final_observation": final_observation,
                },
                "output_dir": str(run_dir),
            }
            (run_dir / "trace.json").write_text(json.dumps(payload["trace"], ensure_ascii=False, indent=2), encoding="utf-8")
            (run_dir / "result.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            write_markdown_report(run_dir / "report.md", payload)
            return payload
        finally:
            try:
                adapter.teardown()
            except Exception:
                pass

    def _run_step_list(self, steps: list[StepSpec], adapter, trace_steps: list[dict[str, Any]], phase: str) -> None:
        for step in steps:
            self._run_step(step, adapter, trace_steps, phase=phase)

    def _run_step(self, step: StepSpec, adapter, trace_steps: list[dict[str, Any]], phase: str) -> None:
        shot = adapter.snapshot(f"{phase}_{len(trace_steps) + 1}_before")
        observation = adapter.observe()
        record = adapter.execute(step.action or "", step.params)
        adapter.snapshot(f"{phase}_{len(trace_steps) + 1}_after")
        trace_steps.append(
            {
                "phase": phase,
                "kind": step.kind,
                "action": step.action,
                "params": step.params,
                "instruction": step.instruction,
                "success": True,
                "screenshot": shot,
                "observation_summary": self._summarize_observation(observation),
                "stable_locator": self._extract_locator(record),
            }
        )

    def _run_ai_instruction(
        self,
        case: TestCase,
        adapter,
        trace_steps: list[dict[str, Any]],
        instruction: str,
        max_iterations: int = 8,
    ) -> None:
        history: list[dict[str, Any]] = []
        for iteration in range(max_iterations):
            screenshot_path = adapter.snapshot(f"ai_{len(trace_steps) + 1}_{iteration + 1}")
            observation = adapter.observe()
            decision = self.planner.plan_step(
                case.target,
                instruction,
                observation,
                history,
                screenshot_path,
                final_only=iteration == max_iterations - 1,
            )
            action = decision["action"]
            if action in {"answer", "terminate"}:
                trace_steps.append(
                    {
                        "phase": "ai",
                        "kind": "ai",
                        "action": action,
                        "params": decision["params"],
                        "instruction": instruction,
                        "success": True,
                        "screenshot": screenshot_path,
                        "summary": decision["summary"],
                    }
                )
                return

            mapped_action, mapped_params = self._map_runtime_action(case.target, decision["params"])
            record = adapter.execute(mapped_action, mapped_params)
            history_item = {
                "action": mapped_action,
                "summary": decision["summary"],
            }
            history.append(history_item)
            trace_steps.append(
                {
                    "phase": "ai",
                    "kind": "ai",
                    "action": mapped_action,
                    "params": mapped_params,
                    "instruction": instruction,
                    "success": True,
                    "screenshot": screenshot_path,
                    "summary": decision["summary"],
                    "stable_locator": self._extract_locator(record),
                }
            )
        raise RuntimeError(f"AI run reached max iterations without answer for instruction: {instruction}")

    def _map_runtime_action(self, target: str, params: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        action = params["action"]
        if target == "android":
            if action == "click":
                return "tap", {"x": params["x"], "y": params["y"]}
            if action == "long_press":
                return "long_press", {"x": params["x"], "y": params["y"], "duration_ms": params.get("duration_ms", 800)}
            if action == "swipe":
                return "swipe", {
                    "x1": params["x1"],
                    "y1": params["y1"],
                    "x2": params["x2"],
                    "y2": params["y2"],
                    "duration_ms": params.get("duration_ms", 800),
                }
            if action == "type_text":
                return "type_text", {"text": params["text"]}
            if action == "system_button":
                return "system_button", {"button": params["button"]}
            if action == "open_app":
                return "open_app", {"package": params["package"]}
            if action == "wait":
                return "wait", {"seconds": params.get("seconds", 2)}
            raise ValueError(f"Unsupported Android AI action: {action}")

        if target == "web":
            if action == "click_label":
                return "click_label", {"label": params["label"]}
            if action == "type_label":
                return "type_label", {
                    "label": params["label"],
                    "text": params["text"],
                    "press_enter": params.get("press_enter", True),
                }
            if action == "select_label":
                return "select_label", {"label": params["label"], "option": params["option"]}
            if action == "scroll":
                return "scroll", {"direction": params["direction"], "amount": params.get("amount", 800)}
            if action == "navigate":
                return "navigate", {"url": params["url"]}
            if action == "go_back":
                return "go_back", {}
            if action == "wait":
                return "wait", {"seconds": params.get("seconds", 2)}
            raise ValueError(f"Unsupported web AI action: {action}")

        raise ValueError(f"Unsupported target: {target}")

    def _summarize_observation(self, observation: dict[str, Any]) -> str:
        if observation.get("platform") == "android":
            return f"{observation.get('package', '')} {observation.get('activity', '')}"
        if observation.get("platform") == "web":
            return f"{observation.get('title', '')} {observation.get('url', '')}"
        return observation.get("platform", "")

    def _extract_locator(self, record: dict[str, Any]) -> dict[str, Any]:
        locator: dict[str, Any] = {}
        node = record.get("matched_node") or record.get("element")
        if not node:
            return locator
        for key in ("resource_id", "text", "description", "selector", "tag"):
            if node.get(key):
                locator[key] = node[key]
        return locator
