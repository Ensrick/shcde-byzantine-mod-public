"""Iterate the fitted pieces on a private proof; no production rig rebuild."""
import bpy,sys,json
import math
from pathlib import Path
from types import SimpleNamespace as NS
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r3'
sys.path[:0]=[str(Path(__file__).parent),str(R/'art/tools')]
from fitted_armor import Armor
import anim_cookbook as ac
import gear_kit as gk
old=[o for o in bpy.data.objects if o.name.startswith('Cataphract_R3_') and o.type=='MESH']
for o in old:bpy.data.objects.remove(o,do_unlink=True)
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
sc=NS(horse_mesh=horse,horse=next(m.object for m in horse.modifiers if m.type=='ARMATURE'))
st=NS(sc=sc,barding=NS(hide_render=True),skirt=NS(obj=NS(hide_render=True)))
armor=Armor(NS(st=st,cc=NS(hc=NS(ac=ac))))
# Pin the same source idle scene/cameras. Only new armor is rebuilt.
cam=bpy.context.scene.camera
print('## quick fit shape',armor.report(),flush=True)
bpy.context.view_layer.update()
hv,ht=ac.world_mesh(horse)
from mathutils.bvhtree import BVHTree
tree=BVHTree.FromPolygons(hv.tolist(),ht.tolist(),all_triangles=True)
check={}
for ob in armor.objects:
 v,t=ac.world_mesh(ob);bt=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
 check[ob.name]=len(bt.overlap(tree))
print('## quick contacts',check,flush=True)
print('## source modifiers',[(m.name,m.type) for m in horse.modifiers], 'matrix',list(map(list,horse.matrix_local)),flush=True)
path=OUT/'_work/quick_fit_contacts.json';path.write_text(json.dumps(check,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_quick_fit.blend'))
if '--render' in sys.argv:
 tt=sc.horse.parent.parent
 print('## turntable',tt.name,flush=True)
 cameras=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())['cameras']
 for f in (5,7):
  tt.rotation_euler.z=math.radians((3-f)*45);bpy.context.view_layer.update()
  gk.aim_camera(cam,Vector(cameras[str(f)]['target']),Vector((0,math.cos(math.radians(30)),-.5)),cameras[str(f)]['ortho'])
  gk.render_png(cam,str(OUT/f'_work/quick_f{f}.png'),(640,640))
