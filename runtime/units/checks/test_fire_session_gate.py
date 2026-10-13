"""Parser/failure-injection tests only; synthetic traces are not gameplay QA."""
import unittest
from fire_session_gate import assess

HASH = "A" * 64
HEADER = "[Message:   BepInEx] BepInEx 5.4.23.4 - game\n"
VERSION = "[Info :Byzantine units] Byzantine units 0.1.55 waiting for the Script Extender\n"
READY = "Fire Siphoner combat ready: exact-tag grenades suppressed\n"
RELEASE = "Fire Siphoner: grenade replaced by stream for global 7\n"
ERROR = "Fire Siphoner stream combat unavailable; carrier grenade retained.\n"


class GateTests(unittest.TestCase):
    def check(self, text, required="startup", actual=HASH, expected=HASH):
        return assess(text, "0.1.55", actual, expected, required)

    def test_visual_and_aggregate_readiness_cannot_accept_combat(self):
        result = self.check(VERSION + "Fire Siphoner visual armed:\nByzantine units ready:\n" + ERROR)
        self.assertFalse(result["gatePassed"])
        self.assertTrue(result["visualWithoutCombat"])

    def test_constructor_failure_overrides_an_earlier_success(self):
        self.assertFalse(self.check(VERSION + READY + ERROR)["gatePassed"])

    def test_only_latest_session_is_considered(self):
        self.assertFalse(self.check(HEADER + VERSION + READY + HEADER + VERSION + ERROR)["gatePassed"])

    def test_missing_version_is_unknown(self):
        self.assertFalse(self.check(READY)["gatePassed"])

    def test_other_version_or_bytes_cannot_accept(self):
        self.assertFalse(self.check(VERSION.replace("0.1.55", "0.1.54") + READY)["gatePassed"])
        self.assertFalse(self.check(VERSION + READY, actual="B" * 64)["gatePassed"])

    def test_startup_is_not_release(self):
        self.assertTrue(self.check(VERSION + READY)["gatePassed"])
        self.assertFalse(self.check(VERSION + READY, "release")["gatePassed"])

    def test_visual_native_release_is_not_suppression(self):
        self.assertFalse(self.check(VERSION + READY + "Fire Siphoner flame: native release captured\n", "release")["gatePassed"])

    def test_release_is_not_contact(self):
        self.assertTrue(self.check(VERSION + READY + RELEASE, "release")["gatePassed"])
        self.assertFalse(self.check(VERSION + READY + RELEASE, "contact")["gatePassed"])

    def test_positive_contact_required(self):
        self.assertFalse(self.check(VERSION + READY + RELEASE + "fire_contact hp_removed=0\n", "contact")["gatePassed"])
        self.assertTrue(self.check(VERSION + READY + RELEASE + "fire_contact hp_removed=834\n", "contact")["gatePassed"])

    def test_approach_requires_successful_preserved_attack_order(self):
        self.assertFalse(self.check(VERSION + READY + "fire_approach native_plan=0 command_preserved=4\n", "approach")["gatePassed"])
        self.assertFalse(self.check(VERSION + READY + "fire_approach native_plan=1 command_preserved=0\n", "approach")["gatePassed"])
        self.assertTrue(self.check(VERSION + READY + "fire_approach native_plan=1 command_preserved=4\n", "approach")["gatePassed"])

    def test_loader_line_is_identity_and_stale_literal_is_reported(self):
        loader = "[Info   :   BepInEx] Loading [Byzantine units 0.1.71]\n"
        stale = VERSION.replace("0.1.55", "0.1.68")
        ok = assess(loader + stale + READY, "0.1.71", HASH, HASH, "startup")
        self.assertTrue(ok["gatePassed"])
        self.assertEqual(ok["staleLiteralVersions"], ["0.1.68"])
        self.assertFalse(assess(loader + stale + READY, "0.1.70", HASH, HASH, "startup")["gatePassed"])

    def test_expected_version_is_optional_bytes_still_bind(self):
        self.assertTrue(assess(VERSION + READY, None, HASH, HASH, "startup")["gatePassed"])
        self.assertFalse(assess(VERSION + READY, None, "B" * 64, HASH, "startup")["gatePassed"])
        self.assertFalse(assess(READY, None, HASH, HASH, "startup")["gatePassed"])

    def test_plugin_replaced_after_session_cannot_accept(self):
        self.assertFalse(assess(VERSION + READY, "0.1.55", HASH, HASH, "startup", True)["gatePassed"])

    def test_per_release_fallback_rejects_session(self):
        self.assertFalse(self.check(VERSION + READY + RELEASE + "Release replacement failed; this shot retains the native attack\n", "release")["gatePassed"])

if __name__ == "__main__":
    unittest.main()
