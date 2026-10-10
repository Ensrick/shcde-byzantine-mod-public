"""Reopen frozen source and fitted candidate; check complete equipped carry."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/animation_review/motion_safety_r16')]
import gear_kit as gk,compare_preservation as cp
from guard import constraints,matrix_values
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath);selection=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_r24/layers_v1/B_native_continuous_sleeves.json').read_text());source=Path(selection['source']);assert cp.sha_file(candidate)==selection['candidate_sha256']
def capture():
 actions={a.name:cp.digest([(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)]) for a in bpy.data.actions}
 raw={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  raw[o.name]=dict(geometry=cp.digest([[(v.co[:],[(g.group,g.weight) for g in v.groups]) for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons]]),uv=cp.digest([[list(v.uv) for v in l.data] for l in o.data.uv_layers]),materials=[m.name if m else None for m in o.data.materials],poly_materials=[p.material_index for p in o.data.polygons],hidden=[d.value for d in o.data.attributes['lord_hidden'].data] if 'lord_hidden' in o.data.attributes else None,modifiers=[(m.name,m.type,m.show_viewport,m.show_render,getattr(m,'vertex_group',None)) for m in o.modifiers])
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 return dict(actions=actions,raw=raw,rests={b.name:matrix_values(b.matrix_local) for b in rig.data.bones},constraints={p.name:constraints(p) for p in rig.pose.bones},active=rig.animation_data.action.name,rotation_modes={p.name:p.rotation_mode for p in rig.pose.bones})
def samples(contact=False):
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
 for i in range(241):
  f=240+i*.5;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
  row=dict(frame=f,bones=cp.digest([(p.name,matrix_values(p.matrix),matrix_values(p.matrix_basis)) for p in rig.pose.bones]),preserved_surfaces={})
  for n in ['Male_Peasant_Arms','Lord_Mace','Lord_R19_Idle_Native_Cloth_Replay']:
   v,t=gk.world_mesh(bpy.data.objects[n]);row['preserved_surfaces'][n]=hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
  if contact and i%2==0:
   v,t=gk.world_mesh(bpy.data.objects['Lord_R19_Idle_Native_Cloth_Replay']);tree=BVHTree.FromPolygons(v,t,all_triangles=True);row['cape_contacts']={}
   for n in ['Male_Peasant_Arms','Male_Peasant_Body','Varangian_Armour_Torso','Varangian_Armour_BG','Lord_R14_Lamellar_Torso']:
    vv,tt=gk.world_mesh(bpy.data.objects[n]);row['cape_contacts'][n]=len(tree.overlap(BVHTree.FromPolygons(vv,tt,all_triangles=True))) if len(tt) else 0
  rows.append(row)
  if i%60==0:print('## R24 saved playback audit', 'candidate' if contact else 'source',f,flush=True)
 return rows
ca=capture();cs=samples(True);bpy.ops.wm.open_mainfile(filepath=str(source));assert cp.sha_file(source)==selection['source_sha256'];sa=capture();ss=samples()
assert ca['actions']==sa['actions'] and ca['rests']==sa['rests'] and ca['constraints']==sa['constraints'] and ca['active']==sa['active'] and ca['rotation_modes']==sa['rotation_modes']
for n,r in sa['raw'].items():
 c=ca['raw'][n];assert c['geometry']==r['geometry'] and c['uv']==r['uv'] and c['modifiers']==r['modifiers'],('Protected mesh/weights/UV/modifiers changed',n)
 if n=='Male_Peasant_Body':
  assert c['materials']==r['materials']+['Varangian_Padded_Team'];selected=set(selection['native_sleeve_faces']);assert all(a==b if i not in selected else a==len(r['materials']) for i,(a,b) in enumerate(zip(c['poly_materials'],r['poly_materials'])))
 else:assert c['materials']==r['materials'] and c['poly_materials']==r['poly_materials'],('Protected materials changed',n)
 if n=='Varangian_Armour_Torso':
  selected=set(selection['selection']);assert all(a==b if i not in selected else a is True for i,(a,b) in enumerate(zip(c['hidden'],r['hidden'])))
 else:assert c['hidden']==r['hidden'],('Other visibility changed',n)
for a,b in zip(cs,ss):assert a['bones']==b['bones'] and a['preserved_surfaces']==b['preserved_surfaces'],('Whole body/fists/weapon/cape changed',a['frame'])
contacts=[dict(frame=r['frame'],contacts=r['cape_contacts']) for r in cs if 'cape_contacts' in r];report=dict(status='PROPOSED left shoulder correction; author review pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),half_native_samples=241,native_fps=60,actions_preserved=len(sa['actions']),all_bones_exact=True,original_closed_fingers_exact=True,original_elbow_arm_surface_exact=True,mace_exact=True,cape_exact=True,all_raw_geometry_weights_uv_preserved=True,donor_sleeve_faces_stably_hidden=len(selection['selection']),native_shoulder_material_faces=len(selection['native_sleeve_faces']),cape_contacts=contacts,cape_maxima={n:max(r['contacts'][n] for r in contacts) for n in contacts[0]['contacts']},limits=['Geometry layer visibility/material correction only; no motion or cloth solver edits.','Cape collision inventory is diagnostic, not complete garment clearance certification.','Full walk verified; other actions, sprite export and installation not performed.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R24 reopened correction verified',json.dumps({k:v for k,v in report.items() if k!='cape_contacts'}),flush=True)
