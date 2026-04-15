import tempfile
import unittest
from pathlib import Path

from agent_test_platform.planner import build_case_from_ticket, promote_trace_to_case


class DraftPlannerTests(unittest.TestCase):
    def test_build_case_from_ticket_creates_android_case(self):
        ticket = """
        打开设置
        点击 "网络和互联网"
        验证页面显示 "Wi-Fi"
        """
        case = build_case_from_ticket(ticket, case_id="android-settings")
        self.assertEqual(case.target, "android")
        self.assertEqual(case.mode, "dsl")
        self.assertTrue(case.steps)
        self.assertTrue(case.assertions)

    def test_promote_trace_to_case_uses_stable_locators(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            trace_path = Path(tmp_dir) / "trace.json"
            trace_path.write_text(
                """
                {
                  "target": "android",
                  "instruction": "Open settings and tap Wi-Fi",
                  "steps": [
                    {
                      "action": "tap_text",
                      "success": true,
                      "stable_locator": {"text": "Wi-Fi"}
                    }
                  ],
                  "final_observation": {"visible_text": ["Wi-Fi", "Bluetooth"]}
                }
                """,
                encoding="utf-8",
            )
            case = promote_trace_to_case(trace_path, "promoted-android-settings")
            self.assertEqual(case.mode, "dsl")
            self.assertEqual(case.steps[0].action, "tap_text")
            self.assertEqual(case.assertions[0].type, "android_text_contains")
