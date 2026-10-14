"""Exact frozen R1 pipeline with the sole Blender4.4 stamp API correction."""
import hashlib
from pathlib import Path

import bpy

original = Path(__file__).with_name('build_gold.py')
assert hashlib.sha256(original.read_bytes()).hexdigest() == '073face65981bec165f52a2692dd1f33ed5fb49cee1a197af9907d85d0111d87'
assert hasattr(bpy.context.scene.render, 'stamp_note_text'), 'Blender4.4 stamp RNA unavailable'
text = original.read_text()
old = 'scene.render.stamp_note ='
new = 'scene.render.stamp_note_text ='
assert text.count(old) == 1
corrected = text.replace(old, new)
assert corrected.replace(new, old) == text, 'Unexpected change beyond stamp API'
print('R40 GOLD V2: exact one-line stamp API correction', flush=True)
exec(compile(corrected, str(original), 'exec'), {'__name__': '__main__', '__file__': str(original)})
