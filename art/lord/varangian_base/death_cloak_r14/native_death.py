"""Approved death motion, native gravity-only cape with an explicit floor.

Fresh output directory only. Retain source assets/actions, exact raw samples,
the editable solver setup and the independent display replay. No loop closure.
"""
import bpy, hashlib, json, sys
from pathlib import Path
here=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath)
assert sha(source)=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
recipe=here.parent/'rear_cloth_r10/reference_recipe_r12.py'
assert sha(recipe)=='59cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3'
code=recipe.read_text()
floor_code="""
# Native collision plane belongs only to this private cloak solve. Source body
# animation remains unmodified. Deliberately exclude it from protected originals.
floor_mesh=bpy.data.meshes.new('R14 solver floor')
floor_mesh.from_pydata([(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[],[(0,1,2,3)])
floor_mesh.update()
floor=bpy.data.objects.new('R14 cloak floor at z0',floor_mesh)
coll.objects.link(floor);floor.hide_render=True;floor.display_type='WIRE'
floor.modifiers.new('R14 floor collision','COLLISION')
floor.collision.thickness_outer=.004;floor.collision.thickness_inner=.001
floor.collision.cloth_friction=.05;floor.collision.use_culling=False
colliders.append(floor)
"""
for old,new in [
 ('P=Path(__file__).parent;', 'P=Path(__file__).parent.parent;'),
 ('OUT.mkdir(parents=True);', "OUT.mkdir(parents=True);(OUT/'effective_recipe.py').write_text(EFFECTIVE_CODE);"),
 ('assert len(colliders)>=8', 'assert len(colliders)>=8\n'+floor_code),
 ('s.bending_stiffness=.05;', 's.bending_stiffness=.0125;'),
 ('s.bending_damping=.2;', 's.bending_damping=.08;'),
]:
 assert code.count(old)==1,(old,code.count(old))
 code=code.replace(old,new)
CLOTH_CLOCK_SCALE=2
COLLAR_REARWARD_M=.045
HEADWIND_STRENGTH=0.
EFFECTIVE_CODE=code
exec(compile(code,str(recipe),'exec'),globals())
report.update(wrapper_sha256=sha(__file__),frozen_native_recipe_sha256=sha(recipe),
 effective_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
 action='Approved complete melee death; cloak only',floor_collision=dict(height=0,half_extent=5),
 scope='Native death cape simulation with floor and unchanged source body/weapon/assets/actions. No wind/noise, smoothing, projection, loop closure, sprites or installation.')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
print('## Death native cloth saved',candidate,flush=True)
