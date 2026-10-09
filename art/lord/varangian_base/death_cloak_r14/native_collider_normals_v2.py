"""An original without collision settings is already separate from the clone."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('native_collider_normals.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='753f70dbe22a5b4dc00a6b16cce894c2bcdb4f64055ded7c741d8f8e0b0fafe7'
code=base.read_text();old='assert ob.collision.as_pointer()!=original.collision.as_pointer();'
assert code.count(old)==1
code=code.replace(old,'assert original.collision is None or ob.collision.as_pointer()!=original.collision.as_pointer();')
exec(compile(code,str(base),'exec'),globals())
