"""Shape existing shoe/sole forefeet into modest pointed upturned tips."""
import bpy,sys,json,hashlib,math,shutil
from pathlib import Path
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools')]
import preservation as pv,gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();probe=json.loads((H/'probe.json').read_text());selection=json.loads((H/'toe_selection.json').read_text());src=Path(probe['source']);assert sha(src)==probe['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
geometry=pv.geometry_snapshot();poses=pv.poses();world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
ob=bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2'];me=ob.data;parts={p['id']:p for p in probe['meshes'][ob.name]['parts']}
params={'toe_start_y_m':-.070,'extension_m':.058,'rise_m':.030,'tip_width_fraction':.28,'profile_power':3}
fit=json.loads((H/'stirrup_fit.json').read_text());assert any(t['start_y']==params['toe_start_y_m'] and t['no_contact_increase'] for t in fit['trials'])
oldco=[v.co.copy() for v in me.vertices];normals=[n.vector.copy() for n in me.corner_normals];encoded_normals=[tuple(v.value) for v in me.attributes['custom_normal'].data];changed=[];mapping=[];jac={}
for side,indices in [('left',(18,20)),('right',(66,68))]:
 ids=sorted(set(parts[indices[0]]['vertices'])|set(parts[indices[1]]['vertices']));end=min(oldco[i].y for i in ids);start=params['toe_start_y_m'];span=start-end
 front=[oldco[i].x for i in ids if oldco[i].y<end+.014];center=sum(front)/len(front)
 for i in ids:
  p=oldco[i];t=min(1,max(0,(start-p.y)/span))
  if t==0:continue
  q=t**3;sx=1-(1-params['tip_width_fraction'])*q
  me.vertices[i].co=Vector((center+(p.x-center)*sx,p.y-params['extension_m']*q,p.z+params['rise_m']*q))
  dq=-3*t*t/span
  J=Matrix(((sx,-(1-params['tip_width_fraction'])*(p.x-center)*dq,0),(0,1-params['extension_m']*dq,0),(0,params['rise_m']*dq,1)))
  assert J.determinant()>.25
  jac[i]=J.inverted().transposed();changed.append(i)
 mapping.append({'side':side,'shoe_sole_component_ids':indices,'toe_end_y_m':end,'start_y_m':start,'point_center_x_m':center,'vertices':ids})
for loop in me.loops:
 if loop.vertex_index in jac:normals[loop.index]=(jac[loop.vertex_index]@normals[loop.index]).normalized()
me.update();me.normals_split_custom_set(normals)
# Re-encoding all custom normals can shift unrelated armor shading. Restore
# exact source INT16_2D codes outside toe vertex fans, not just float normals.
normal_vertices={v for f in me.polygons if any(i in jac for i in f.vertices) for v in f.vertices}
normal_loops={l.index for l in me.loops if l.vertex_index in normal_vertices}
attribute=me.attributes['custom_normal']
for i,val in enumerate(encoded_normals):
 if i not in normal_loops:attribute.data[i].value=val
me.update();bpy.context.view_layer.update()
now=pv.geometry_snapshot()
for name,g in geometry.items():
 if name!=ob.name:assert now[name]==g,name
assert pv.poses()==poses
for name,w in world.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
assert all((me.vertices[i].co-oldco[i]).length<1e-8 for i in range(len(oldco)) if i not in jac)
folder=H/'_work'
disk_folder=Path('D:/CodexArt/shcde-mameluke-design/design_r22')
if disk_folder.exists() or (shutil.disk_usage(H).free<512*1024**2 and Path('D:/').exists()):folder=disk_folder
dest=folder/'Mameluke_Pointed_Upturned_Boots_R22.blend';dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':probe['source_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'changed_object':ob.name,'changed_vertices':sorted(changed),'affected_normal_loops':sorted(normal_loops),'foot_regions':mapping,'profile_parameters':params,'scope':'Existing shoe and sole toe coordinates and their adjoining vertex-fan normals only. Unrelated custom normal codes restored exactly. Heels/ankles/greaves, weights, UVs, materials, rig pose, pattern and stirrups unchanged.','author_review':'pending','coverage':'Static model geometry review, not complete riding/attack clearance or sprites/deployment'}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R22 saved',len(changed),m['candidate_sha256'],flush=True)
