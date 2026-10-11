"""Checked bridge for fitted underlayers with complete native modifier RNA v3."""
from pathlib import Path
import hashlib
import json
import sys

own = Path(__file__).resolve().parent
selection = own / 'selected_authority_v3'
authority_path = selection / 'ADDITION_AUTHORITY.json'
authority = json.loads(authority_path.read_text(encoding='utf-8'))
recipe = own / 'audit_preservation/capture_fitted_addition_v3.py'
assert authority['mode'] == 'TWO_SOURCE_ARM_ELBOW_PATCHES_RADIAL_0_72_ONLY'
assert hashlib.sha256(recipe.read_bytes()).hexdigest() == authority['capture_recipe_sha256']
out = Path(sys.argv[-1])
assert out.is_absolute()
sys.argv = [str(recipe), '--', str(out), str(selection / 'ADDITION_PLAN.json'), str(authority_path)]
exec(compile(recipe.read_text(encoding='utf-8'), str(recipe), 'exec'),
     {'__name__': '__main__', '__file__': str(recipe)})
