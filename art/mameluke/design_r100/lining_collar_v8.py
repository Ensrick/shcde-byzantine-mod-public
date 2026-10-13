from pathlib import Path
import sys,json,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c,section_socket_v7 as section_socket
from fit_cuff import skin_world_matrix
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256']
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r100/Mameluke_R100_Cleared_Cuffs_Fitted_Wrist_Collar_v8.blend');assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1);protected=c.a.snapshot()
source=bpy.data.objects[c.common.HAND];boundary=section_socket.identify();points=np.array(boundary['points']);n=len(points)
(H/'visible_wrist_section_v8.json').write_text(json.dumps(boundary,indent=2),encoding='utf-8')
w,d=c.axis();axial=(points-w)@d;radial=points-w-axial[:,None]*d;center=radial.mean(0)
# Fit the back lip to the actual armor rim, not the nominal bone centerline.
ids,rim,rt=c.raw_selection(bpy.data.objects[c.ARMOR[1]])
band=rim[rt>-.035];assert len(band)>15
back_center=np.median(band,axis=0);back_axial=float(np.median((band-w)@d));back_center=back_center-d*(np.dot(back_center-w,d)-back_axial)
front_center=points.mean(0);front_radial=points-front_center
targets=list(points)+[back_center+(p-front_center)*1.05 for p in points]
weights=[{'hand_r':1.} for _ in points]+[{'lowerarm_r':1.} for _ in points]
faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
scores=[]
for f in faces:
 p=np.array([targets[i] for i in f]);scores.append(float(np.dot(np.cross(p[1]-p[0],p[2]-p[0]),d)))
if sum(scores)<0:faces=[tuple(reversed(f)) for f in faces]
mesh=bpy.data.meshes.new('R100 fitted visible-wrist lining');mesh.from_pydata([list(p) for p in targets],[],faces);mesh.materials.append(bpy.data.materials[boundary['material']]);uv=mesh.uv_layers.new(name='UVMap')
for q in uv.data:q.uv=boundary['palette_uv']
lining=source.copy();lining.data=mesh;lining.name='Mameluke_R100_Fitted_Wrist_Lining';bpy.context.collection.objects.link(lining)
for m in list(lining.modifiers):
 if m.type=='MASK':lining.modifiers.remove(m)
assert len(lining.vertex_groups)==0
for g in source.vertex_groups:lining.vertex_groups.new(name=g.name)
for i,ws in enumerate(weights):
 for name,weight in ws.items():lining.vertex_groups[name].add([i],weight,'REPLACE')
for i,target in enumerate(targets):mesh.vertices[i].co=(np.linalg.inv(skin_world_matrix(lining,mesh.vertices[i]))@np.append(target,1))[:3]
mesh.update();bpy.context.view_layer.update();assert c.a.err(c.a.surface(lining),np.array(targets))<2e-5
for p in mesh.polygons:p.use_smooth=True
lining['anatomy_role']='Wrist lining fitted to actual capped glove surface section; no hidden hand geometry restored'
c.a.verify_protected(protected)
r=bpy.data.objects[c.a.ACTOR];hand_frame=r.matrix_world@r.pose.bones['hand_r'].matrix;front_local=np.array([list(hand_frame.inverted()@__import__('mathutils').Vector(p)) for p in points])
def check():
 rows=[]
 for f in np.arange(1,145.1,4):
  c.a.frame(float(f));r=bpy.data.objects[c.a.ACTOR];hf=r.matrix_world@r.pose.bones['hand_r'].matrix;expected=np.array([list(hf@__import__('mathutils').Vector(p)) for p in front_local])
  actual=c.a.surface(lining);err=c.a.err(actual[:n],expected);assert err<2e-5,('Visible wrist-boundary drift',f,err)
  contact=c.contact();assert contact['crossing_pairs']==0;rows.append({'frame':float(f),'wrist_boundary_error_m':err,'original_cuff_hand_crossings':contact['crossing_pairs']})
 return rows
checks=check();c.a.frame(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=c.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));lining=bpy.data.objects['Mameluke_R100_Fitted_Wrist_Lining'];source=bpy.data.objects[c.common.HAND];reopened=check();c.a.verify_protected(protected)
assert c.a.g.sha(S['scene'])==S['scene_sha256']
(H/'lining_v8_scene_receipt.json').write_text(json.dumps({'scene':str(out),'scene_sha256':digest,'source_scene_sha256':S['scene_sha256'],'boundary_vertices':n,'lining_vertices':2*n,'lining_faces':len(faces),'checks':checks,'reopened_checks':reopened,'original_meshes_pose_and_materials_unchanged':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8')
print('## Visible wrist lining saved/reopened',n,len(checks),flush=True)
