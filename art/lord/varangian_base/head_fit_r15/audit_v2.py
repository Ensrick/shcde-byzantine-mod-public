"""Read-only R15 preservation and actual surface checks on saved source/candidate."""
import bpy,sys,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15/v4');source='C:/CodexArtBackups/lord-varangian/idle_cloak_r13/sewn_v2/Lord_Rest_Idle_Soft_R13.blend';candidate=str(out/'Lord_Head_Fit_R15.blend')
def snap():
 a,u=cp.snapshot('Shared_Humanoid_CC0_Rig')
 actions={x.name:cp.digest([{'path':f.data_path,'index':f.array_index,'keys':[(list(k.co),k.interpolation,list(k.handle_left),list(k.handle_right)) for k in f.keyframe_points]} for f in cp.action_curves(x)]) for x in bpy.data.actions}
 return a,actions,u

def surfaces():
 rows=[]
 for f in [660,750,840]:
  bpy.context.scene.frame_set(f)
  hv,ht=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);upper=[t for t in ht if sum(hv[i][2] for i in t)/3>1.455];hb=BVHTree.FromPolygons(hv,upper,all_triangles=True)
  head={}
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and ob.name.startswith('Lord_Helmet') and not ob.hide_render:
    v,t=gk.world_mesh(ob);head[ob.name]=len(hb.overlap(BVHTree.FromPolygons(v,t,all_triangles=True)))
  av,at=gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso']);ab=BVHTree.FromPolygons(av,at,all_triangles=True);coat={}
  for name in ['Male_Peasant_Body','Varangian_Armour_Torso']:
   v,t=gk.world_mesh(bpy.data.objects[name]);coat[name]=len(ab.overlap(BVHTree.FromPolygons(v,t,all_triangles=True)))
  rows.append(dict(frame=f,upper_head_helmet_pairs=head,undercoat_cuirass_pairs=coat))
 return rows
bpy.ops.wm.open_mainfile(filepath=source);A,actionsA,ua=snap();red=surfaces()
bpy.ops.wm.open_mainfile(filepath=candidate);B,actionsB,ub=snap();green=surfaces()
assert cp.digest(A['rig'])==cp.digest(B['rig']), 'Rest rig changed'
assert actionsA==actionsB,'Animation keys changed'
assert cp.digest(A['materials'])==cp.digest(B['materials']), 'Material graphs changed'
assert cp.digest(A['images'])==cp.digest(B['images']), 'Images changed'
assert A['meshes'].keys()==B['meshes'].keys()
masknames={'CC0_Head_Only','Male_Peasant_Body','Varangian_Armour_Torso'};geonames={'Lord_Helmet_Cylinder.001','Lord_Helmet_Sphere.001'}
changes={}
for name in A['meshes']:
 a,b=A['meshes'][name],B['meshes'][name];different=[k for k in a if cp.digest(a[k])!=cp.digest(b[k])]
 if different:changes[name]=different
 allowed=set()
 if name in masknames:allowed={'vertex_groups','weights'}
 if name in geonames:allowed={'coordinates'}
 assert set(different)<=allowed,(name,different)
 if name in masknames:
  assert b['vertex_groups'][:-1]==a['vertex_groups']
  count=len(a['vertex_groups'])
  assert all([g for g in new if g[0]<count]==old for old,new in zip(a['weights'],b['weights']))
allowedobjects=masknames|{n for n in A['objects'] if n.startswith('Lord_Helmet')}
objectchanges=[n for n in A['objects'] if cp.digest(A['objects'][n])!=cp.digest(B['objects'][n])]
assert set(objectchanges)<=allowedobjects,objectchanges
report=dict(status='PROPOSED',source_sha256=cp.sha_file(source),candidate_sha256=cp.sha_file(candidate),all_original_actions_preserved=len(actionsA),raw_mesh_scope=changes,changed_objects=objectchanges,materials_images_rest_rig_preserved=True,baseline=red,candidate=green,limitations=['Self-review only; no author approval, no export or installation.','Surface checks at three idle poses, not all actions.','Rear fit judged through rendered front/side views; no cloth rebake.','Remaining covered undercoat or low neck contacts are not certified invisible in every action.'],snapshot_limitations=ua+ub)
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## Preservation and contact audit',json.dumps({k:v for k,v in report.items() if k!='snapshot_limitations'}),flush=True)

