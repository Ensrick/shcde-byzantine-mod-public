"""Render only the three B4 longer-reach melee blocks with the approved B3 grip.

This wrapper leaves the production renderer and approved action files untouched.
Pass --out to an isolated candidate directory and --blocks melee_level melee_up
melee_down. The caller is responsible for finishing and reviewing the frames.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_hoplite_b3 as b3  # noqa: E402


MELEE = {"melee_level": "melee", "melee_up": "melee_up", "melee_down": "melee_down"}
source_original = b3.b3_source


def b4_source(block, spec):
    if block in MELEE:
        state = MELEE[block]
        label = {"melee": "Level", "melee_up": "Up", "melee_down": "Down"}[state]
        return f"b4_melee/{state}.json", f"Hoplite_B4_Melee_{label}_Phases"
    return source_original(block, spec)


b3.b3_source = b4_source
b3.main()
