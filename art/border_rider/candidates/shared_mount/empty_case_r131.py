"""Add the approved horse-mounted EMPTY case to unchanged R94 standing shots.

No arm/hand/bow/shield/body/cloth edits. Mount follows actual fully Torso2-
carried saddle surface, not the dormant rider rig. All original visible surfaces
are compared after reopening. Raw licensed assets stay in ignored _work.
"""
import bpy,json,hashlib,sys
from pathlib import Path
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H))
from bow_case_r122 import world_co,rigid
O=R/'art/border_rider/review/empty_case_r131';W=O/'_work'
S=R/'art/border_rider/review/standing_cape_r94/_work/segmented/stationary_loop_fit.blend'
D=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'
SH='d3f8632d2aaa58858b0fc3f07f4bd25722b739d8b8bbe84e91e422d792822463'
DH='414e32803cff7fd8873c64d64102c83cc6da54835840a78b05721420cdbc379e'
HORSE='BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF'
TACK='BR_R89_Display_BR_Tack'
ROOT='BR_R122_Horse_Saddle_Bow_Mount'
PARTS=['BR_R122_Curved_Leather_Bow_Case','BR_R122_Bow_Case_Rolled_Lip','BR_R122_Saddle_Suspension_1','BR_R122_Saddle_Suspension_2']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot(names,frames):
 rows=[]
 for f in frames:
  bpy.context.scene.frame_set(f)
  rows.append({n:hashlib.sha256(world_co(bpy.data.objects[n]).astype('<f4').tobytes()).hexdigest() for n in names})
 return rows
def main():
 assert sha(S)==SH and sha(D)==DH
 W.mkdir(parents=True,exist_ok=True);dest=W/'Border_Rider_Standing_Shot_Empty_Case_R131.blend';assert not dest.exists()
 bpy.ops.wm.open_mainfile(filepath=str(D));sc=bpy.context.scene;sc.frame_set(466)
 # Kenchoo horse skin has blended weights (max Torso2 .9716), no rigid region.
 # BR_Tack is transported rigidly by the same native horse Torso2 saddle socket.
 # Use the complete visible saddle/stirrups surface and refuse any deformation.
 ref=world_co(bpy.data.objects[TACK]);assert len(ref)>100
 reference_root=bpy.data.objects[ROOT].matrix_world.copy()
 local={n:np.array(bpy.data.objects[n].matrix_local) for n in PARTS}
 bpy.ops.wm.open_mainfile(filepath=str(S));sc=bpy.context.scene;start,end=sc.frame_start,sc.frame_end
 assert (start,end,sc.render.fps)==(691,811,30)
 names=sorted(o.name for o in sc.objects if o.type=='MESH' and not o.hide_render)
 before=snapshot(names,range(start,end+1));frames=[];fit_error=0.
 for f in range(start,end+1):
  sc.frame_set(f);m,e=rigid(ref,world_co(bpy.data.objects[TACK]));fit_error=max(fit_error,e);frames.append(m@reference_root)
 with bpy.data.libraries.load(str(D),link=False) as (a,b):b.objects=[ROOT]+PARTS
 root=None
 for o in b.objects:
  sc.collection.objects.link(o)
  if o.name==ROOT:root=o
 assert root and len(b.objects)==5
 root.animation_data_clear();root.rotation_mode='QUATERNION'
 for name in PARTS:
  o=bpy.data.objects[name];o.animation_data_clear();o.hide_render=False;o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_local=Matrix(local[name])
 for f,m in zip(range(start,end+1),frames):
  root.matrix_world=m
  for path in ('location','rotation_quaternion','scale'):root.keyframe_insert(data_path=path,frame=f)
 for fc in root.animation_data.action.fcurves:
  for p in fc.keyframe_points:p.interpolation='LINEAR'
 root['equipment_state']='EMPTY case: bow stays in approved left hand; mount follows actual Torso2-carried saddle surface.'
 bpy.context.preferences.filepaths.save_version=0;sc.frame_set(start)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene
 assert snapshot(names,range(start,end+1))==before,'Original visible motion changed'
 from mathutils.bvhtree import BVHTree
 def surface(o):
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
  try:return BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
  finally:ev.to_mesh_clear()
 errs=[];contacts={};target_names=[n for n in names if ('Bow' in n or 'Shield' in n or 'Cloth' in n or 'Male_Peasant' in n or 'Warrior_Part' in n)]
 assert len(target_names)>=6
 for f,m in zip(range(start,end+1),frames):
  sc.frame_set(f);root=bpy.data.objects[ROOT];errs.append(float(np.max(np.abs(np.array(root.matrix_world)-np.array(m)))))
  for n in PARTS:assert float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_local)-local[n])))<2e-6
  case=surface(bpy.data.objects[PARTS[0]])
  for n in target_names:
   count=len(case.overlap(surface(bpy.data.objects[n])))
   if count:contacts[n]=max(contacts.get(n,0),count)
 assert max(errs)<2e-6
 assert not any(o.name.startswith('BR_R122_') and ('Cased_Cavalry_Bow' in o.name or 'Braced_Bowstring' in o.name) for o in sc.objects)
 rec=dict(source=S.relative_to(R).as_posix(),source_sha256=SH,donor=D.relative_to(R).as_posix(),donor_sha256=DH,
  candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest),start=start,end=end,fps=30,duration_seconds=4,
  mount='Rigid fit of complete actual Torso2-carried BR_Tack saddle/stirrups surface; same approved case local transforms and saddle straps',
  saddle_surface_vertex_count=len(ref),max_rigid_fit_error_m=fit_error,max_saved_mount_error=max(errs),
  protected_meshes=len(names),protected_samples=len(before),original_visible_geometry_exact=True,
  added_case_objects=PARTS,empty_case=True,case_surface_targets=target_names,case_crossing_triangle_pairs=contacts,
  preserved='All original visible evaluated mesh positions, fists, shooting bow, shield, horse, spear, quiver and existing cape samples.',
  limitations='One forward stationary shooting action. Existing cape cache retained. Surface overlap is not containment proof. No continuous draw/stow animation, other aims/gaits/facings or export/runtime routing.',
  recipe_sha256=sha(__file__),author_review='pending',installed=False)
 (O/'build_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
 print('## R131 saved empty case',json.dumps(rec),flush=True)
if __name__=='__main__':main()
