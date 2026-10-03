"""Aim-only correction to the frozen game export. Approved art remains unchanged.

The complete earlier thirteen banks keep their original provenance. Only low
and high aim banks use this revision, with the receipt's actual return labels.
"""
from unit_fire_siphoner_gpu_game import *
from unit_fire_siphoner_gpu_game import Posing as FrozenPosing

INPUTS = INPUTS + ('runtime/preview/tools/unit_fire_siphoner_gpu_game.py',)

class Posing(FrozenPosing):
    def mapping(self, block, phase, alt):
        if block not in ('private_aim_low', 'private_aim_high'):
            return super().mapping(block, phase, alt)
        label = block.removeprefix('private_')
        p = phase + 1
        if p <= 8:
            return 'ready_to_' + label, 1 + (p-1)*24/7
        if p <= 24:
            return label, 1
        return label + '_to_ready', 1 + (p-25)*24/7
