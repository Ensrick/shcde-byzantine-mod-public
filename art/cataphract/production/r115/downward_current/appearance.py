"""Exact-bind approved deltas only; original downward motion and physics retained."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/cataphract/review/relaxed_idle_r109'),str(R/'art/cataphract/review/wrist_connection_r111')]
import native as n
from wrist_metrics import surface
pre=n.read(H/'preflight.json');assert pre['compatible'];approved=pre['approved_forward'];target=pre['downward_original'];base=pre['forward_original']
def weights(o):return [{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]
def load(item):
 path=R/item['scene'];assert n.sha(path)==item['sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
load(base);basehand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];oldhand=weights(basehand);handco=n.c.digest([v.co[:] for v in basehand.data.vertices]);handmods=[(m.type,getattr(m,'vertex_group',None)) for m in basehand.modifiers]
load(approved);parts={}
for role in ['Torso','boots']:
 o=next(o for o in bpy.context.scene.objects if not o.hide_render and o.name.endswith('Full_Original_'+role));parts[role]={'co':[v.co[:] for v in o.data.vertices],'weights':weights(o)}
ch=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];newhand=weights(ch);assert handco==n.c.digest([v.co[:] for v in ch.data.vertices]);assert handmods==[(m.type,getattr(m,'vertex_group',None)) for m in ch.modifiers]
helmet=next(o for o in bpy.context.scene.objects if not o.hide_render and o.name.endswith('Cataphract_Helmet'));helmetmats=[m.name for m in helmet.data.materials];helmetgraphs=[n.graph(m) for m in helmet.data.materials]
load(target);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];before=n.protected();states={o.name:n.c.state(o) for o in s.objects};changed=[];patches={}
for role,part in parts.items():
 o=bpy.data.objects[pre['parts'][role]['target_object']];patch=pre['parts'][role];coids=patch['approved_coordinate_delta_vertices'];wids=patch['approved_weight_delta_vertices'];oldco=[o.data.vertices[i].co[:] for i in coids];oldw=weights(o)
 for i in coids:o.data.vertices[i].co=part['co'][i]
 for i in wids:
  for name in oldw[i]:
   if name in rig.data.bones:o.vertex_groups[name].remove([i])
  for name,value in part['weights'][i].items():
   if name in rig.data.bones:o.vertex_groups[name].add([i],value,'REPLACE')
 o.data.update();changed.append(o.name);patches[o.name]={'coordinate_ids':coids,'original_co':oldco,'final_co':[part['co'][i] for i in coids],'weight_ids':wids,'original_weights':[oldw[i] for i in wids],'final_weights':[part['weights'][i] for i in wids]}
hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];assert weights(hand)==oldhand and n.c.digest([v.co[:] for v in hand.data.vertices])==handco;hp=[]
for i,(old,new) in enumerate(zip(oldhand,newhand)):
 for name in old.keys()|new.keys():
  if old.get(name,0)==new.get(name,0):continue
  assert name not in rig.data.bones and name=='Varangian_Armour_Shown';g=hand.vertex_groups.get(name);assert g
  if name in new:g.add([i],new[name],'REPLACE')
  else:g.remove([i])
  hp.append({'id':i,'group':name,'old':old.get(name,0),'new':new.get(name,0)})
changed.append(hand.name);assert n.c.digest([v.co[:] for v in hand.data.vertices])==handco
with bpy.data.libraries.load(str(R/approved['scene']),link=False) as (src,dst):dst.materials=helmetmats
hm=next(o for o in s.objects if not o.hide_render and o.name.endswith('Cataphract_Helmet'));assert len(hm.data.materials)==len(dst.materials)
for i,(material,digest) in enumerate(zip(dst.materials,helmetgraphs)):assert n.graph(material)==digest;hm.data.materials[i]=material
s.frame_set(0);bpy.context.view_layer.update();after=n.protected()
for key,values in before.items():assert all(after[key].get(name)==val for name,val in values.items() if key!='meshes' or name not in changed),key
assert all(n.c.state(bpy.data.objects[name])==val for name,val in states.items() if name!=hm.name), 'Only helmet material assignment changes object state'
dest=W/'Cataphract_Downward_Current_Appearance_A.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec={'source':target['scene'],'source_sha256':target['sha256'],'approved_reference':approved,'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'protected_before':before,'source_states':states,'patches':patches,'hand_visibility_patch':hp,'original_fist_coordinates_sha256':handco,'helmet_materials':[m.name for m in hm.data.materials],'helmet_reference_graphs':helmetgraphs,'scope':'Exact-bind current cuff/shoulder deltas, same original fists with visibility only, approved helmet material. Target original complete action/recovery/rig/cloth/horse/equipment untouched. Clasp fit/native checks/visual review pending.'}
(H/'appearance_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8')
# Apply the same actual original-hand outer-rim gate over the whole target action.
left=n.read(R/'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json');rims={'l':next(v['original_rim_ids'] for k,v in left['parts'].items() if k.endswith('boots')),'r':n.read(R/'art/cataphract/review/wrist_connection_r111/_work/rim_raw_ids.json')['raw_vertex_ids']};outer=bpy.data.objects[pre['parts']['boots']['target_object']];rows=[]
for f in np.arange(0,100.1,.5):
 s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();q,t,raw,ws=surface(hand);v,vt,vr,vw=surface(outer);lookup={int(i):j for j,i in enumerate(vr)};row={'frame':float(f),'sides':{}}
 for side in ['l','r']:
  w=np.array(rig.matrix_world@rig.pose.bones['hand_'+side].head);e=np.array(rig.matrix_world@rig.pose.bones['lowerarm_'+side].head);axis=w-e;axis/=np.linalg.norm(axis);station=(q-w)@axis;rad=np.linalg.norm(q-w-station[:,None]*axis,axis=1);ids=set(np.flatnonzero((station>-.09)&(station<.10)&(rad<.11)));tri=np.array([face for face in t if all(int(i) in ids for i in face)],np.int32);assert len(tri)>20 and set(rims[side])<=set(lookup);tree=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True);row['sides'][side]=max(float(tree.find_nearest(Vector(v[lookup[i]]))[3]) for i in rims[side])
 rows.append(row)
maximum={side:max(x['sides'][side] for x in rows) for side in ['l','r']};out={'scene_sha256':rec['scene_sha256'],'samples':201,'maximum_outer_rim_to_original_hand_m':maximum,'rows':rows,'status':'MEASURED; unchanged10mm gate below'};(H/'wrist_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');assert max(maximum.values())<.010,maximum;out['status']='PASS finite complete-action cuff proximity';(H/'wrist_checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## Downward approved deltas',len(hp),'visibility entries, wrist maximum',maximum,flush=True)
