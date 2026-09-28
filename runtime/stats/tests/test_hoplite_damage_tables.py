"""Offline coverage and isolation checks for the source-only Hoplite table."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STATS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STATS))
import build_damage_tables as tables  # noqa: E402


def write_matrix(path: Path, columns: list[str], rows: dict[str, list[int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([""] + columns)
        for defender, cells in rows.items():
            writer.writerow([defender] + cells)


class DamageTableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        self.melee = directory / "CrusaderDETweaker_MeleeDamage.csv"
        self.ranged = directory / "CrusaderDETweaker_RangedDamage.csv"
        self.fire = directory / "CrusaderDETweaker_UnitFireDamage.csv"
        self.defenders = [tables.SPEARMAN, tables.PIKEMAN, "CHIMP_TYPE_MACEMAN",
                          "CHIMP_TYPE_SWORDSMAN", "CHIMP_TYPE_ARCHER"]
        self.attackers = [tables.SPEARMAN, tables.PIKEMAN, "CHIMP_TYPE_MACEMAN"]
        write_matrix(self.melee, self.attackers, {
            tables.SPEARMAN: [20, 30, 75],
            tables.PIKEMAN: [20, 40, 75],
            "CHIMP_TYPE_MACEMAN": [26, 40, 75],
            "CHIMP_TYPE_SWORDSMAN": [20, 20, 25],
            "CHIMP_TYPE_ARCHER": [20, 20, 75],
        })
        write_matrix(self.ranged, ["Arrow", "Bolt", "Slinger", "Javelin"], {
            tables.SPEARMAN: [3500, 15000, 500, 1500],
            tables.PIKEMAN: [1000, 3000, 500, 1500],
            "CHIMP_TYPE_MACEMAN": [1000, 5000, 500, 2000],
            "CHIMP_TYPE_SWORDSMAN": [150, 2200, 150, 200],
            "CHIMP_TYPE_ARCHER": [2000, 15000, 500, 3000],
        })
        write_matrix(self.fire, ["Fire"], {
            tables.SPEARMAN: [100], tables.PIKEMAN: [100],
            "CHIMP_TYPE_MACEMAN": [100],
            "CHIMP_TYPE_SWORDSMAN": [100],
            "CHIMP_TYPE_ARCHER": [100],
        })

    def test_exact_identity_and_full_matrix_coverage(self) -> None:
        before = (self.melee.read_bytes(), self.ranged.read_bytes(), self.fire.read_bytes())
        table = tables.build(self.melee, self.ranged, self.fire)
        hoplite = table["units"][0]
        given = hoplite["proposal"]["damageGiven"]
        taken = hoplite["proposal"]["damageTaken"]
        self.assertEqual("byzantine:hoplite", given["onlyWhenAttackerIdentityIs"])
        self.assertEqual("byzantine:hoplite", taken["melee"]["onlyWhenDefenderIdentityIs"])
        self.assertEqual("byzantine:hoplite", taken["ranged"]["onlyWhenDefenderIdentityIs"])
        self.assertEqual(self.defenders, [e["defender"] for e in given["perDefender"]])
        self.assertEqual(self.attackers, [e["attacker"] for e in taken["melee"]["perAttacker"]])
        self.assertEqual(["Arrow", "Bolt", "Slinger", "Javelin"],
                         [e["projectile"] for e in taken["ranged"]["perProjectile"]])
        self.assertEqual([20, 20, 26, 20, 20], [e["damage"] for e in given["perDefender"]])
        self.assertEqual([20, 40, 75], [e["damage"] for e in taken["melee"]["perAttacker"]])
        self.assertEqual([1100, 1450, 500, 1500],
                         [e["proposedDamage"] for e in taken["ranged"]["perProjectile"]])
        self.assertEqual(1000, next(e["damage"] for e in hoplite["stockBaseline"]["rangedTaken"]
                                    if e["projectile"] == "Arrow"))
        self.assertEqual([None], [e["proposedDamage"] for e in taken["fire"]["perSource"]])
        self.assertEqual("pending_balance", taken["fire"]["status"])
        self.assertEqual(["byzantine:varangian:danish_axe", "byzantine:varangian:sword_shield",
                          "byzantine:varangian:one_hand_axe"],
                         [u["identity"] for u in table["units"][2:]])
        self.assertEqual("byzantine:sentinel", table["units"][1]["identity"])
        self.assertEqual([3500, 1000, 1000, 150, 2000],
                         [e["damage"] for e in table["units"][1]["stockBaseline"]["rangedGiven"]])
        self.assertTrue(all(u["proposal"] is None for u in table["units"][1:]))
        self.assertEqual(before, (self.melee.read_bytes(), self.ranged.read_bytes(),
                                  self.fire.read_bytes()))
        self.assertEqual(hashlib.sha256(before[0]).hexdigest(), table["source"]["meleeSha256"])

    def test_validator_rejects_gaps_and_carrier_wide_selectors(self) -> None:
        table = tables.build(self.melee, self.ranged, self.fire)
        policy, _ = tables.read_policy(tables.POLICY)
        melee, _ = tables.read_matrix(self.melee)
        ranged, _ = tables.read_matrix(self.ranged)
        fire, _ = tables.read_matrix(self.fire)
        for mutation in (
            lambda t: t["units"][0]["proposal"]["damageGiven"]["perDefender"].pop(),
            lambda t: t["units"][0]["proposal"]["damageTaken"]["melee"]["perAttacker"].pop(),
            lambda t: t["units"][0]["proposal"]["damageTaken"]["ranged"]["perProjectile"].pop(),
            lambda t: t["units"][0]["proposal"]["damageTaken"]["fire"]["perSource"].pop(),
            lambda t: t["units"][0]["proposal"]["damageGiven"].update({"onlyWhenAttackerIdentityIs": tables.SPEARMAN}),
            lambda t: t["units"][0]["proposal"]["damageTaken"]["melee"].update({"onlyWhenDefenderIdentityIs": tables.PIKEMAN}),
            lambda t: t["units"][0]["proposal"]["damageGiven"]["perDefender"][0].update({"damage": 999}),
            lambda t: t["units"][1].update({"proposal": {"health": 16000}}),
        ):
            modified = json.loads(json.dumps(table))
            mutation(modified)
            with self.assertRaises(ValueError):
                tables.validate(modified, policy, melee, ranged, fire)

    def test_rejects_missing_column_and_mismatched_defenders(self) -> None:
        write_matrix(self.melee, [tables.PIKEMAN], {
            tables.SPEARMAN: [20], tables.PIKEMAN: [20],
            "CHIMP_TYPE_MACEMAN": [40], "CHIMP_TYPE_SWORDSMAN": [20],
            "CHIMP_TYPE_ARCHER": [20],
        })
        with self.assertRaisesRegex(ValueError, "Missing melee reference"):
            tables.build(self.melee, self.ranged, self.fire)
        write_matrix(self.melee, self.attackers, {
            tables.SPEARMAN: [20, 30, 75], tables.PIKEMAN: [20, 40, 75]
        })
        with self.assertRaisesRegex(ValueError, "different defender coverage"):
            tables.build(self.melee, self.ranged, self.fire)

    def test_cli_refuses_output_outside_repo_including_game_config(self) -> None:
        proposed_game_config = Path(self.temp.name) / "DamageMatrices" / "Melee.csv.json"
        process = subprocess.run([
            sys.executable, str(STATS / "build_damage_tables.py"),
            "--melee", str(self.melee), "--ranged", str(self.ranged),
            "--fire", str(self.fire),
            "--out", str(proposed_game_config),
        ], capture_output=True, text=True)
        self.assertNotEqual(0, process.returncode)
        self.assertIn("within runtime/stats", process.stderr)
        self.assertFalse(proposed_game_config.exists())

    def test_separate_varangian_loadout_can_be_promoted_with_fire_override(self) -> None:
        policy, _ = tables.read_policy(tables.POLICY)
        unit = policy["units"][2]
        unit.update({
            "status": "first_qa_proposal", "health": 32000,
            "meleeGivenReferenceAttacker": tables.SPEARMAN,
            "meleeTakenReferenceDefender": tables.PIKEMAN,
            "rangedTakenReferenceDefender": "CHIMP_TYPE_SWORDSMAN",
            "rangedOverrides": {"Arrow": 500, "Bolt": 4500},
            "fireTakenReferenceDefender": "CHIMP_TYPE_SWORDSMAN",
            "fireOverrides": {"Fire": 80},
        })
        policy_file = Path(self.temp.name) / "loadouts.json"
        policy_file.write_text(json.dumps(policy), encoding="utf-8")
        table = tables.build(self.melee, self.ranged, self.fire, policy_file)
        danish = table["units"][2]
        self.assertEqual("byzantine:varangian:danish_axe", danish["identity"])
        self.assertEqual(danish["identity"], danish["proposal"]["damageGiven"]["onlyWhenAttackerIdentityIs"])
        self.assertEqual(80, danish["proposal"]["damageTaken"]["fire"]["perSource"][0]["proposedDamage"])
        self.assertIsNone(table["units"][3]["proposal"])
        self.assertIsNone(table["units"][4]["proposal"])

    def test_sentinel_can_have_target_specific_bow_array_and_cadence(self) -> None:
        policy, _ = tables.read_policy(tables.POLICY)
        unit = policy["units"][1]
        unit.update({
            "status": "first_qa_proposal", "health": 16000,
            "meleeGivenReferenceAttacker": tables.SPEARMAN,
            "rangedGivenReferenceProjectile": "Arrow",
            "rangedGivenOverrides": {"CHIMP_TYPE_MACEMAN": 3333},
            "rangedCadenceTarget": {
                "mode": "interval_multiplier", "relativeTo": "CHIMP_TYPE_ARCHER", "value": 1.25
            },
            "meleeTakenReferenceDefender": "CHIMP_TYPE_ARCHER",
            "rangedTakenReferenceDefender": "CHIMP_TYPE_ARCHER",
            "rangedOverrides": {"Arrow": 950},
            "fireTakenReferenceDefender": "CHIMP_TYPE_ARCHER",
            "fireOverrides": None,
        })
        policy_file = Path(self.temp.name) / "sentinel.json"
        policy_file.write_text(json.dumps(policy), encoding="utf-8")
        table = tables.build(self.melee, self.ranged, self.fire, policy_file)
        sentinel = table["units"][1]["proposal"]
        ranged = sentinel["rangedDamageGiven"]
        self.assertEqual("byzantine:sentinel", ranged["onlyWhenAttackerIdentityIs"])
        self.assertEqual(3333, next(e["proposedDamage"] for e in ranged["perDefender"]
                                    if e["defender"] == "CHIMP_TYPE_MACEMAN"))
        self.assertEqual(1.25, sentinel["rangedCadenceTarget"]["value"])
        self.assertIsNone(table["units"][2]["proposal"])

    def test_melee_ratios_and_target_override_preserve_reference_rows(self) -> None:
        policy, _ = tables.read_policy(tables.POLICY)
        hoplite = policy["units"][0]
        hoplite["meleeGivenDefaultRatio"] = {"numerator": 3, "denominator": 2}
        hoplite["meleeGivenArmoredRatio"] = {"numerator": 2, "denominator": 1}
        hoplite["meleeGivenArmoredDefenders"] = ["CHIMP_TYPE_SWORDSMAN"]
        hoplite["meleeGivenOverrides"] = {"CHIMP_TYPE_MACEMAN": 99}
        policy_file = Path(self.temp.name) / "ratios.json"
        policy_file.write_text(json.dumps(policy), encoding="utf-8")
        table = tables.build(self.melee, self.ranged, self.fire, policy_file)
        entries = {e["defender"]: e for e in table["units"][0]["proposal"]["damageGiven"]["perDefender"]}
        self.assertEqual((20, 30), (entries[tables.SPEARMAN]["damage"],
                                    entries[tables.SPEARMAN]["proposedDamage"]))
        self.assertEqual((26, 99), (entries["CHIMP_TYPE_MACEMAN"]["damage"],
                                    entries["CHIMP_TYPE_MACEMAN"]["proposedDamage"]))
        self.assertEqual((20, 40), (entries["CHIMP_TYPE_SWORDSMAN"]["damage"],
                                    entries["CHIMP_TYPE_SWORDSMAN"]["proposedDamage"]))
        entries["CHIMP_TYPE_SWORDSMAN"]["proposedDamage"] = 41
        with self.assertRaisesRegex(ValueError, "Outgoing melee mismatch"):
            tables.validate(table, policy, tables.read_matrix(self.melee)[0],
                            tables.read_matrix(self.ranged)[0], tables.read_matrix(self.fire)[0])

    def test_policy_hash_is_stable_across_windows_line_endings(self) -> None:
        source = tables.POLICY.read_bytes().replace(b"\r\n", b"\n")
        alternate = Path(self.temp.name) / "policy-crlf.json"
        alternate.write_bytes(source.replace(b"\n", b"\r\n"))
        ordinary = tables.build(self.melee, self.ranged, self.fire)
        windows = tables.build(self.melee, self.ranged, self.fire, alternate)
        self.assertEqual(ordinary["source"]["policySha256"],
                         windows["source"]["policySha256"])


if __name__ == "__main__":
    unittest.main()
