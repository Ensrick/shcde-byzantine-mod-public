"""Pinned accepted Icon Bearer cloth recipe, freshly simulated for the cheer.

Only the reference-location interface differs. The cape, three hanging cloths,
pendant mass cages, conforming print, enabled colliders and solver samples are
the existing R86/R89 production method. Refuse changed helper bytes.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RECIPE = ROOT/'art/icon_bearer/review/tools/bake_walk_cloth_r86.py'
assert hashlib.sha256(RECIPE.read_bytes()).hexdigest() == '25470a652a739102410efbca62e775fe1224fddcc6dad206e7f9f6cad0d9192b'
RECIPE_TEXT = RECIPE.read_text(encoding='utf-8')
old = "PHYS = json.loads(Path('D:/CodexArtReviews/icon_bearer_free_cloth_r83f/physics_receipt.json').read_text())"
new = "PHYS_PATH = next(Path(a.split('=', 1)[1]) for a in sys.argv if a.startswith('--physics-reference='))\nPHYS = json.loads(PHYS_PATH.read_text(encoding='utf-8'))"
assert RECIPE_TEXT.count(old) == 1
RECIPE_TEXT = RECIPE_TEXT.replace(old, new)
old = "EXECUTED = Path(__file__).read_text(encoding='utf-8')"
assert RECIPE_TEXT.count(old) == 1
RECIPE_TEXT = RECIPE_TEXT.replace(old, 'EXECUTED = RECIPE_TEXT')
exec(compile(RECIPE_TEXT, str(__file__), 'exec'), globals())
