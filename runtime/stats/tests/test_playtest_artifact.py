"""Review-only first-playtest matrix: exact unit keys and important cells."""

import json
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


class PlaytestArtifactTests(unittest.TestCase):
    def test_exact_units_and_key_damage_cells(self) -> None:
        table = json.loads((DATA / "byzantine_damage_tables_playtest_v1.json")
                           .read_text(encoding="utf-8"))
        units = {entry["identity"]: entry for entry in table["units"]}
        self.assertEqual(10, len(units))
        for identity in ("byzantine:hoplite", "byzantine:sentinel",
                         "byzantine:vanguard", "byzantine:border_rider",
                         "byzantine:cataphract", "byzantine:varangian:danish_axe",
                         "byzantine:varangian:sword_shield",
                         "byzantine:varangian:one_hand_axe"):
            proposal = units[identity]["proposal"]
            self.assertIsNotNone(proposal, identity)
            self.assertEqual(identity, proposal["damageGiven"]["onlyWhenAttackerIdentityIs"])
            self.assertEqual(80, len(proposal["damageGiven"]["perDefender"]))
            self.assertEqual(identity,
                             proposal["damageTaken"]["melee"]["onlyWhenDefenderIdentityIs"])
            self.assertEqual("pending_balance", proposal["damageTaken"]["fire"]["status"])
        self.assertIsNone(units["byzantine:icon_bearer"]["proposal"])
        self.assertIsNone(units["byzantine:fire_siphoner"]["proposal"])

        def outgoing(identity: str, defender: str, ranged: bool = False) -> int:
            key = "rangedDamageGiven" if ranged else "damageGiven"
            cells = units[identity]["proposal"][key]["perDefender"]
            return next(cell["proposedDamage"] for cell in cells
                        if cell["defender"] == defender)

        self.assertEqual(20, outgoing("byzantine:hoplite", "CHIMP_TYPE_MACEMAN"))
        self.assertEqual(3750, outgoing("byzantine:sentinel", "CHIMP_TYPE_XBOWMAN", True))
        self.assertEqual(4500, outgoing("byzantine:vanguard", "CHIMP_TYPE_ARAB_HORSEMAN", True))
        self.assertEqual(100, outgoing("byzantine:vanguard", "CHIMP_TYPE_ARAB_SWORDSMAN"))
        self.assertEqual(90, outgoing("byzantine:border_rider", "CHIMP_TYPE_BEDOUIN_CAMEL_LANCER"))
        self.assertEqual(85, outgoing("byzantine:cataphract", "CHIMP_TYPE_SWORDSMAN"))
        self.assertEqual(70, outgoing("byzantine:varangian:sword_shield", "CHIMP_TYPE_SWORDSMAN"))
        self.assertEqual(80, outgoing("byzantine:varangian:one_hand_axe", "CHIMP_TYPE_SWORDSMAN"))
        self.assertEqual(110, outgoing("byzantine:varangian:danish_axe", "CHIMP_TYPE_SWORDSMAN"))


if __name__ == "__main__":
    unittest.main()
