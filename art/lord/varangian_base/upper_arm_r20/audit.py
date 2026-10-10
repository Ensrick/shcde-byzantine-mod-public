"""Reopen baseline/candidate; prove original biceps restored and action preserved."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
candidate=Path(bpy.data.filepath);source=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r19/replay_v1/Lord_Armed_Walk_R19_REVIEW.blend')
selection=json.loads(Path('C:/CodexArtBackups/lord-varangian/upper_arm_r20/restored_v3/report.json').read_text());pad_selection=json.loads(Path('C:/CodexArtBackups/lord-varangian/upper_arm_r20/restored_v1/report.json').read_text())
selected={'Male_Peasant_Arms':set(selection['faces']),'Varangian_Armour_Torso':set(pad_selection['selected_faces'])}
def capture():
 actions={a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
 raw={}
 for o in bpy.data.objects:
  if o.type!='MESH' or o.hide_render:continue
  groups={g.index:g.name for g in o.vertex_groups}
  raw[o.name]=dict(geometry=cp.digest([[(v.co[:],[(groups[g.group],g.weight) for g in v.groups if not groups[g.group].startswith(('Lord_R20_','R20 sleeve restore '))]) for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]]),uv=cp.digest([[list(v.uv) for v in layer.data] for layer in o.data.uv_layers]),materials=[m.name if m else None for m in o.data.materials],poly_materials=[p.material_index for p in o.data.polygons])
 return actions,raw
def samples():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];cape=bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay'];results=[]
 for n in selected:
  ob=bpy.data.objects[n];attr=ob.data.attributes.new('R20 diagnostic original face','INT','FACE');attr.data.foreach_set('value',np.arange(len(ob.data.polygons)))
 for i in range(121):
  bpy.context.scene.frame_set(240+i);bpy.context.view_layer.update();row=dict(frame=240+i,bones={b.name:np.array(b.matrix) for b in rig.pose.bones},coverage={},counts={},contacts={})
  for n,indices in selected.items():
   ob=bpy.data.objects[n];ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();present={v.value for v in mesh.attributes['R20 diagnostic original face'].data};row['coverage'][n]=len(present&indices);row['counts'][n]=len(mesh.polygons);ev.to_mesh_clear()
   v,f=gk.world_mesh(ob);cv,cf=gk.world_mesh(cape);row['contacts'][n]=len(BVHTree.FromPolygons(v,f,all_triangles=True).overlap(BVHTree.FromPolygons(cv,cf,all_triangles=True)))
  row['cape']=cp.digest(gk.world_mesh(cape)[0].tolist());row['mace']=cp.digest(gk.world_mesh(bpy.data.objects['Lord_Mace'])[0].tolist())
  if i%10==0:
   row['surfaces']={}
   for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and not ob.hide_render and ob.name not in selected:
     v,f=gk.world_mesh(ob);row['surfaces'][ob.name]=hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()
  results.append(row)
  if i%30==0:print('## R20 audit',bpy.data.filepath,240+i,flush=True)
 return results
ca,cr=capture();cs=samples();bpy.ops.wm.open_mainfile(filepath=str(source));sa,sr=capture();ss=samples();assert ca==sa,'Action changed'
for n,raw in sr.items():
 assert cr[n]['geometry']==raw['geometry'],('Raw geometry/deform weights changed',n)
 assert cr[n]['uv']==raw['uv'],('UV changed',n)
 if n!='Male_Peasant_Arms':assert cr[n]['materials']==raw['materials'] and cr[n]['poly_materials']==raw['poly_materials'],('Material changed',n)
 else:
  assert cr[n]['materials'][:-1]==raw['materials'] and cr[n]['materials'][-1]=='Varangian_Padded_Team'
  assert all(a==b for i,(a,b) in enumerate(zip(cr[n]['poly_materials'],raw['poly_materials'])) if i not in selected[n]),'Non-sleeve material changed'
err=0.
for a,b in zip(cs,ss):
 for n,v in a['bones'].items():err=max(err,float(np.abs(v-b['bones'][n]).max()))
 assert a['cape']==b['cape'] and a['mace']==b['mace'],'Cape/weapon changed'
 if 'surfaces' in a:assert a['surfaces']==b['surfaces'],'Unrelated visible surface changed'
 for n,indices in selected.items():assert a['coverage'][n]==len(indices),('Selected sleeve faces still missing',n,a['frame'],a['coverage'][n],len(indices))
assert err<1e-8,err
coverage={n:dict(selected=len(indices),baseline_min=min(x['coverage'][n] for x in ss),candidate_min=min(x['coverage'][n] for x in cs),candidate_max=max(x['coverage'][n] for x in cs),cape_contact_max=max(x['contacts'][n] for x in cs)) for n,indices in selected.items()}
assert coverage['Male_Peasant_Arms']['baseline_min']<coverage['Male_Peasant_Arms']['selected'],'Baseline must fail missing-upper-arm regression'
report=dict(status='PROPOSED model correction; author verdict pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),frames=121,whole_bone_error=err,actions_preserved=len(sa),raw_geometry_uv_deform_weights_preserved=True,cape_weapon_exact=True,other_surface_comparison_frames=13,coverage=coverage,limits=['Upper-arm face-presence checks follow exact original donor faces, not universal anatomy or a containment certificate.','Only this complete walking action checked; other Lord actions must receive the accepted model change separately.','No new native cloth bake; preserved exact R19 cloth.','No author approval, sprites/export/install.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R20 audit complete',json.dumps(report),flush=True)
