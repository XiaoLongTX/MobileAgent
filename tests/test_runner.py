import tempfile
import unittest
from pathlib import Path

from agent_test_platform.runner.engine import RunEngine
from agent_test_platform.types import AssertionSpec, StepSpec, TestCase


class FakeAdapter:
    def __init__(self, target: str, run_dir: Path):
        self.target = target
        self.run_dir = run_dir
        self.state = {
            "platform": target,
            "package": "com.example.app",
            "activity": "HomeActivity",
            "visible_text": ["Home"],
            "url": "https://example.com",
            "title": "Example",
            "text": "Home",
            "elements": [{"label": 1, "selector": "#submit", "text": "Submit"}],
        }
        self.last_screenshot_path = ""

    def setup(self) -> None:
        return

    def snapshot(self, name: str) -> str:
        path = self.run_dir / "screenshots" / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake")
        self.last_screenshot_path = str(path)
        self.state["screenshot_path"] = str(path)
        return str(path)

    def execute(self, action: str, params: dict):
        if self.target == "android":
            if action == "tap_text" and params["text"] == "Login":
                self.state["visible_text"] = ["Dashboard"]
        else:
            if action in {"click_label", "click_selector"}:
                self.state["text"] = "Dashboard"
                self.state["title"] = "Dashboard"
        return {"matched_node": {"text": params.get("text", ""), "selector": params.get("selector", "#submit")}}

    def observe(self) -> dict:
        return dict(self.state)

    def teardown(self) -> None:
        return


class FakePlanner:
    def __init__(self):
        self.calls = 0

    def plan_step(self, target, instruction, observation, history, screenshot_path, final_only=False):
        self.calls += 1
        if self.calls == 1:
            if target == "web":
                return {
                    "summary": "Click submit",
                    "action": "click_label",
                    "params": {"action": "click_label", "label": 1},
                    "raw_response": "",
                }
            return {
                "summary": "Tap login",
                "action": "click",
                "params": {"action": "click", "x": 10, "y": 10},
                "raw_response": "",
            }
        return {
            "summary": "Finish",
            "action": "answer",
            "params": {"action": "answer", "text": "done"},
            "raw_response": "",
        }


class FakeRunEngine(RunEngine):
    def _build_adapter(self, case, run_dir):
        return FakeAdapter(case.target, run_dir)


class RunnerTests(unittest.TestCase):
    def test_run_engine_executes_dsl_case(self):
        case = TestCase(
            id="android-dsl",
            name="android-dsl",
            target="android",
            mode="dsl",
            steps=[StepSpec(kind="dsl", action="tap_text", params={"text": "Login"})],
            assertions=[AssertionSpec(type="android_text_contains", params={"text": "Dashboard"})],
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            payload = FakeRunEngine().run_case(case, Path(tmp_dir) / "run")
            self.assertTrue(payload["passed"])
            self.assertTrue((Path(tmp_dir) / "run" / "result.json").exists())

    def test_run_engine_executes_hybrid_case(self):
        case = TestCase(
            id="web-hybrid",
            name="web-hybrid",
            target="web",
            mode="hybrid",
            instruction="Open dashboard",
            steps=[StepSpec(kind="ai", instruction="Open dashboard", max_iterations=3)],
            assertions=[AssertionSpec(type="web_text_contains", params={"text": "Dashboard"})],
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            payload = FakeRunEngine(planner=FakePlanner()).run_case(case, Path(tmp_dir) / "run")
            self.assertTrue(payload["passed"])
            self.assertEqual(payload["trace"]["steps"][-1]["action"], "answer")
