"""R11: preserve stable native cloth, remove the obsolete duplicate print.

Earlier free/weaker-support trials are frozen with their executed recipes.
The source native material passes hanging checks. Its display had a second
stale print. Avoid altering the preserved solver to repair that display bug.
"""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
recipe=ROOT/'art/icon_bearer/review/tools/bake_walk_cloth_r86.py'
assert hashlib.sha256(recipe.read_bytes()).hexdigest()=='25470a652a739102410efbca62e775fe1224fddcc6dad206e7f9f6cad0d9192b'
code=recipe.read_text(encoding='utf-8')
def swap(old,new):
    global code
    assert code.count(old)==1,old
    code=code.replace(old,new)
swap("PHYS = json.loads(Path('D:/CodexArtReviews/icon_bearer_free_cloth_r83f/physics_receipt.json').read_text())",
     "PHYS_PATH=next(Path(a.split('=',1)[1]) for a in sys.argv if a.startswith('--physics-reference='))\nPHYS=json.loads(PHYS_PATH.read_text())")
swap("EXECUTED = Path(__file__).read_text(encoding='utf-8')",'EXECUTED = code')
swap("origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']", "origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']\norigprint.hide_render=True;origprint.hide_viewport=True # binding master, not a second drawn print")
swap("'banner_recipe': 'R84D proxies copied verbatim (sewn crossbar edge, soft .20 goals, Wind 65 / Flow 1, dense standard collider); targets follow the standard.'",
     "'banner_recipe': 'R11 preserves R84D native material/constraints/forces verbatim after rejected free/weaker-support trials: original sewn pins and .20 soft goals, Wind65/Flow1/noise0, original quality14/collision4/air4/bend damping2, dense standard collider. Original cloth/ornament proxies/print binding retained, old master print hidden, only new native-conforming print drawn. Targets follow the complete synchronous cheer.'")
exec(compile(code,str(__file__),'exec'),globals())
