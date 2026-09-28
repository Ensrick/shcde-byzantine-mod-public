"""Isolated double-cadence Sentinel run candidate; all other slots stay installed."""
from pathlib import Path
from unit_sentinel import *  # noqa: F401,F403

REPO = Path(__file__).resolve().parents[3]
BLEND = REPO / 'art' / 'sentinel' / 'jog_candidate' / 'Sentinel_Actions_Double_Cadence.blend'
UNIT = 'Sentinel'
BLOCKS = ['run']
INPUTS = ('art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend',)
