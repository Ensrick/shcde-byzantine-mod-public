"""Preserve failed scripts; correct checker import and scene-bound inventory."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=HERE/'check.py';s=p.read_text(encoding='utf-8');(HERE/'check_failed_import.py').write_text(s,encoding='utf-8')
s=s.replace('import common as h,gear_kit as gk,compare_preservation as cp','import hashlib\nimport anim_cookbook as ac,gear_kit as gk,compare_preservation as cp\nsha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()')
s=s.replace('h.sha(', 'sha(').replace('h.c.ac.play(', 'ac.play(')
p.write_text(s,encoding='utf-8')
p=HERE/'render.py';s=p.read_text(encoding='utf-8');(HERE/'render_failed_bounds.py').write_text(s,encoding='utf-8')
assert s.count('for o in bpy.data.objects:')==1
s=s.replace('for o in bpy.data.objects:', 'for o in scene.objects:')
p.write_text(s,encoding='utf-8')
