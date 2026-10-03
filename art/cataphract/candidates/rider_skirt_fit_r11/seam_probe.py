import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import gear_kit as gk,model
rec=json.loads((OUT/'manifest.json').read_text());out={}
for stage,file in [('before',R/rec['contract']['source']),('after',R/rec['scene'])]:
 bpy.ops.wm.open_mainfile(filepath=str(file));bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians(90);bpy.context.view_layer.update();ob=bpy.data.objects[model.NAME];raw,adj,parts=model.regions(ob);co,tr=gk.world_mesh(ob)
 trees={}
 for i in [0,1,2,3,9]:
  ids=set(parts[i]);tt=[list(t) for t in tr if all(int(v) in ids for v in t)];trees[i]=BVHTree.FromPolygons(co.tolist(),tt,all_triangles=True)
 pairs={str((i,j)):len(trees[i].overlap(trees[j])) for i,j in [(0,1),(0,9),(1,9),(0,2),(1,2),(9,2),(0,3),(1,3),(9,3)]}
 rig=bpy.data.objects['AnimalArmature'];target=rig.matrix_world@Vector((0,-.32,1.40));direction=Vector((0,math.cos(math.radians(14)),-math.sin(math.radians(14))))
 cam=gk.ensure_camera('R11_Hem_Probe');gk.aim_camera(cam,target,direction,.88);bpy.context.view_layer.update()
 hits=[]
 for px,py in [(480,425),(480,432),(490,417),(465,423),(475,435)]:
  origin=cam.matrix_world@Vector(((px/900-.5)*.88,(.5-py/900)*.88,0));candidates=[]
  for o in bpy.context.scene.objects:
   if o.type=='MESH' and not o.hide_render:
    tree=gk.world_bvh(o);hit,n,face,d=tree.ray_cast(origin,direction,40)
    if hit is not None:
     entry={'object':o.name,'distance':d,'triangle':face}
     if o==ob:
      tri=tr[face];entry['components']=[i for i,p in enumerate(parts) if any(int(v) in p for v in tri)];entry['raw_z']=raw[tri,2].tolist()
     candidates.append(entry)
  hits.append({'pixel':[px,py],'surfaces':sorted(candidates,key=lambda e:e['distance'])[:3]})
 out[stage]={'component_contacts':pairs,'rays':hits}
(OUT/'seam_probe.json').write_text(json.dumps(out,indent=2));print('## hem seam probe',json.dumps(out),flush=True)
