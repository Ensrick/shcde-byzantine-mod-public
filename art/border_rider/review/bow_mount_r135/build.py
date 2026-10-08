"""Fit complete saddle bow inward/aft; original body/gallop/lance untouched."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/lance_length_r134')]
from lengthen import world,fit,coords,tree,mesh_digest,action_digest
CASE='BR_R89_Display_R133_BR_R122_Curved_Leather_Bow_Case'
BOW='BR_R89_Display_R133_BR_R122_Cased_Cavalry_Bow'
PARTS=[CASE,BOW,'R133_Extra_Bow_Case_Rolled_Lip','R133_Extra_BR_Braced_Bowstring']
TARGETS=['BR_R89_Display_Kenchoo_Body_CC0_Gaits_PROOF','BR_R89_Display_Warrior_Part_Leg_L_R44_Live','BR_R89_Display_Warrior_Part_Skirt_L_R44_Live','BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sha_bytes=lambda a:hashlib.sha256(a.astype('<f4').tobytes()).hexdigest()
old=json.loads((R/'art/border_rider/review/lance_length_r134/riding_receipt.json').read_text());src=R/old['candidate']
assert sha(src)==old['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
delta=np.array([-.22,.16,0.]);case=bpy.data.objects[CASE];ref=world(case)
allowed=PARTS+['R133_Extra_Saddle_Suspension_1','R133_Extra_Saddle_Suspension_2']
protected={o.name:mesh_digest(o) for o in sc.objects if o.type=='MESH' and o.name not in allowed}
motion=action_digest();start,end=sc.frame_start,sc.frame_end
samples=[]
for f in range(start,end+1):
 sc.frame_set(f);q,t,e=fit(ref,world(case));samples.append({'frame':f,'q':q,'protected':{o.name:sha_bytes(world(o)) for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name not in allowed},'parts':{n:world(bpy.data.objects[n]) for n in PARTS}})
sc.frame_set(start)
# Captured mesh samples use the same phase ordering as the actual case display.
case_keys=[coords(k.data) for k in case.data.shape_keys.key_blocks]
key_q=[fit(ref,k)[0] for k in case_keys]
for name in (CASE,BOW):
 ob=bpy.data.objects[name];ob.data=ob.data.copy()
 ob.data.vertices.foreach_set('co',(coords(ob.data.vertices)+fit(ref,coords(case.data.vertices))[0]@delta).ravel())
 for k,q in zip(ob.data.shape_keys.key_blocks,key_q):k.data.foreach_set('co',(coords(k.data)+q@delta).ravel())
 ob.data.update()
for name in PARTS[2:]:
 ob=bpy.data.objects[name];ob.data=ob.data.copy();local=np.linalg.inv(np.array(ob.matrix_world)[:3,:3])@delta
 ob.data.vertices.foreach_set('co',(coords(ob.data.vertices)+local).ravel());ob.data.update()
# Place two real strap endpoints on the evaluated saddle surface. Keep the
# saddle endpoint fixed while deriving case endpoints from the moved shell.
tack=bpy.data.objects['BR_R89_Display_BR_Tack'];tb=tree(tack);horse=bpy.data.objects[TARGETS[0]]
root=bpy.data.objects['R133_Complete_Case_Details'];inverse=root.matrix_world.inverted()
anchors=[];strap_names=[];cb=tree(case)
for i,(query,casepoint) in enumerate(zip([(.26,-.08,1.43),(.24,.03,1.40)],[(.495,.09,1.43),(.493,-.09,1.30)]),1):
 hit=tb.find_nearest(Vector(query));assert hit is not None
 anchor=np.array(hit[0]);case_hit=cb.find_nearest(Vector(np.array(casepoint)+delta));assert case_hit is not None;endpoint=np.array(case_hit[0])
 # A slight natural sag, without floating free of either endpoint.
 mid=(anchor+endpoint)/2;mid[2]-=.010
 points=[anchor,mid,endpoint];verts=[]
 for j,p in enumerate(points):
  tangent=points[min(j+1,2)]-points[max(j-1,0)];tangent/=np.linalg.norm(tangent)
  side=np.cross(tangent,np.array([1.,0.,0.]));side/=np.linalg.norm(side)
  normal=np.cross(tangent,side);normal/=np.linalg.norm(normal)
  for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):verts.append(list(inverse@Vector(p+u*side*.016+v*normal*.0015)))
 faces=[]
 for j in range(2):
  for k in range(4):faces.append((j*4+k,j*4+(k+1)%4,(j+1)*4+(k+1)%4,(j+1)*4+k))
 faces.extend([(3,2,1,0),(8,9,10,11)])
 ob=bpy.data.objects['R133_Extra_Saddle_Suspension_'+str(i)]
 old_mat=ob.data.materials[0];me=bpy.data.meshes.new('R135_Saddle_Suspension_'+str(i));me.from_pydata(verts,[],faces);me.materials.append(old_mat);ob.data=me
 anchors.append({'saddle_world':anchor.tolist(),'case_world':endpoint.tolist(),'saddle_triangle':int(hit[2]),'case_triangle':int(case_hit[2]),'strap_width_m':.032,'saddle_query':list(query)});strap_names.append(ob.name)
assert action_digest()==motion
dest=O/'_work/Border_Rider_Saddle_Bow_Fit_R135.blend'
bpy.context.preferences.filepaths.save_version=0;sc.frame_set(start);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest));sc=bpy.context.scene
assert action_digest()==motion and all(mesh_digest(bpy.data.objects[n])==h for n,h in protected.items())
checks=[];max_shift_error=0.
for row in samples:
 sc.frame_set(row['frame']);d=row['q']@delta
 for n,h in row['protected'].items():assert sha_bytes(world(bpy.data.objects[n]))==h,(row['frame'],n)
 counts={};errs={}
 for n in PARTS:
  ob=bpy.data.objects[n];expected=row['parts'][n]+d;actual=world(ob);err=float(np.linalg.norm(actual-expected,axis=1).max());errs[n]=err;max_shift_error=max(max_shift_error,err)
  bt=tree(ob);counts[n]={t:len(bt.overlap(tree(bpy.data.objects[t]))) for t in TARGETS}
 ht=tree(bpy.data.objects[TARGETS[0]]);a=world(bpy.data.objects[CASE]);gap=min(float(ht.find_nearest(v)[3]) for v in a[::6])
 checks.append({'frame':row['frame'],'contacts':counts,'case_horse_min_gap_m':gap,'rigid_shift_error_m':errs})
assert max_shift_error<.00001,max_shift_error
assert all(all(v==0 for c in r['contacts'].values() for v in c.values()) for r in checks),'Fitted case/bow intersects rider/horse/cape'
rec={'source':old['candidate'],'source_sha256':old['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),'source_rejection':'The bow and its sheath are both floating off to the side, not secured to the horse; easy to see from front.','offset_first_world_m':delta.tolist(),'anchors':anchors,'changed_objects':allowed,'protected_meshes':len(protected),'protected_visible_surfaces_exact':True,'original_motion_curves_exact':True,'checks':checks,'max_rigid_shift_error_m':max_shift_error,'author_review':'pending','installed':False,'scope':'One complete R134 longer-lance gallop assembly; other action/variant case fits need propagation after author review. Existing cloth retained unchanged; no new simulation.'}
(O/'fit_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
print('## R135 whole gallop preserved; four case/bow surfaces shifted, two real saddle straps; all25 sampled contacts clear')
