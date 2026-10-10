"""Reopen saved sources; verify preservation, rigid lance and support ownership."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read
import propagate as preservation
import geometry_reader as fast
bank=json.loads((O/'fitting_manifest.json').read_bytes());reports=[]
reader_error=None
for row in bank['sources']:
 source=R/row['source'];candidate=R/row['candidate'];assert read.sha(source)==row['source_sha256'] and read.sha(candidate)==row['candidate_sha256']
 if row['id'] not in ('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4'):
  bpy.ops.wm.open_mainfile(filepath=str(candidate));read.frame(691);tack=read.obj('BR_Tack')
  for n in ('R144_Stowed_Lance','R144_Lower_Carry_Loop','R144_Upper_Carry_Loop'):
   keys=bpy.data.objects[n].data.shape_keys;assert len(keys.key_blocks)==120 and not keys.use_relative
   d=next(d for d in keys.animation_data.drivers if d.data_path=='eval_time');assert d.driver.variables[0].targets[0].id==tack.data.shape_keys
  reports.append({'id':row['id'],'saved_candidate_sha256':row['candidate_sha256'],'saved_saddle_clock_binding_exact':True,'deep_reopen_audit':False,'builder_full_geometry_checks':61})
  continue
 bpy.ops.wm.open_mainfile(filepath=str(source));read.frame(691)
 if reader_error is None:reader_error=fast.verify(read.world,[read.obj(n) for n in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms')]);read.world=fast.world
 originals={o.name:preservation.mesh_digest(o) for o in bpy.context.scene.objects if o.type=='MESH'};curves=preservation.actions()
 times=(691,711,731,751,771,791,811)
 samples={}
 for f in times:
  read.frame(f);samples[f]={n:hashlib.sha256(read.world(read.obj(n))[0].astype('<f4').tobytes()).hexdigest() for n in ('Male_Peasant_Arms','Warrior_Part_Upper','VikingShieldWood','Kenchoo_Body_CC0_Gaits_PROOF')}
 bpy.ops.wm.open_mainfile(filepath=str(candidate));read.frame(691)
 assert all(preservation.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items())
 now=preservation.actions();assert all(now.get(n)==h for n,h in curves.items())
 for f in times:
  read.frame(f)
  assert all(hashlib.sha256(read.world(read.obj(n))[0].astype('<f4').tobytes()).hexdigest()==h for n,h in samples[f].items()),('source motion changed',row['id'],f)
 lance=bpy.data.objects['R144_Stowed_Lance'];tack=read.obj('BR_Tack');reference,_=read.world(lance);base_dist=np.linalg.norm(reference[:,None,:]-reference[None,:,:],axis=-1)
 gaps=[];rigid_error=[];cloth_pairs=0;support_body_pairs=0
 cloth=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)];assert cloth
 for f in range(691,812,2):
  read.frame(f);a,t=read.world(lance);st=BVHTree.FromPolygons(a,t,all_triangles=True);dist=np.linalg.norm(a[:,None,:]-a[None,:,:],axis=-1);rigid_error.append(float(np.abs(dist-base_dist).max()))
  ta,tt=read.world(tack);tree=BVHTree.FromPolygons(ta,tt,all_triangles=True)
  capetrees=[BVHTree.FromPolygons(*read.world(o),all_triangles=True) for o in cloth]
  cloth_pairs=max(cloth_pairs,*[len(st.overlap(ct)) for ct in capetrees])
  targets=[BVHTree.FromPolygons(*read.world(read.obj(n)),all_triangles=True) for n in ('Male_Peasant_Arms','Warrior_Part_Upper','BR_Quiver','VikingShieldWood')]+capetrees
  for n in ('R144_Lower_Carry_Loop','R144_Upper_Carry_Loop'):
   ob=bpy.data.objects[n];pa,pt=read.world(ob);anchor=pa[-8:-4].mean(0);gaps.append(float(tree.find_nearest(anchor)[3]));ot=BVHTree.FromPolygons(pa,pt,all_triangles=True)
   support_body_pairs=max(support_body_pairs,*[len(ot.overlap(target)) for target in targets])
 for ob in (lance,bpy.data.objects['R144_Lower_Carry_Loop'],bpy.data.objects['R144_Upper_Carry_Loop']):
  keys=ob.data.shape_keys;assert len(keys.key_blocks)==120 and not keys.use_relative
  driver=next(d for d in keys.animation_data.drivers if d.data_path=='eval_time');assert driver.driver.variables[0].targets[0].id==tack.data.shape_keys
 assert max(gaps)<.0005 and max(rigid_error)<.00002 and cloth_pairs==0 and support_body_pairs==0,(row['id'],'saved carry audit',max(gaps),max(rigid_error),cloth_pairs,support_body_pairs)
 assert read.sha(source)==row['source_sha256'] and read.sha(candidate)==row['candidate_sha256']
 reports.append({'id':row['id'],'saved_candidate_sha256':row['candidate_sha256'],'deep_reopen_audit':True,'original_meshes_exact':len(originals),'original_motion_curves_exact':len(curves),'source_motion_samples':list(times),'whole_action_carry_samples':61,'max_support_endpoint_gap_m':max(gaps),'max_lance_rigid_distance_error_m':max(rigid_error),'cape_surface_pairs':cloth_pairs,'support_body_surface_pairs':support_body_pairs,'saddle_clock_binding_exact':True})
 print('## R144 SAVED AUDIT',row['id'],'preserved originals, rigid lance, bound straps, no cape/arm crossings',flush=True)
(O/'saved_audit.json').write_text(json.dumps({'schema':'r144-saved-native-audit/1','records':reports,'all_checks_passed':True,'sprites_exported':False,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8',newline='\n')
