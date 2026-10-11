"""Bounded face-bearing anatomical anchors and complete head attachment ownership."""
from pathlib import Path
import bpy,json,numpy as np,sys
H=Path(__file__).resolve().parent;S=json.loads((H.parent.parent/'design_r92/scene_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();r=bpy.data.objects[S['assembly']['actor_rig']]
head=bpy.data.objects['CC0_Head_Only'];base=np.array([v.co[:] for v in head.data.vertices]);
for i,p in zip(S['assembly']['lower_neck_changed'],S['assembly']['lower_neck_original']):head.data.vertices[i].co=p
head.data.update();bpy.context.view_layer.update()
def pts(o):
 attr=o.data.attributes.new(name='R93_POSE_ID',type='INT',domain='POINT');attr.data.foreach_set('value',np.arange(len(o.data.vertices),dtype=np.int32));e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();used=sorted({i for p in m.polygons for i in p.vertices});v=np.array([o.matrix_world@m.vertices[i].co for i in used]);ids=np.array([m.attributes[attr.name].data[i].value for i in used]);e.to_mesh_clear();o.data.attributes.remove(attr);return v,ids
v,ids=pts(head);d=json.loads((H.parent.parent/'design_r92/anatomy.json').read_text())['scale']['objects']['CC0_Head_Only'];cutids=sorted({i for x in d['lower_boundary_edges'] for i in x['ids']});
def row(points):return dict(count=len(points),center=points.mean(0).tolist(),bounds=[points.min(0).tolist(),points.max(0).tolist()]) if len(points) else dict(count=0)
eyes,ei=pts(bpy.data.objects['CC0_Eyes']);ez=eyes[:,2].mean();faceids=[]
for i in ids:
 w={head.vertex_groups[q.group].name:q.weight for q in head.data.vertices[i].groups}
 if w.get('Head',0)>.8:faceids.append(i)
face=v[np.isin(ids,faceids)];jaw=face[(face[:,2]<ez-.065)&(face[:,2]>ez-.125)&(abs(face[:,0])<.05)&(face[:,1]<-.355)]
ear=face[(abs(face[:,0])>.09)&(face[:,2]>ez-.055)&(face[:,2]<ez+.035)]
neckbase=v[np.isin(ids,cutids)]
tor=bpy.data.objects['Mameluke_R88_Cataphract_R83_Full_Original_Torso'];tv,ti=pts(tor);collar=tv[(abs(tv[:,0])<.14)&(tv[:,2]>1.98)&(tv[:,1]<-.16)&(tv[:,1]>-.46)]
attachments=[]
for o in s.objects:
 if o.hide_render:continue
 mods=[x for x in o.modifiers if x.type=='ARMATURE' and x.object==r]
 if o.parent==r and o.parent_bone=='Head':attachments.append(dict(object=o.name,kind='Head-bone parent',matrix_world=np.array(o.matrix_world).tolist(),parent_inverse=np.array(o.matrix_parent_inverse).tolist(),basis=np.array(o.matrix_basis).tolist(),modifiers=[dict(name=x.name,type=x.type,armature=getattr(getattr(x,'object',None),'name',None)) for x in o.modifiers]))
 elif o.type=='MESH' and mods:
  weighted={o.vertex_groups[q.group].name for p in o.data.vertices for q in p.groups if q.weight>.01};related=weighted & {'Head','neck_01'}
  if related:attachments.append(dict(object=o.name,kind='weighted skin',groups=sorted(related),modifiers=[x.name for x in mods]))
out=dict(source=S['scene'],source_sha256=S['scene_sha256'],source_neck_restored=True,anchors=dict(actual_lower_cut=row(neckbase),eye_surface=row(eyes),weighted_head=row(face),jaw_front_selection=row(jaw),ear_lateral_selection=row(ear),collar_spatial_band=row(collar)),attachments=attachments,criterion_disclosure='Jaw and ears are explicit bounded spatial source selections, not clinical landmarks. Collar band includes adjacent armor; review material-specific collar before fitting. Original scalp mask unchanged in this diagnostic. No native save.')
(H/'anchors.json').write_text(json.dumps(out,indent=2));print('## anchors',json.dumps(out['anchors']),flush=True);print('## head attachments',json.dumps(attachments),flush=True)
