"""Adapt the accepted overhead cape recipe to the untouched R7 third attack.

Separate original fitted mantle and a native hanging sheet, as on the reference.
This is a reference-based configuration transfer, not an isolated causal test.
"""
import bpy,sys,hashlib
from pathlib import Path
source=Path(bpy.data.filepath)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='d4902b2a11b41b5bc1fcda473db90cfb8d1e6d2863effed2403f798967b59907'
recipe=Path(__file__).with_name('reference_recipe_r12.py')
code=recipe.read_text()
assert hashlib.sha256(recipe.read_bytes()).hexdigest()=='59cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3'
code=code.replace('P=Path(__file__).parent;', 'P=Path(__file__).parent.parent;')
code=code.replace('OUT.mkdir(parents=True);', "OUT.mkdir(parents=True);(OUT/'recipe_effective.py').write_text(EFFECTIVE_CODE);")
CLOTH_CLOCK_SCALE=2;COLLAR_REARWARD_M=.045;HEADWIND_STRENGTH=600.
EFFECTIVE_CODE=code
exec(compile(code,str(recipe),'exec'),globals())
report['reference_setup']='D:/CodexArtBackups/lord-varangian/codex_attachment_r12/overhead_60fpsC/Lord_Overhead_NATIVE_SETUP.blend'
report['reference_recipe_sha256']=hashlib.sha256(recipe.read_bytes()).hexdigest()
report['recipe_effective_sha256']=hashlib.sha256(code.encode()).hexdigest()
report['scope']='Reference R12 overhead native cape construction/settings transferred to untouched R7 third-attack body/mantle/equipment. Not an isolated coefficient test; not author-approved/exported/installed.'
(OUT/'report.json').write_text(json.dumps(report,indent=2))
