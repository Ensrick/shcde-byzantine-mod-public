"""Direct frozen-recipe adapter: native floor, mace and left-collar allowance.

No nested adapter execution. Expanded recipe is dry compiled and retained before
any solver operation. Original approved source body/assets/actions stay intact.
"""
import bpy,hashlib,json,sys
from pathlib import Path
here=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath)
assert sha(source)=='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
recipe=here.parent/'rear_cloth_r10/reference_recipe_r12.py'
assert sha(recipe)=='59cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3'
floor_code="""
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
allowance="for row in range(4):\n for col in range(6):grid[row,col,0]-=.035*(1-row/4)*(1-col/6)\n"
marker="mantle_bind=bool(globals().get('MANTLE_SURFACE_BIND',False));surface_bindings={}"
code=recipe.read_text()
for old,new in [
 ('P=Path(__file__).parent;','P=Path(__file__).parent.parent;'),
 ('OUT.mkdir(parents=True);',"OUT.mkdir(parents=True);(OUT/'effective_recipe.py').write_text(EFFECTIVE_CODE);"),
 ('assert len(colliders)>=8','assert len(colliders)>=8\n'+floor_code),
 ('collider_names=[',"collider_names=['Lord_Mace',"),
 (';colliders.append(ob)',";colliders.append(ob)\n if n=='Lord_Mace':ob.collision.thickness_outer=.01"),
 ('s.bending_stiffness=.05;','s.bending_stiffness=.0125;'),
 ('s.bending_damping=.2;','s.bending_damping=.08;'),
 (marker,allowance+marker),
]:
 assert code.count(old)==1,(old,code.count(old))
 code=code.replace(old,new)
CLOTH_CLOCK_SCALE=2;COLLAR_REARWARD_M=.060;HEADWIND_STRENGTH=0.
EFFECTIVE_CODE=code
compiled=compile(code,str(recipe),'exec')
exec(compiled,globals())
report.update(wrapper_sha256=sha(__file__),frozen_native_recipe_sha256=sha(recipe),effective_recipe_sha256=hashlib.sha256(code.encode()).hexdigest(),
 action='Approved complete melee death; cloak only',floor_collision=dict(height=0,half_extent=5),
 attachment='Original chest matrix;60mm rear fitting allowance',mace_collision_margin_m=.01,displayed_mantle='R2 physical cloak | Shoulder wrap',
 left_collar_cut_allowance_m=.035,left_collar_columns=6,left_collar_rows=4,
 scope='Native death cape with private floor/equipped collision and initial collar cut allowances. Exact raw solve, source body/weapon/assets/actions preserved; no wind/noise, projection, smoothing, loop closure, sprites or install.')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
print('## Direct native death candidate',candidate,flush=True)
