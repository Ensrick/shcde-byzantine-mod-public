"""Read the rejected native rig and actual arm skin. Never edit its source."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_alert_arm_guard_r3';O.mkdir(exist_ok=True)
S=R/'art/varangian/review/sword_alert_point_up_r2/candidate_a.blend'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
expected='fd026784b32d580df5692fdb8c1861ef7be3fe8fbd8ee62a2845f77285eac4ef';assert sha(S)==expected
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
def surface(n):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];w=[{o.vertex_groups[g.group].name:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,w
def inventory(b):
 return {'mode':b.rotation_mode,'parent':b.parent.name if b.parent else None,'custom_shape':b.custom_shape.name if b.custom_shape else None,'constraints':[{'name':c.name,'type':c.type,'mute':c.mute,'influence':c.influence,'owner_space':c.owner_space,'target':getattr(getattr(c,'target',None),'name',None),'subtarget':getattr(c,'subtarget',None),'limits':{n:getattr(c,n) for n in ['use_limit_x','use_limit_y','use_limit_z','min_x','max_x','min_y','max_y','min_z','max_z'] if hasattr(c,n)}} for c in b.constraints],'ik':{'lock':[b.lock_ik_x,b.lock_ik_y,b.lock_ik_z],'limited':[b.use_ik_limit_x,b.use_ik_limit_y,b.use_ik_limit_z],'min':[b.ik_min_x,b.ik_min_y,b.ik_min_z],'max':[b.ik_max_x,b.ik_max_y,b.ik_max_z]}}
inv={b.name:inventory(b) for b in rig.pose.bones if b.name.startswith(('upperarm','lowerarm','hand','clavicle','VG_ANAT'))}
rows=[]
for f in [0,22,45,68,89]:
 sc.frame_set(f);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;out=(rig.pose.bones['clavicle_r'].head-rig.pose.bones['clavicle_l'].head).normalized();out=(rig.matrix_world.to_3x3()@out).normalized();torso_v,torso_t,torso_w=surface('Varangian_Armour_Torso');armnames={'upperarm_r','lowerarm_r','hand_r','clavicle_r'}
 # Exclude only wholly arm-skinned triangles; retain mixed elbow/shoulder skin.
 body=[t for t in torso_t if max(sum(torso_w[i].get(n,0) for n in armnames) for i in t)<.5];tree=BVHTree.FromPolygons(torso_v,body,all_triangles=True)
 e=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;s=rig.matrix_world@rig.pose.bones['upperarm_r'].head;w=rig.matrix_world@rig.pose.bones['hand_r'].head
 data={'frame':f,'elbow':list(e),'shoulder':list(s),'wrist':list(w),'elbow_outside_shoulder_m':(e-s).dot(out),'elbow_distance_chest_surface_m':tree.find_nearest(e)[3],'elbow_flex_deg':math.degrees((e-s).angle(w-e)),'surfaces':{}}
 for n in ['Male_Peasant_Arms','Varangian_Armour_BG','Varangian_Armour_Torso']:
  v,t,wt=surface(n);ids={i for i,a in enumerate(wt) if a.get('upperarm_r',0)+a.get('lowerarm_r',0)>.1 and (v[i]-e).length<.15};tris=[a for a in t if any(i in ids for i in a)]
  pairs=BVHTree.FromPolygons(v,tris,all_triangles=True).overlap(tree);old_ids={i for i,a in enumerate(wt) if a.get('lowerarm_r',0)>.75};mixed=[i for i in ids if i not in old_ids]
  data['surfaces'][n]={'elbow_vertices':len(ids),'old_checker_omitted_elbow_vertices':len(mixed),'elbow_chest_crossings':len(pairs),'elbow_bounds':[list(Vector(tuple(min(v[i][a] for i in ids) for a in range(3)))),list(Vector(tuple(max(v[i][a] for i in ids) for a in range(3))))] if ids else None}
 rows.append(data)
report={'source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'bones':inv,'rows':rows,'facts':['Read actual saved R2 A constraints and custom shapes, not only helper descriptions.','Previous checker selected wholly lowerarm-weighted triangles and did not check mixed elbow/upper-arm skin or shoulder swing/twist.'],'limits':['Surface crossings do not establish containment or natural deformation.','Five sampled phases are diagnosis, not complete new animation review.']}
(O/'audit.json').write_text(json.dumps(report,indent=2)+'\n');assert sha(S)==expected
print('ARM_INVENTORY',json.dumps({n:{'constraints':len(x['constraints']),'shape':x['custom_shape'],'ik_limits':x['ik']['limited']} for n,x in inv.items() if n.startswith(('upperarm','lowerarm','hand'))}),flush=True)
print('REJECTED_ELBOW',json.dumps(rows[0]),flush=True)
