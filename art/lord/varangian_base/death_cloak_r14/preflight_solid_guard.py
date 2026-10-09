"""Thin helmet wall must clear all39 actual animated attachment targets."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from solid_helmet_guard import add_solid_guard
folder=Path(bpy.data.filepath).parent;cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();proxy,scale=add_solid_guard(cl.collision_settings.collection)
s=json.loads((folder.parent/'front_socket_preflight_v2.json').read_text());ids=list(range(1491,1491+33))+s['front_pins'];required=.005;minimum=1e9;bad=[];max_scale=0
for k in range(649):
 f=120+k/2;i=int(f);a=f-i;bpy.context.scene.frame_set(i,subframe=a);bpy.context.view_layer.update();max_scale=max(max_scale,float(np.linalg.svd(np.array(proxy.matrix_world.to_3x3()),compute_uv=False).max()))
 tree=gk.world_bvh(proxy);A=cloth.data.shape_keys.key_blocks[f'Neckline target {i:03d}'];B=cloth.data.shape_keys.key_blocks[f'Neckline target {min(i+1,444):03d}']
 for index in ids:
  p=np.array(A.data[index].co)*(1-a)+np.array(B.data[index].co)*a;d=float(tree.find_nearest(p)[3]);minimum=min(minimum,d)
  if d<required:bad.append(dict(frame=f,index=index,distance=d))
 if k%100==0:print('## Thin helmet wall preflight',f,'bad',len(bad),flush=True)
passed=not bad and max_scale<=scale+1e-6
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=len(ids),minimum_distance=minimum,required_gap=required,unsafe=bad,
 proxy_vertices=len(proxy.data.vertices),proxy_faces=len(proxy.data.polygons),max_world_wall_thickness_m=.002*max_scale/scale,bone_parent=proxy.parent_bone,pass_guard=passed,
 scope='Welded and solidified2mm maximum thin wall with closed outward-normal surfaces, retaining helmet neck opening and source appearance. All39 actual animated targets checked at649 samples for5mm margin. Not a full cloth simulation or universal nonconvex containment certificate.')
(folder/'solid_guard_preflight.json').write_text(json.dumps(result,indent=2));print('## Thin helmet wall result',passed,minimum,flush=True);assert passed,bad[:3]
