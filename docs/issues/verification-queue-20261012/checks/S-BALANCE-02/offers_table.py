"""S-BALANCE-02: tabulate installed Garrison offers and comparison totals.

Inputs are transcribed from installed-byte decompiles (see evidence list in the
check result); per-item market values come from read_trade_table.py output
(CrusaderDE.dll FBCB9319..., buy table RVA 0x310EB0, five-item quotes / 5).
"""
import json

BUY = {"spear": 20, "bow": 31, "leather": 25, "sword": 58, "mace": 58,
       "heavy": 58, "pitch": 20, "medium": 30}
HORSE = 80  # author comparison value, uncommitted DESIGN.md:218-225

installed = [
    # key, gold, goods, medium, horse
    ("Hoplite", 50, ["spear", "leather"], 0, False),
    ("Sentinel", 20, ["bow", "leather"], 0, False),
    ("Vanguard", 80, ["sword"], 0, False),
    ("Border Rider", 140, ["spear", "bow"], 0, False),
    ("Cataphract", 45, ["mace"], 1, True),
    ("Varangian", 250, [], 0, False),
    ("Icon Bearer", 180, ["sword"], 1, False),
    ("Fire Siphoner", 350, ["pitch"], 0, False),
]

rows = []
for name, gold, goods, medium, horse in installed:
    equip = sum(BUY[g] for g in goods) + medium * BUY["medium"]
    h = HORSE if horse else 0
    rows.append({"unit": name, "gold": gold, "goods": goods, "medium": medium,
                 "horse": horse, "equipment_equiv": equip, "horse_equiv": h,
                 "total": gold + equip + h})

# Native comparisons: gold from committed runtime/BYZANTINE_BALANCE_CANDIDATE.md:32-42
native = {
    "Knight": 40 + BUY["sword"] + BUY["heavy"] + HORSE,
    "Swordsman": 40 + BUY["sword"] + BUY["heavy"],
    "Maceman": 20 + BUY["mace"] + BUY["leather"],
    "Crossbowman": 20 + 58 + BUY["leather"],
    "Pikeman": 20 + 36 + BUY["heavy"],
    "Archer": 12 + BUY["bow"],
    "Spearman": 8 + BUY["spear"],
}
for r in rows:
    print(f"{r['unit']:14s} gold {r['gold']:4d} goods {'+'.join(r['goods']) or '-':14s} "
          f"medium {r['medium']} horse {str(r['horse']):5s} equip {r['equipment_equiv']:3d} "
          f"horse_eq {r['horse_equiv']:3d} total {r['total']:4d}")
print("native", native)
json.dump({"rows": rows, "native": native, "buy_per_item": BUY, "horse": HORSE},
          open(__file__.replace("offers_table.py", "offers_table.json"), "w"), indent=1)
