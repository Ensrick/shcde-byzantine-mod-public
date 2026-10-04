"""Fresh saved anatomy, exact approved throw/shield, original fist and contacts."""
import bpy,json,sys,hashlib,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/vanguard/relaxed_sword_candidate'),str(REPO/'art/tools')]
import common as h,gear_kit as gk
m=json.loads((HERE/'manifest.json').read_text());src=json.loads((HERE.parent/'javelin_release_peak_r84/manifest.json').read_text());assert h.sha(m['source_scene'])==src['sha256']==m['source_sha256'];assert h.sha(m['scene'])==m['sha256']
socket=Matrix.Translation(Vector(m['left_fist_center_hand_local']));times=[1+i*.5 for i in range(241)];reference=[]
def frame(f):bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def error(a,b):return max(abs(a[r][c]-b[r][c]) for r in range(4) for c in range(4))
def release_inactive_actions():
 # Inspection only: keep every active object/NLA action, discard unused historical
 # fake-user action copies from RAM. No scene is saved by this verifier.
 keep=set()
 for o in bpy.data.objects:
  ad=o.animation_data
  if ad:
   if ad.action:keep.add(ad.action)
   for tr in ad.nla_tracks:
    for strip in tr.strips:
     if strip.action:keep.add(strip.action)
 for action in list(bpy.data.actions):
  if action not in keep:bpy.data.actions.remove(action)
