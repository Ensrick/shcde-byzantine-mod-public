"""Animate the wrist, not the grasp; retain every original native ROM bound."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import P
from build_r17 import Guard as FixedWristGuard


class WristGuard(FixedWristGuard):
    def __init__(self,rig):
        super().__init__(rig)
        del self.fixed[P+'RightHand']

