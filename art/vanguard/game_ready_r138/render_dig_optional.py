"""Approved receiving dig using the pinned R137 provider, with optional scenery.

The approved source intentionally contains no preview Ground. Hide it when
present; do not create scenery or change any character/prop/action data.
"""
import hashlib
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'game_ready_r137'))
import render_dig as original

assert hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest() == '633f124d1caebea0b4f08920f2dc86313e832faf0b4b4d57435647537c3dc667'

def adapted():
    text = original.adapted()
    old = "bpy.data.objects['Ground'].hide_render=True"
    assert text.count(old) == 1
    return text.replace(old, "ground=bpy.data.objects.get('Ground');assert ground is None or ground.type=='MESH';\nif ground is not None:ground.hide_render=True")

if __name__ == '__main__':
    provider = H.parent/'game_ready_r135/render.py'
    exec(compile(adapted(), str(provider), 'exec'), {
        '__file__': str(H.parent/'game_ready_r137/render_dig.py'), '__name__': '__main__'})
