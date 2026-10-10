"""Revise only three added gear parts after independent-phase fitting search.

Preserve B's exact source model and action data; keep B and all failed receipts.
"""
import sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O))
import inspect_fitting as read
import fit_carry as fit
import geometry_reader as fast
import propagate as preservation
bank=json.loads((O/'rejected_fit_b/fitting_manifest.json').read_bytes());search=json.loads((O/'independent_fitting_search.json').read_bytes())
valid=[o for o in search['options'] if o['peak']==0];assert valid
# Prefer the smallest rearward movement and the narrowest outward displacement;
# the fixed angle is preserved wherever the independent envelope permits it.
chosen=min(valid,key=lambda o:o['butt'][1]+1.55*o['axis'][1]/o['axis'][2]+abs(o['butt'][0]+.425)+abs(o['axis'][0]))
fit.BUTT=np.array(chosen['butt']);fit.AXIS=np.array(chosen['axis']);assert abs(np.linalg.norm(fit.AXIS)-1)<1e-6
library=R/bank['canonical_library'];assert read.sha(library)==bank['canonical_library_sha256']
with bpy.data.libraries.load(str(library),link=False) as (a,b):b.objects=['R144_Canonical_Lance']
ob=b.objects[0];points=np.array([tuple(v.co) for v in ob.data.vertices]);_,_,axes=np.linalg.svd(points-points.mean(0),full_matrices=False);axis=axes[0];axis*=1 if axis[2]>0 else -1;projections=points@axis;bottom=points[np.abs(projections-projections.min())<.015].mean(0)
rotation=np.array(Vector(axis).rotation_difference(Vector(fit.AXIS)).to_matrix());reference=fit.apply(points-bottom,rotation,fit.BUTT)
data=np.load(O/'_work/standing_aim_0_BR_Tack.npz');ref_tack=data['points'];tree=BVHTree.FromPolygons(ref_tack,data['triangles'],all_triangles=True)
reports=[];reader_errors=[]
for row in bank['sources']:
 old=R/row['candidate'];assert read.sha(old)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(old));read.frame(691)
 if not reader_errors:
  reader_errors.append(fast.verify(read.world,[read.obj(n) for n in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms','BR_Tack')]))
  read.world=fast.world
 excluded={'R144_Stowed_Lance','R144_Lower_Carry_Loop','R144_Upper_Carry_Loop'}
 originals={o.name:preservation.mesh_digest(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in excluded};curves=preservation.actions()
 lance=bpy.data.objects['R144_Stowed_Lance'];lance.shape_key_clear();keys=read.obj('BR_Tack').data.shape_keys
 mat=bpy.data.objects['R144_Lower_Carry_Loop'].data.materials[0]
 for n in ('R144_Lower_Carry_Loop','R144_Upper_Carry_Loop'):bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
 low,a0,anchor0,c0=fit.strap(tree,reference,1.39,'R144_Lower_Carry_Loop',mat);high,a1,anchor1,c1=fit.strap(tree,reference,1.51,'R144_Upper_Carry_Loop',mat)
 tack=read.obj('BR_Tack');transforms=[fit.rigid(ref_tack,np.array([tuple(tack.matrix_world@v.co) for v in k.data]))[:2] for k in keys.key_blocks]
 for ob,a in ((lance,reference),(low,a0),(high,a1)):fit.keyed(ob,[fit.apply(a,r,t) for r,t in transforms],keys)
 assert all(preservation.mesh_digest(bpy.data.objects[n])==h for n,h in originals.items())
 now=preservation.actions();assert all(now.get(n)==h for n,h in curves.items())
 cloth=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)]
 targets=[read.obj(n) for n in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms','BR_Quiver','VikingShieldWood')]+cloth
 checks=[]
 for f in range(691,812,2):
  read.frame(f);a,t=read.world(lance);st=BVHTree.FromPolygons(a,t,all_triangles=True);counts={o.name:len(st.overlap(BVHTree.FromPolygons(*read.world(o),all_triangles=True))) for o in targets}
  assert not any(counts.values()),(row['id'],f,counts);checks.append({'frame':f,'surface_pairs':counts})
 dest=O/('_work/Border_Rider_'+row['id']+'_Stowed_Lance_R144C.blend');assert not dest.exists();read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 new={**row,'preceding_rejected_candidate':row['candidate'],'preceding_rejected_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'checks':checks,'candidate_surface_pairs':0,'lower_anchor':anchor0.tolist(),'upper_anchor':anchor1.tolist(),'independent_horse_phases':'Recheck saved C carry/horse ownership; B counts do not certify C','refinement':'Only the three added carry objects changed; all original source meshes/actions exact','original_meshes_preserved':len(originals),'original_actions_preserved':len(curves)}
 reports.append(new);(O/(row['id']+'_receipt.json')).write_text(json.dumps(new,indent=2)+'\n',encoding='utf-8',newline='\n');assert read.sha(old)==row['candidate_sha256']
 print('## R144 REFINED',row['id'],'preserved original data;61 complete phases clear',flush=True)
result={**bank,'sources':reports,'butt_position_reference_m':fit.BUTT.tolist(),'axis_reference':fit.AXIS.tolist(),'independent_search':'independent_fitting_search.json','independent_search_sha256':read.sha(O/'independent_fitting_search.json'),'vectorized_reader_max_deviation_m':max(reader_errors),'rejected_B_manifest':'rejected_fit_b/fitting_manifest.json','author_review':'pending'}
(O/'fitting_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
