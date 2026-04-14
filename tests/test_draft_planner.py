import tempfile
import unittest
from pathlib import Path

from agent_test_platform.planner import build_case_from_ticket, promote_trace_to_case


class DraftPlannerTests(unittest.TestCase):
    def test_build_case_from_ticket_creates_hybrid_case(self):
        ticket = """
        打开 https://example.com/login 页面
        输入 "alice@example.com"
        点击 "Sign in"
        验证页面显示 "Dashboard"
        """
        case = build_case_from_ticket(ticket, case_id="web-login")
        self.assertEqual(case.target, "web")
        self.assertEqual(case.mode, "hybrid")
        self.assertTrue(case.steps)
        self.assertTrue(case.assertions)

    def test_promote_trace_to_case_uses_stable_locators(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            trace_path = Path(tmp_dir) / "trace.json"
            trace_path.write_text(
                """
                {
                  "target": "web",
                  "instruction": "Open page and sign in",
                  "steps": [
                    {
                      "action": "click_label",
                      "success": true,
                      "stable_locator": {"selector": "#login"}
                    }
                  ],
                  "final_observation": {"title": "Dashboard"}
                }
                """,
                encoding="utf-8",
            )
            case = promote_trace_to_case(trace_path, "promoted-web-login")
            self.assertEqual(case.mode, "dsl")
            self.assertEqual(case.steps[0].action, "click_selector")
            self.assertEqual(case.assertions[0].type, "web_title_contains")
