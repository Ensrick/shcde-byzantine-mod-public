"""Actual contact samples and native clear/inside/equipped connection views."""
import bpy,json,hashlib,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';C=O/'candidate_e.blend';manifest=json.loads((O/'manifest_e.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];weights=[{g.group:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,weights
def tree(o):v,t,w=surface(o);return BVHTree.FromPolygons(v,t,all_triangles=True)
# Reopened A to C preservation regression, independent of fit calculations.
def mesh_signature(o):
 m=o.data;h=hashlib.sha256();h.update(np.array([tuple(v.co) for v in m.vertices],dtype=np.float32).tobytes());h.update(str([tuple(p.vertices) for p in m.polygons]).encode());h.update(str([x.name if x else None for x in m.materials]).encode())
 for uv in m.uv_layers:h.update(np.array([tuple(x.uv) for x in uv.data],dtype=np.float32).tobytes())
 h.update(str([[(g.group,g.weight) for g in v.groups] for v in m.vertices]).encode());return h.hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(O/'candidate_a.blend'),load_ui=False);orig={o.name:mesh_signature(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in manifest['new_hardware']};baseline={}
for f in [0,18,26,40,90]:
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];baseline[f]={p.name:np.array(p.matrix) for p in r.pose.bones}
assert sha(C)==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms'];board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];bg=bpy.data.objects['Varangian_Armour_BG'];rows=[]
assert all(mesh_signature(bpy.data.objects[n])==sig for n,sig in orig.items());preservation=[]
handgroups={g.index for g in arms.vertex_groups if g.name.endswith('_l') and g.name.startswith(('hand','index','middle','ring','pinky','thumb'))}
for f in [0,18,26,40,90]:
 sc.frame_set(f);bpy.context.view_layer.update();error=max(float(np.max(np.abs(baseline[f][p.name]-np.array(p.matrix)))) for p in rig.pose.bones);assert error<1e-6;preservation.append({'frame':f,'all_native_bone_matrix_error':error});v,t,w=surface(arms);ids={i for i,x in enumerate(w) if sum(x.get(j,0) for j in handgroups)>.95};ht=[tri for tri in t if all(i in ids for i in tri)];htree=BVHTree.FromPolygons(v,ht,all_triangles=True);bt=tree(board);row={'frame':f,'hand_vertices':len(ids),'hand_bracer_surface_pairs':len(htree.overlap(tree(bg))),'hand_board_surface_pairs':len(htree.overlap(bt)),'board_named_surface_pairs':{},'hand_hardware_surface_pairs':{}}
 for name in ['Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']:
  obj=bpy.data.objects.get(name)
  if obj and not obj.hide_render:row['board_named_surface_pairs'][name]=len(bt.overlap(tree(obj)))
 for name in manifest['new_hardware']:row['hand_hardware_surface_pairs'][name]=len(htree.overlap(tree(bpy.data.objects[name])))
 pairs=htree.overlap(tree(bg));digitgroups={g.index for g in arms.vertex_groups if g.name.endswith('_l') and g.name.startswith(('index','middle','ring','pinky','thumb'))};wrist=rig.matrix_world@rig.pose.bones['hand_l'].head;fore=(rig.matrix_world@rig.pose.bones['lowerarm_l'].tail-rig.matrix_world@rig.pose.bones['lowerarm_l'].head).normalized();contactids={i for ii,jj in pairs for i in ht[ii]};row['hand_bracer_classification']={'crossing_hand_triangles':len({ii for ii,jj in pairs}),'digit_weight_max':max([sum(w[i].get(g,0) for g in digitgroups) for i in contactids],default=0),'along_wrist_min_max_m':[min([(v[i]-wrist).dot(fore) for i in contactids],default=0),max([(v[i]-wrist).dot(fore) for i in contactids],default=0)]}
 assert all(pairs==0 for name,pairs in row['hand_hardware_surface_pairs'].items()),row;row['actual_hardware_body_surface_pairs']={}
 for target in ['Varangian_Armour_BG','Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']:
  ob=bpy.data.objects.get(target)
  if ob and not ob.hide_render:
   body=tree(ob);counts={name:len(body.overlap(tree(bpy.data.objects[name]))) for name in manifest['new_hardware']};assert all(n==0 for n in counts.values()),(target,counts);row['actual_hardware_body_surface_pairs'][target]=counts
 rows.append(row);print('ACTUAL_CONNECTION_CONTACTS',json.dumps(row),flush=True)
(O/'contact_samples_e.json').write_text(json.dumps({'state':'ACTUAL_SAMPLED_SURFACE_REPORT_NOT_VISUAL_APPROVAL','rows':rows,'limits':'Five poses, actual triangle crossings only; no continuous collision/containment certification. Hand/wood/wrap contact intentional only on grip surface; all mounts/band/board contacts disclosed. No relaxed gate.'},indent=2)+'\n',encoding='utf-8')
(O/'preservation_e.json').write_text(json.dumps({'original_mesh_geometry_uv_materials_weights_unchanged':len(orig),'all_original_bones':preservation,'source_a_sha256':sha(O/'candidate_a.blend'),'candidate_sha256':sha(C)},indent=2)+'\n')
sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();visible={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'};snapshots=[]
for o in [arms,bg]:
 groups={g.index for g in o.vertex_groups if g.name.endswith('_l') and g.name.startswith(('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))};e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();weights=[sum(g.weight for g in v.groups if g.group in groups) for v in m.vertices];tris=[t for t in m.loop_triangles if min(weights[i] for i in t.vertices)>.45];ids=sorted({i for t in tris for i in t.vertices});remap={v:i for i,v in enumerate(ids)};snapshots.append({'name':o.name,'coords':[tuple(e.matrix_world@m.vertices[i].co) for i in ids],'faces':[tuple(remap[i] for i in t.vertices) for t in tris],'mats':[x.name if x else None for x in m.materials],'face_mats':[t.material_index for t in tris],'uv':{u.name:[[tuple(u.data[j].uv) for j in t.loops] for t in tris] for u in m.uv_layers}});e.to_mesh_clear()
diagnostics=[]
for s in snapshots:
 me=bpy.data.meshes.new('Actual left arm diagnostic '+s['name']);me.from_pydata(s['coords'],[],s['faces']);me.update()
 for name in s['mats']:me.materials.append(bpy.data.materials[name] if name else None)
 for face,index in zip(me.polygons,s['face_mats']):face.material_index=index;face.use_smooth=True
 for name,values in s['uv'].items():
  uv=me.uv_layers.new(name=name)
  for face,coords in zip(me.polygons,values):
   for j,co in zip(face.loop_indices,coords):uv.data[j].uv=co
 ob=bpy.data.objects.new(me.name,me);sc.collection.objects.link(ob);diagnostics.append(ob)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(960,8);sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=960;sc.render.resolution_y=900;sc.render.use_motion_blur=False
normal=board.matrix_world.to_3x3().col[1].normalized();side=board.matrix_world.to_3x3().col[0].normalized();up=board.matrix_world.to_3x3().col[2].normalized();wrist=rig.matrix_world@rig.pose.bones['hand_l'].head;v,t,w=surface(arms);handpoints=[p for p,x in zip(v,w) if sum(x.get(i,0) for i in handgroups)>.95];hc=sum(handpoints,Vector())/len(handpoints);focus=(hc+wrist)/2;armfocus=(hc+rig.matrix_world@rig.pose.bones['lowerarm_l'].head)/2;records=[];folder=O/'native_e';folder.mkdir(exist_ok=False)
views=[('wrist_connection',-normal*.8+side*.5+up*.25,focus,.45,'wrist'),('inner_grip',-normal*.9+side*.45+up*.15,armfocus,.76,'inside'),('inner_strap',-normal*.8-side*.55+up*.1,armfocus,.76,'inside'),('whole_quarter',Vector((1.,-1.,.7)),Vector((0,0,.88)),2.15,'whole')]
for name,d,focus,size,case in views:
 keep=diagnostics+([board]+list(board.children_recursive) if case=='inside' else [])
 for obj in bpy.data.objects:
  if obj.type=='MESH':obj.hide_render=(visible.get(obj.name,True) if case=='whole' else obj not in keep)
 cam=sc.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size;bpy.context.view_layer.update();p=folder/(name+'.png');comp.shot(p);records.append({'view':name,'file':p.relative_to(R).as_posix(),'sha256':sha(p),'candidate_sha256':manifest['candidate_sha256'],'scope':'Full outfit' if case=='whole' else 'Actual evaluated left sleeve/bracer/glove surfaces with source UV/materials; torso/cloak/opposite arm hidden only for this diagnostic. No fake wrist geometry. Shield omitted only for wrist_connection.'});print('CONNECTION_RENDERED',name,flush=True)
(O/'render_e_receipt.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8');print('CONNECTION_INSPECTION_E_RENDERED',flush=True)
