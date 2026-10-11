"""Refuse a missing/wrong loaded scene before executing any model recipe."""
import bpy,hashlib,os
from pathlib import Path
expected=Path(os.environ['LORD_R30_SCENE']).resolve();loaded=Path(bpy.data.filepath).resolve()
assert bpy.data.filepath and loaded==expected,(str(loaded),str(expected))
assert hashlib.sha256(loaded.read_bytes()).hexdigest()==os.environ['LORD_R30_HASH']
raw=Path(os.environ['LORD_R30_RECIPE_SNAPSHOT']).read_bytes()
assert hashlib.sha256(raw).hexdigest()==os.environ['LORD_R30_RECIPE_HASH']
recipe=os.environ['LORD_R30_RECIPE']
exec(compile(raw,recipe,'exec'),{'__name__':'__main__','__file__':recipe})
