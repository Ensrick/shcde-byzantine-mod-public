"""R5: keep verified R4 motion; add actual current equipment cape colliders.

R4's accepted historical cloth recipe had only its old body proxy set. Its
actual equipped audit found cape crossings of helmet, pole and current torso.
No motion/filter/projected cloth repair: native simulation sees current meshes.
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
swap('EXECUTED = Path(__file__).read_text(encoding=\'utf-8\')','EXECUTED = code')
swap("origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']", "origprint = bpy.data.objects['IB_R45_Conforming_Eagle_Print']\norigprint.hide_render=True;origprint.hide_viewport=True")
swap("pf = body['frames']['phase_frames']; s0, s1 = pf[17], pf[23]; akeys = []", "s0,s1=body['frames']['action'][0]+(47.112803871180276-25),body['frames']['action'][0]+(61.666666666666664-25); akeys=[]")
needle="cm.collision_settings.collection = coll\nif CAPE_SCABBARD:"
addition="""cm.collision_settings.collection = coll
# Current rendered equipment, retained native skin/parents/constraints.
assert CAPE_SCABBARD and SLEEVES and GROUND, 'Use the full equipped R5 collision route'
actual_names=('IB_Helmet10_shell','IB_Varangian_Lamellar_Torso','IB_Scabbard_Belt_Hanger','IB_Icon_Standard','IB_Spathion')
for n in actual_names:
    src_actual=bpy.data.objects[n]
    assert src_actual.type=='MESH' and not src_actual.hide_render and len(src_actual.data.polygons)>0,n
    actual=src_actual.copy();actual.data=src_actual.data.copy();actual.name=PFX+'Actual_CapeCollider_'+n
    coll.objects.link(actual);actual.animation_data_clear();actual.hide_render=True;actual.hide_viewport=False
    actual['collision_source']=n
    if not any(m.type=='COLLISION' for m in actual.modifiers):actual.modifiers.new('Actual equipped cape collision','COLLISION')
    actual.collision.thickness_outer=.003;actual.collision.thickness_inner=.001
    actual.collision.cloth_friction=.05;actual.collision.use_culling=False;actual.collision.use_normal=False
cm.collision_settings.collection=coll
if CAPE_SCABBARD:"""
swap(needle,addition)
swap("'cape_air_damping': CAPE_AIR,", "'actual_equipped_cape_colliders': list(actual_names), 'cape_air_damping': CAPE_AIR,")
exec(compile(code,str(__file__),'exec'),globals())
