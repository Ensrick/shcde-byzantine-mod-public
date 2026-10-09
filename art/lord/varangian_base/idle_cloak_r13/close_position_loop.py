"""Reuse the frozen R12 small idle position closure, without changing its gates."""
import hashlib, json
from pathlib import Path

recipe = Path(__file__).parent.parent / 'idle_cloak_r12/close_position_loop.py'
digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
assert digest == '4cb3bf3095e74fd4ff22c54beebd8521b6f321c23a22d29e3a897330dddac842'
exec(compile(recipe.read_text(), str(recipe), 'exec'), globals())
r['frozen_position_closure_recipe_sha256'] = digest
(out / 'report.json').write_text(json.dumps(r, indent=2))
