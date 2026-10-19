"""Finite stage policy checks; fake ABI reports/files do not prove assembly compatibility.

Run with python runtime/mounted-hybrid/test_stage.py. The actual AbiCheck/native gates
remain in stage.py; these tests guard one-target substitution and fail-closed provenance.
"""
import copy
import importlib.util
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("mounted_hybrid_stage", Path(__file__).with_name("stage.py"))
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


class TargetCohortChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mounted-hybrid-stage-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.game = self.root / "selected-game"
        self.se = self.game / "BepInEx/plugins/000shcdese/SHCDESE.dll"
        self.owned = self.game / (stage.TARGET + "ByzantineMountedHybrid.dll")
        self.other = self.game / "BepInEx/plugins/Other/Other.dll"
        self.top = self.game / "BepInEx/plugins/Top.dll"
        self.native = self.game / "BepInEx/plugins/Other/native.dll"
        self.dll = self.root / "bundle/ByzantineMountedHybrid.dll"
        for path in (self.se, self.owned, self.other, self.top, self.native, self.dll):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(str(path).encode())
        self.before = {stage.TARGET + "ByzantineMountedHybrid.dll": stage.sha(self.owned)}
        self.report = {
            "Tool": "AbiCheck/1", "GamePath": str(self.game), "SeDir": str(self.se.parent),
            "SeSha256": stage.sha(self.se), "Summary": {"Targets": 4},
            "Plugins": [self.row(self.owned, "ByzantineMountedHybrid 0.1.4.0"),
                        self.row(self.other, "Other 1.0.0.0"), self.row(self.top, "Top 1.0.0.0"),
                        self.row(self.native, None)],
        }

    def row(self, path, assembly):
        return {"Path": path.relative_to(self.game).as_posix(), "Sha256": stage.sha(path),
                "Assembly": assembly}

    def cohort(self):
        return stage.mounted_hybrid_cohort(self.report, self.game, self.dll, self.before)

    def test_substitutes_one_and_retains_every_other_path_and_hash(self):
        original = copy.deepcopy(self.report)
        rows = self.cohort()
        self.assertEqual(rows[0], {"installed": str(self.owned), "installedSha256": stage.sha(self.owned),
                                   "target": str(self.dll), "sha256": stage.sha(self.dll)})
        for row, path in zip(rows[1:], (self.other, self.top, self.native)):
            self.assertEqual(row["installed"], str(path))
            self.assertEqual(row["target"], str(path))
            self.assertEqual(row["installedSha256"], stage.sha(path))
            self.assertEqual(row["sha256"], stage.sha(path))
        self.assertEqual(self.report, original)
        self.assertEqual(stage.sha(self.owned), self.before[stage.TARGET + self.owned.name])

    def test_default_cohort_is_authoritative_not_reenumerated(self):
        # These are deliberately not in the supplied tool report. Python must not add them.
        for relative in ("BepInEx/plugins/Other/ARM64/arm.dll", "BepInEx/plugins/000shcdese/helper.dll"):
            path = self.game / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"excluded by the actual tool")
        self.assertEqual(len(self.cohort()), 4)

    def test_refuses_changed_target_including_unowned_plugin(self):
        self.other.write_bytes(b"changed")
        with self.assertRaisesRegex(SystemExit, "changed or is missing"):
            self.cohort()

    def test_refuses_missing_target(self):
        self.top.unlink()
        with self.assertRaisesRegex(SystemExit, "changed or is missing"):
            self.cohort()

    def test_refuses_duplicate_report_path(self):
        self.report["Plugins"].append(copy.deepcopy(self.report["Plugins"][0]))
        self.report["Summary"]["Targets"] += 1
        with self.assertRaisesRegex(SystemExit, "duplicate target"):
            self.cohort()

    def test_refuses_absent_owned_target(self):
        self.report["Plugins"].pop(0)
        self.report["Summary"]["Targets"] -= 1
        with self.assertRaisesRegex(SystemExit, "absent or ambiguous"):
            self.cohort()

    def test_refuses_duplicate_assembly_identity_at_different_path(self):
        self.report["Plugins"][1]["Assembly"] = "ByzantineMountedHybrid 0.1.4.0"
        with self.assertRaisesRegex(SystemExit, "absent or ambiguous"):
            self.cohort()

    def test_refuses_wrong_owned_assembly_identity(self):
        self.report["Plugins"][0]["Assembly"] = "Unrelated 0.1.4.0"
        with self.assertRaisesRegex(SystemExit, "absent or ambiguous"):
            self.cohort()

    def test_refuses_missing_or_changed_owned_preimage_contract(self):
        for before in ({}, {stage.TARGET + self.owned.name: "0" * 64}):
            with self.subTest(before=before), self.assertRaisesRegex(SystemExit, "preimage"):
                stage.mounted_hybrid_cohort(self.report, self.game, self.dll, before)

    def test_refuses_missing_candidate(self):
        self.dll.unlink()
        with self.assertRaisesRegex(SystemExit, "preimage"):
            self.cohort()

    def test_refuses_candidate_inside_selected_plugin_tree(self):
        with self.assertRaisesRegex(SystemExit, "plugin tree"):
            stage.mounted_hybrid_cohort(self.report, self.game, self.other, self.before)

    def test_refuses_default_target_outside_plugin_tree(self):
        self.report["Plugins"][1]["Path"] = str(self.dll)
        self.report["Plugins"][1]["Sha256"] = stage.sha(self.dll)
        with self.assertRaisesRegex(SystemExit, "outside the plugin tree"):
            self.cohort()

    def test_refuses_incomplete_or_empty_report(self):
        self.report["Summary"]["Targets"] = 5
        with self.assertRaisesRegex(SystemExit, "incomplete"):
            self.cohort()
        self.report["Plugins"] = []
        self.report["Summary"]["Targets"] = 0
        with self.assertRaisesRegex(SystemExit, "incomplete"):
            self.cohort()

    def test_refuses_wrong_report_authority_game_se_and_hash(self):
        for key, wrong in (("Tool", "Other/1"), ("GamePath", str(self.root)),
                           ("SeDir", str(self.root)), ("SeSha256", "0" * 64)):
            saved = self.report[key]
            self.report[key] = wrong
            with self.subTest(key=key), self.assertRaisesRegex(SystemExit, "selected game/SE"):
                self.cohort()
            self.report[key] = saved

    def fake_abi_run(self, commands, alter_final=None):
        def invoke(argv, **kwargs):
            commands.append((argv, kwargs))
            targets = [str(argv[i + 1]) for i, arg in enumerate(argv) if arg == "--plugin"]
            report = copy.deepcopy(self.report)
            if targets:
                report["Plugins"] = []
                for target in targets:
                    path = Path(target)
                    if path == self.dll:
                        report["Plugins"].append({"Path": str(path), "Sha256": stage.sha(path),
                                                  "Assembly": "ByzantineMountedHybrid 0.1.5.0"})
                    else:
                        report["Plugins"].append(self.row(path, path.stem + " 1.0.0.0"))
                if len(targets) > 1 and alter_final:
                    alter_final(report)
                report["Summary"]["Targets"] = len(report["Plugins"])
            output = Path(argv[argv.index("--json") + 1])
            output.write_text(stage.json.dumps(report))
            return types.SimpleNamespace(stdout="PASS fake policy boundary\n", stderr="",
                                         returncode=0 if targets else 2)
        return invoke

    def test_abi_entry_passes_all_explicit_targets_and_retains_default_failure(self):
        commands, out = [], self.root / "reports"
        out.mkdir()
        with patch.object(stage, "run", self.fake_abi_run(commands)):
            _, _, default_exit, cohort = stage.check_candidate_abi("AbiCheck.dll", self.game, self.dll, self.before, out)
        self.assertEqual(default_exit, 2)
        self.assertEqual(len(commands), 3)
        self.assertEqual(commands[1][1]["codes"], (0, 2))
        whole = commands[-1][0]
        explicit = [str(whole[i + 1]) for i, arg in enumerate(whole) if arg == "--plugin"]
        self.assertEqual(explicit, [row["target"] for row in cohort])
        self.assertEqual(len(explicit), 4)
        self.assertNotIn(str(self.owned), explicit)
        self.assertIn("--native", whole)
        self.assertIn("--quiet", whole)
        self.assertEqual(whole[whole.index("--env") + 1], self.dll)

    def test_abi_entry_refuses_a_pass_report_that_omits_an_unowned_target(self):
        out = self.root / "reports"
        out.mkdir()
        with patch.object(stage, "run", self.fake_abi_run([], lambda r: r["Plugins"].pop())):
            with self.assertRaisesRegex(SystemExit, "full replacement cohort"):
                stage.check_candidate_abi("AbiCheck.dll", self.game, self.dll, self.before, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
