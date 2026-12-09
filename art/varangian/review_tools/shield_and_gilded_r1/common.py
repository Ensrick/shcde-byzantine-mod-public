"""Paths and frozen input for the Varangian appearance review."""
from pathlib import Path
import hashlib
import json

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[3]
VAR = ROOT/'art/varangian'
WORK = ROOT/'_work/varangian/shield_and_gilded_r1'
MEDIA = Path('C:/CodexArtReviews/byzantine-varangian-shield-and-gilded-r1')
SOURCE = WORK.parent/'danish_melee_early_ragdoll_r4/candidate.blend'
SOURCE_HASH = 'd61d2e929e2d3bb8c751b30acabd92ab6e2d05a6a4f1c97f951522b01f8f5ce9'
PATTERNS = {'petals':'varangian_petals', 'cross':'varangian_cross',
            'chi_rho':'chi_rho', 'four_discs':'four_discs_cross'}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def write(name, value):
    with (WORK/name).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2)
        stream.write('\n')
