"""Checked-runner bridge for the separate original-arm elbow patch audit."""
from pathlib import Path
import hashlib
import json
import sys

own = Path(__file__).resolve().parent
authority_path = own / 'ADDITION_AUTHORITY.json'
authority = json.loads(authority_path.read_text(encoding='utf-8'))
recipe = own / 'audit_preservation/capture_addition.py'
assert hashlib.sha256(recipe.read_bytes()).hexdigest() == authority['capture_recipe_sha256']
out = Path(sys.argv[-1])
assert out.is_absolute()
sys.argv = [str(recipe), '--', str(out), str(own / 'ADDITION_PLAN.json'), str(authority_path)]
exec(compile(recipe.read_text(encoding='utf-8'), str(recipe), 'exec'),
     {'__name__': '__main__', '__file__': str(recipe)})