for label,rec in [('source',src),('candidate',m)]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.wm.open_mainfile(filepath=rec['scene']);rig=bpy.data.objects[rec['rig']];h.c.ac.play(rig,bpy.data.actions[rec['action']]);ps=rig.pose.bones;release_inactive_actions()
 assert all(h.geometry_signature(bpy.data.objects[n])==s for n,s in m['geometry'].items())
 rows=[];previous=None;coverage={};speed=[];last_palm=None
 for f in times:
  frame(f);bones={n:p.matrix.copy() for n,p in ps.items()};pal=rig.matrix_world@ps['hand_l'].matrix@socket
  props={n:bpy.data.objects[n].matrix_world.copy() for n in ('Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_Javelin_Throw')}
  if label=='source':reference.append((bones,props,pal.copy()));continue
  before,oldprops,oldpalm=reference[len(rows)]
  protected={n:error(before[n],p) for n,p in bones.items() if n!='hand_l' and not any(n.startswith(s) for s in ('index_','middle_','pinky_','ring_','thumb_'))}
  pe=max(protected.values());se=error(oldprops['Vanguard_Kite_Shield'],props['Vanguard_Kite_Shield']);te=error(oldprops['Vanguard_Javelin_Throw'],props['Vanguard_Javelin_Throw'])
  fe=max(min(ps[n].rotation_quaternion.rotation_difference(Quaternion(q)).angle,2*math.pi-ps[n].rotation_quaternion.rotation_difference(Quaternion(q)).angle) for n,q in m['fingers'].items())
  angle=math.degrees((ps['hand_l'].head-ps['lowerarm_l'].head).angle(ps['middle_01_l'].head-ps['hand_l'].head))
  delta=pal.translation-oldpalm.translation;mount={};shaft_distance={}
  for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
   j=0 if n.endswith('_B') else 1;target=oldprops[n].copy();axis=target.to_3x3().col[2].normalized();v=oldpalm.translation-target.translation;nearest=target.translation+axis*v.dot(axis)
   fore=(rig.matrix_world.to_3x3()@(ps['hand_l'].head-ps['lowerarm_l'].head)).normalized();across=(fore-axis*fore.dot(axis)).normalized()
   target.translation+=delta+(oldpalm.translation-nearest)+across*((-1 if j==0 else 1)*.0127);mount[n]=error(target,props[n])
   current_axis=props[n].to_3x3().col[2].normalized();v=pal.translation-props[n].translation;shaft_distance[n]=(v-current_axis*v.dot(current_axis)).length
  # Named evaluated actual surfaces: whole spare shafts vs body/board and left sleeve.
  def tree(n,board=False,group=None):
   o=bpy.data.objects[n];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();verts=[ev.matrix_world@v.co for v in mesh.vertices]
   if group:
    gi=o.vertex_groups[group].index;selected={v.index for v in mesh.vertices if any(g.group==gi and g.weight>.7 for g in v.groups)}
    tris=[tuple(t.vertices) for t in mesh.loop_triangles if all(i in selected for i in t.vertices)]
   elif board:tris=[tuple(t.vertices) for t in mesh.loop_triangles if mesh.polygons[t.polygon_index].material_index in (0,1,2,3)]
   else:tris=[tuple(t.vertices) for t in mesh.loop_triangles]
   coverage[n+('/'+group if group else '/board' if board else '')]=len(tris);assert tris,(n,group)
   tr=BVHTree.FromPolygons(verts,tris,all_triangles=True);ev.to_mesh_clear();return tr
  body={n:tree(n) for n in ('Vanguard_Fantasy_Scale_Torso_Skirt_R17','Vanguard_War_Helmet','Male_Peasant_Feet','Byzantine_Padded_Sleeve_L')};board=tree('Vanguard_Kite_Shield',board=True);hand=tree('Male_Peasant_Arms',group='hand_l');contacts={}
  for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
   tr=tree(n);hits={k:len(tr.overlap(v)) for k,v in dict(body,shield_board=board).items()};hits={k:v for k,v in hits.items() if v}
   if hits:contacts[n]=hits
  hits={k:len(hand.overlap(v)) for k,v in dict(body,shield_board=board).items() if k!='Byzantine_Padded_Sleeve_L'};hits={k:v for k,v in hits.items() if v}
  if hits:contacts['actual_left_hand']=hits
  q=ps['hand_l'].rotation_quaternion.copy();step=0 if previous is None else math.degrees(min(q.rotation_difference(previous).angle,2*math.pi-q.rotation_difference(previous).angle));previous=q
  row={'frame':f,'actual_forearm_to_knuckle_deg':angle,'protected_bones_matrix_error':pe,'shield_matrix_error':se,'throwing_javelin_matrix_error':te,'original_fingers_error_rad':fe,'spare_mount_matrix_errors':mount,'spare_shaft_distances_to_fist_m':shaft_distance,'wrist_step_half_frame_deg':step,'surface_hits':contacts};rows.append(row)
  assert pe<2e-5 and se<2e-5 and te<2e-5 and fe<1e-5 and angle<.2 and max(mount.values())<.0002 and all(abs(v-.0127)<.0002 for v in shaft_distance.values()),row
 if label=='source':continue
 assert len(rows)==241 and coverage['Male_Peasant_Arms/hand_l']>0
 report={'sha256':m['sha256'],'source_sha256':src['sha256'],'samples':len(rows),'rows':rows,'coverage_triangles':coverage,'scope':'241 saved integer/midpoint poses. Actual wrist-to-middle-knuckle direction; unchanged throwing body and shield transforms; original finger local rotations; spare angles and translation to corrected palm. Nonempty visible left-hand triangles vs named body/board; spare shafts vs named body/board/left sleeve. Excludes intentional fist/spare and strap contact, not continuous/clinical certification.'}
 (HERE/'saved_checks.json').write_text(json.dumps(report,indent=2)+'\n')
 assert all(not r['surface_hits'] for r in rows),[(r['frame'],r['surface_hits']) for r in rows if r['surface_hits']]
 print('## R85 saved checks',len(rows),'poses; max anatomical wrist',max(r['actual_forearm_to_knuckle_deg'] for r in rows),'max protected',max(r['protected_bones_matrix_error'] for r in rows),'max spare mount',max(max(r['spare_mount_matrix_errors'].values()) for r in rows),'contacts clear',flush=True)
