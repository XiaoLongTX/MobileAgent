import unittest

from agent_test_platform.assertions import evaluate_assertions
from agent_test_platform.types import AssertionSpec


class AssertionTests(unittest.TestCase):
    def test_explicit_assertions_cover_android_and_web(self):
        observation = {
            "platform": "android",
            "package": "com.android.settings",
            "activity": "SettingsActivity",
            "visible_text": ["Wi-Fi", "Bluetooth"],
        }
        results = evaluate_assertions(
            [
                AssertionSpec(type="android_text_contains", params={"text": "Wi-Fi"}),
                AssertionSpec(type="android_package_is", params={"package": "com.android.settings"}),
                AssertionSpec(type="android_activity_contains", params={"text": "Settings"}),
            ],
            observation,
        )
        self.assertTrue(all(item["passed"] for item in results))

    def test_web_assertions_fail_when_expected_content_missing(self):
        observation = {
            "platform": "web",
            "url": "https://example.com/login",
            "title": "Login Page",
            "text": "Please sign in",
            "elements": [{"selector": "#submit"}],
        }
        results = evaluate_assertions(
            [
                AssertionSpec(type="web_text_contains", params={"text": "dashboard"}),
                AssertionSpec(type="web_url_contains", params={"text": "login"}),
                AssertionSpec(type="web_selector_exists", params={"selector": "#submit"}),
            ],
            observation,
        )
        self.assertFalse(results[0]["passed"])
        self.assertTrue(results[1]["passed"])
        self.assertTrue(results[2]["passed"])
