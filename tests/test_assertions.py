import unittest

from agent_test_platform.assertions import evaluate_assertions
from agent_test_platform.types import AssertionSpec


class AssertionTests(unittest.TestCase):
    def test_explicit_assertions_cover_android(self):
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

    def test_file_exists_assertion(self):
        observation = {"platform": "android"}
        results = evaluate_assertions(
            [
                AssertionSpec(type="file_exists", params={"path": __file__}),
            ],
            observation,
        )
        self.assertTrue(results[0]["passed"])
