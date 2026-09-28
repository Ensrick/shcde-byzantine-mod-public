"""Isolated Sentinel jog candidate; only the run block uses this module."""
from pathlib import Path
from unit_sentinel import *  # noqa: F401,F403

REPO = Path(__file__).resolve().parents[3]
BLEND = REPO / 'art' / 'sentinel' / 'jog_candidate' / 'Sentinel_Actions_Grounded.blend'
UNIT = 'Sentinel'
BLOCKS = ['run']
INPUTS = ('art/sentinel/jog_candidate/Sentinel_Actions_Grounded.blend',)
