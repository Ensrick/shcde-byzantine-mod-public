"""Reuse exact R62 current-body/camera/light recipe with four new paint donors."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE.parent/'shields_team_r62/render.py').read_text(encoding='utf-8')
source=source.replace('sentinel_shields_team_r62/out','sentinel_shields_finish_r63/out')
source=source.replace("(UNIT/'shield_patterns_r15/APPROVED_PATTERNS.json')","(HERE/'candidate_inventory.json')")
exec(compile(source,str(__file__),'exec'))
