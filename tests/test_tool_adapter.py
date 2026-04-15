import tempfile
import unittest
from pathlib import Path

from agent_test_platform.tool_adapter import InvalidArgumentsError, ToolAdapter


class FakeRunEngine:
    def run_case(self, case, output_dir=None):
        run_dir = Path(output_dir or "test_runs/fake").resolve()
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "result.json").write_text("{}", encoding="utf-8")
        (run_dir / "trace.json").write_text("{}", encoding="utf-8")
        (run_dir / "report.md").write_text("# fake\n", encoding="utf-8")
        return {
            "passed": True,
            "summary": "All required assertions passed.",
            "output_dir": str(run_dir),
            "case": case.to_dict(),
        }


class ToolAdapterTests(unittest.TestCase):
    def test_list_example_cases_returns_examples(self):
        adapter = ToolAdapter(engine_factory=FakeRunEngine)
        payload = adapter.call_tool("list_example_cases", {})
        self.assertFalse(payload["isError"])
        self.assertTrue(payload["structuredContent"]["cases"])

    def test_run_test_case_accepts_inline_case(self):
        adapter = ToolAdapter(engine_factory=FakeRunEngine)
        with tempfile.TemporaryDirectory() as tmp_dir:
            payload = adapter.call_tool(
                "run_test_case",
                {
                    "case": {
                        "id": "inline-android",
                        "name": "inline-android",
                        "target": "android",
                        "mode": "dsl",
                        "steps": [],
                        "assertions": [],
                    },
                    "output_dir": str(Path(tmp_dir) / "run"),
                },
            )
        self.assertTrue(payload["structuredContent"]["passed"])
        self.assertEqual(payload["structuredContent"]["case_id"], "inline-android")

    def test_run_test_case_requires_exactly_one_case_source(self):
        adapter = ToolAdapter(engine_factory=FakeRunEngine)
        with self.assertRaises(InvalidArgumentsError):
            adapter.call_tool(
                "run_test_case",
                {
                    "case_path": "test_cases/examples/android_dsl_smoke.json",
                    "case": {
                        "id": "inline-android",
                        "name": "inline-android",
                        "target": "android",
                        "mode": "dsl",
                    },
                },
            )

    def test_draft_case_can_be_saved(self):
        adapter = ToolAdapter(engine_factory=FakeRunEngine)
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "draft.json"
            payload = adapter.call_tool(
                "draft_case_from_ticket",
                {
                    "text": '打开 https://example.com/login 页面，验证页面显示 "Dashboard"',
                    "output_path": str(output_path),
                },
            )
            self.assertTrue(output_path.exists())
            self.assertEqual(Path(payload["structuredContent"]["saved_to"]), output_path.resolve())
