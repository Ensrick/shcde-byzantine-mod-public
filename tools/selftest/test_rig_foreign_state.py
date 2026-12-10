"""Tests for rig_foreign_state.py (run_all_suites.ps1 L3 preflight against another session's temporary rig state).

The incident case reproduces 2026-12-10: CrusaderDETweaker 2.12.2 test build installed by receipt at 14:25 with both
locks released, rig composed at 04:50 (WORK_LOG SCORECARD-RIG-20261210 correction row).
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_foreign_state as rfs  # noqa: E402

RECEIPT_A = "D:\\SHCDE-rig\\receipts\\tweaker-2.12.2\\20261210-142127.json"
RECEIPT_B = "D:\\SHCDE-rig\\receipts\\tweaker-2.12.2\\20261210-152133.json"
TWEAKER_FILES = "BepInEx/plugins/CrusaderDETweaker/CrusaderDETweaker.dll 2.12.2, BepInEx/plugins/CrusaderDETweaker/info.json 2.12.2"
TODAY = dt.date(2026, 12, 10)
OWN = "claim SCORECARD-RIG-20261210"


def install(at, receipt, files=TWEAKER_FILES, session="install_abi_migration 20261210-142127"):
    return {"at": at, "session": session, "action": "change", "summary": f"installed {files}", "receipt": receipt,
            "abicheck": "PASS"}


def rollback(at, receipt):
    return {"at": at, "session": "rollback 20261210-151924-066018", "action": "rollback",
            "summary": f"restored receipt {receipt}", "receipt": "D:\\x\\rollback.json", "abicheck": "PASS"}


class Rig:
    def __init__(self, journal_rows, worklog_lines, composed_at="2026-12-10T04:50:11.4085059-06:00", profile=True):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.game = os.path.join(root, "game")
        os.makedirs(os.path.join(self.game, "BepInEx"))
        os.makedirs(os.path.join(root, "state"))
        if journal_rows is not None:
            with open(os.path.join(self.game, "BepInEx", "byzantine-install-journal.jsonl"), "w", encoding="utf-8", newline="") as handle:
                for row in journal_rows:
                    handle.write((row if isinstance(row, str) else json.dumps(row)) + "\n")
        if profile:
            with open(os.path.join(root, "state", "active-profile.json"), "w", encoding="utf-8", newline="") as handle:
                json.dump({"profile": "coinstall-live", "composedAt": composed_at}, handle)
        self.worklog = os.path.join(root, "WORK_LOG.md")
        with open(self.worklog, "w", encoding="utf-8", newline="") as handle:
            handle.write("\r\n".join(worklog_lines) + "\r\n")

    def check(self, own=OWN, today=TODAY):
        return rfs.check(self.game, self.worklog, own, today)

    def close(self):
        self.tmp.cleanup()


class JournalTests(unittest.TestCase):
    def run_rig(self, rows, **kw):
        rig = Rig(rows, ["# Work log"], **kw)
        self.addCleanup(rig.close)
        return rig.check()

    def test_incident_20261210_open_install_after_baseline_blocks(self):
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A)])
        self.assertEqual(r["verdict"], "FOREIGN")
        self.assertEqual(r["foreignInstalls"][0]["plugins"], ["CrusaderDETweaker"])
        self.assertIn(RECEIPT_A, r["reasons"][0])

    def test_rolled_back_install_is_clear(self):
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A), rollback("2026-12-10T15:20:00-06:00", RECEIPT_A)])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_rollback_matches_receipt_case_and_slashes(self):
        other_spelling = RECEIPT_A.replace("\\", "/").replace("D:", "d:").upper()
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A), rollback("2026-12-10T15:20:00-06:00", other_spelling)])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_open_install_before_the_baseline_is_part_of_it(self):
        r = self.run_rig([install("2026-10-11T22:42:15-05:00", "C:\\repo\\runtime\\abi\\receipts\\20261011-224158.json",
                                  "BepInEx/plugins/ByzantineArmorerUI/ByzantineArmorerUI.dll 0.2.6")])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_second_install_rolled_back_leaves_the_first_open(self):
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A), install("2026-12-10T15:23:29-06:00", RECEIPT_B),
                          rollback("2026-12-10T16:00:00-06:00", RECEIPT_B)])
        self.assertEqual(r["verdict"], "FOREIGN")
        self.assertEqual([i["receipt"] for i in r["foreignInstalls"]], [RECEIPT_A])

    def test_rollback_then_new_install_blocks_again(self):
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A), rollback("2026-12-10T15:20:00-06:00", RECEIPT_A),
                          install("2026-12-10T15:23:29-06:00", RECEIPT_B)])
        self.assertEqual([i["receipt"] for i in r["foreignInstalls"]], [RECEIPT_B])

    def test_selftest_runner_harness_entries_are_ignored(self):
        row = install("2026-12-10T14:51:34-06:00", "C:\\run\\overall.txt",
                      "BepInEx/plugins/ByzantineSelfTest/ByzantineSelfTest.dll", "byz-selftest (byz-20261210-145041-d046d9)")
        r = self.run_rig([row])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_unreadable_lines_are_noted_not_fatal(self):
        r = self.run_rig(['{"at": "2026-12-10T15:00:00-06:00", "sess', install("2026-12-10T14:25:06-06:00", RECEIPT_A)])
        self.assertEqual(r["verdict"], "FOREIGN")
        self.assertTrue(any("unreadable" in n for n in r["notes"]))

    def test_missing_profile_cannot_decide(self):
        r = self.run_rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A)], profile=False)
        self.assertEqual(r["verdict"], "ERROR")

    def test_missing_journal_cannot_decide(self):
        r = self.run_rig(None)
        self.assertEqual(r["verdict"], "ERROR")


class ClaimTests(unittest.TestCase):
    def run_rig(self, lines, own=OWN, today=TODAY):
        rig = Rig([], lines)
        self.addCleanup(rig.close)
        return rig.check(own, today)

    FIRERANGE = ("2026-12-10 Claude (Opus 5.5, tweaker-firerange agent) CLAIM CDT-FIRERANGE-RIG-20261210: temporary install of "
                 "CrusaderDETweaker 2.12.2 into D:\\SHCDE-rig\\game by receipt, then T1 runs, then rollback.")

    def test_incident_20261210_open_foreign_rig_claim_blocks(self):
        r = self.run_rig([self.FIRERANGE])
        self.assertEqual(r["verdict"], "FOREIGN")
        self.assertEqual(r["openClaims"][0]["id"], "CDT-FIRERANGE-RIG-20261210")

    def test_own_claim_is_ignored(self):
        r = self.run_rig(["2026-12-10 claim SCORECARD-RIG-20261210 (Claude): run_all_suites.ps1 -WithL3 against D:\\SHCDE-rig\\game."])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_struck_claim_is_closed(self):
        r = self.run_rig(["~~" + self.FIRERANGE + "~~"])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_result_row_closes_the_claim(self):
        r = self.run_rig([self.FIRERANGE, "2026-12-10 Claude CDT-FIRERANGE-RIG-20261210 RESULT: rolled back by receipt; rig at baseline."])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_done_closes_the_claim_text_form(self):
        r = self.run_rig([self.FIRERANGE, "2026-12-10 Claude CDT-FIRERANGE-RIG-20261210 finished (closes the claim)."])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_checkpoint_mentioning_a_result_far_from_the_id_keeps_it_open(self):
        r = self.run_rig([self.FIRERANGE, "2026-12-10 Claude CHECKPOINT CDT-FIRERANGE-RIG-20261210: engage run finished; "
                                          "the full T1 run comes next and its overall result will follow."])
        self.assertEqual(r["verdict"], "FOREIGN")

    def test_claim_not_on_the_rig_is_ignored(self):
        r = self.run_rig(["2026-12-10 Sol CLAIM X-ORDERS-03 R48: own art/hospitaller and the armature rig only."])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])

    def test_old_open_rig_claim_is_stale_not_blocking(self):
        r = self.run_rig(["2026-11-27 Claude (rig agent) CLAIM RIG-COINSTALL-20261127: co-install runs on D:/SHCDE-rig/game only."])
        self.assertEqual(r["verdict"], "CLEAR", r["reasons"])
        self.assertEqual(r["staleClaims"][0]["id"], "RIG-COINSTALL-20261127")

    def test_yesterdays_open_rig_claim_still_blocks(self):
        r = self.run_rig(["2026-12-09 Claude CLAIM LF-RIG-20261209: L1 run on D:\\SHCDE-rig\\game."])
        self.assertEqual(r["verdict"], "FOREIGN")

    def test_cli_exit_codes(self):
        rig = Rig([install("2026-12-10T14:25:06-06:00", RECEIPT_A)], ["# Work log"])
        self.addCleanup(rig.close)
        rig2 = Rig([], ["# Work log"])
        self.addCleanup(rig2.close)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(rfs.main(["--game", rig.game, "--worklog", rig.worklog, "--own-claim", OWN, "--today", "2026-12-10"]), 1)
            self.assertEqual(rfs.main(["--game", rig2.game, "--worklog", rig2.worklog, "--today", "2026-12-10"]), 0)
        self.assertEqual(json.loads(out.getvalue().split("\n}\n")[0] + "\n}")["verdict"], "FOREIGN")


if __name__ == "__main__":
    unittest.main(verbosity=2)
