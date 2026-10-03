"""Fresh-reopen tests of the actual native rig, visible skin and edit gate."""
import sys,json,math,hashlib,numpy as np
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/right_arm_guard_r1'
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import controls,guard,safe_pose,gear_kit as gk
record=json.loads((OUT/'manifest.json').read_text());source=R/record['contract']['source']
assert hashlib.sha256(source.read_bytes()).hexdigest()==record['contract']['source_sha256']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=record['setup']
base={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
names=tuple(setup['controls'].values())+tuple(setup['originals'])
def restore():
 for n,m in base.items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
def angle():
 b=rig.pose.bones;s,e,w=[b[n].head for n in setup['originals']]
 return math.degrees((e-s).angle(w-e))
def matrix_error(a,b):return max(abs(x-y) for ra,rb in zip(a,b) for x,y in zip(ra,rb))
def geo(o):
 return hashlib.sha256(json.dumps({'co':[list(v.co) for v in o.data.vertices],'poly':[list(p.vertices) for p in o.data.polygons],
  'uv':[[list(v.uv) for v in l.data] for l in o.data.uv_layers],'mi':[p.material_index for p in o.data.polygons],
  'materials':[m.name if m else None for m in o.data.materials]},sort_keys=True).encode()).hexdigest()
for n,sha in record['original_geometry'].items():assert geo(bpy.data.objects[n])==sha,n
for n,m in record['original_rest'].items():assert matrix_error(Matrix(m),rig.data.bones[n].matrix_local)<2e-6,n
for n,m in record['protected_poses'].items():
 if n not in setup['originals']:assert matrix_error(Matrix(m),rig.pose.bones[n].matrix_basis)<3e-6,n
report={'coverage':'Fresh saved STATIC mace rest; no motion or other limbs certified','protected_geometry':len(record['original_geometry']),
 'original_rest_bones':len(record['original_rest']),'other_body_and_digit_poses_preserved':True,'tests':[]}
mace=bpy.data.objects['Cataphract_Mace'];mount=Matrix(record['mount']);before=mace.matrix_world.copy()
if not bpy.data.objects.get(safe_pose.SOCKET):safe_pose.install_socket(rig,mace,mount)
assert matrix_error(before,mace.matrix_world)<3e-6,'Native attachment changed grip'
report['rest_clearance']=safe_pose.require_safe(rig,setup)
def test(name,fn):
 restore();fn();report['tests'].append({'test':name,'pass':True});restore()
def illegal_api():
 for req in ({'flex':-10},{'flex':160},{'twist':80},{'end':(0,90,0)},{'end':(35,0,0)},{'proximal':(120,0,0)}):
  try:safe_pose.set_rest(rig,setup,**req)
  except ValueError:pass
  else:raise AssertionError(req)
  for n,m in base.items():assert matrix_error(m,rig.pose.bones[n].matrix_basis)<3e-6,n
test('six invalid authoring requests rejected without changing pose',illegal_api)
def disabled():
 pb=rig.pose.bones[setup['controls']['Hinge']];c=pb.constraints[controls.ROT]
 for attr,new in [('mute',True),('max_y',1.0)]:
  old=getattr(c,attr);setattr(c,attr,new)
  try:
   try:safe_pose.require_safe(rig,setup)
   except ValueError:pass
   else:raise AssertionError('Disabled/widened guard accepted')
  finally:setattr(c,attr,old)
test('disabled and widened guards rejected',disabled)
def raw_hinge():
 pb=rig.pose.bones[setup['controls']['Hinge']]
 # Remain within one Euler revolution so this is an unambiguous >130-degree
 # request rather than a 9-radian orientation that wraps back into range.
 pb.rotation_euler=(2.5,.2,.2);bpy.context.view_layer.update()
 assert abs(angle()-130)<.002,angle()
 # Evaluated hinge has only its calibrated flexion axis, not side/axial bend.
 evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones[pb.name]
 localrest=evaluated.parent.bone.matrix_local.inverted()@evaluated.bone.matrix_local
 local=(evaluated.parent.matrix@localrest).inverted()@evaluated.matrix
 rot=local.to_euler('XYZ');assert abs(rot.y)<1e-5 and abs(rot.z)<1e-5,list(rot)
test('raw elbow side bend and hyperflexion blocked in evaluated rig',raw_hinge)
def raw_legacy():
 mats={n:rig.pose.bones[n].matrix.copy() for n in setup['originals']}
 for n in setup['originals']:
  p=rig.pose.bones[n];p.rotation_euler=(1.,1.,1.);p.location=(2.,2.,2.);p.scale=(2.,.5,3.)
 bpy.context.view_layer.update()
 for n,m in mats.items():assert matrix_error(m,rig.pose.bones[n].matrix)<5e-6,n
test('raw original arm edits cannot translate stretch or twist deform chain',raw_legacy)
def wrist_roll():
 name=setup['controls']['End'];p=rig.pose.bones[name];p.rotation_euler=(0,2,0)
 bpy.context.view_layer.update();actual=rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones[name]
 localrest=actual.parent.bone.matrix_local.inverted()@actual.bone.matrix_local
 local=(actual.parent.matrix@localrest).inverted()@actual.matrix
 assert abs(local.to_euler('XYZ').y)<1e-5
test('raw axial wrist twisting blocked',wrist_roll)
fixture=[]
def independent_hinge():
 prox=record['controls']['shoulder']
 for flex in (15,45,90,125):
  controls.set_pose(rig,setup,proximal=prox,flex=flex,twist=0,end=(0,0,0))
  actual=angle();assert abs(actual-flex)<.002,(actual,flex)
  fixture.append({'requested_degrees':flex,'evaluated_degrees':actual})
test('four independent pure hinge angle fixtures',independent_hinge)
report['independent_hinge_fixtures']=fixture
def actual_skin():
 ob=bpy.data.objects['Male_Peasant_Arms']
 group=ob.vertex_groups[setup['controls']['Twist']]
 # Mask may reorder evaluation. Compare the actual NONEMPTY visible mesh as
 # well as the source selected weights rather than relying on the rig alone.
 ids=[v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>.25 for g in v.groups)]
 assert len(ids)>20
 old=np.array([list(co) for co,w in guard.evaluated(ob) if w.get(setup['controls']['Twist'],0)>.25])
 assert len(old)>20,'Empty evaluated distal forearm selection'
 p=rig.pose.bones[setup['controls']['Twist']];p.rotation_euler.y=math.radians(-20)
 bpy.context.view_layer.update()
 new=np.array([list(co) for co,w in guard.evaluated(ob) if w.get(setup['controls']['Twist'],0)>.25])
 assert len(old)==len(new);travel=np.linalg.norm(old-new,axis=1)
 assert max(travel)>.01
 report['visible_skin_probe']={'source_distal_weighted_vertices':len(ids),'actual_visible_distal_forearm_vertices':len(old),
                             'moving_visible_vertices':int(sum(travel>1e-4)),'maximum_travel_m':float(max(travel))}
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 assert matrix_error(hand.inverted()@mace.matrix_world,mount)<5e-6
test('actual visible forearm moves and mace follows unchanged palm mount',actual_skin)
def geometry_edit():
 # The zero-angle bind arm falls back toward the torso; angle bounds alone
 # allow it. The transactional clearance gate must reject and restore it.
 try:safe_pose.set_rest(rig,setup,proximal=(0,0,0),flex=record['controls']['flex'],twist=20)
 except ValueError:pass
 else:raise AssertionError('Known tucked/near-body edit accepted')
 for n,m in base.items():assert matrix_error(m,rig.pose.bones[n].matrix_basis)<3e-6,n
test('angle-legal but unsafe body-clearance edit rolled back',geometry_edit)
restore();safe_pose.require_safe(rig,setup)
for n,m in record['protected_poses'].items():
 if n not in setup['originals']:assert matrix_error(Matrix(m),rig.pose.bones[n].matrix_basis)<3e-6,n
# Final persistence includes the native automatic palm attachment.
bpy.context.preferences.filepaths.save_version=0
FILE=R/record['scene']
if 'check-only' not in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
record['sha256']=hashlib.sha256(FILE.read_bytes()).hexdigest();record['native_palm_socket']=safe_pose.SOCKET
(OUT/'manifest.json').write_text(json.dumps(record,indent=2))
report['scene_sha256']=record['sha256'];report['source_unchanged']=hashlib.sha256(source.read_bytes()).hexdigest()==record['contract']['source_sha256']
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2))
print('## saved guarded rig checks',json.dumps(report),flush=True)
