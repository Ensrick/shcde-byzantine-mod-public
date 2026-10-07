"""Fresh-reopen checks of a saved one-handed walk scene: native guards, rest bind, soles, stance slip, grips,
loop seam, weapon/shield crossings with the body. Read-only."""
import bpy,json,sys,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];scene=Path(args[2]);out=Path(args[3]);ART=REV.parents[1]
sys.path[:0]=[str(ART/'tools'),str(REV/'danish_straight_legs_r5')];import anim_cookbook as ac,controls
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();cal=json.loads((H/'calibration.json').read_text());S=cal['scenes'][KEY];BASE='--baseline' in args;b=dict(setups={}) if BASE else json.loads((H/f'build_checks_{KEY}.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(scene));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
for k,s in b['setups'].items():controls.validate(rig,s)
rest_err=max(max(abs(x-y) for r1,r2 in zip(rig.data.bones[n].matrix_local,Matrix(m)) for x,y in zip(r1,r2)) for n,m in S['original_rest'].items())
soles=json.loads((REV/'danish_straight_legs_r5/sole_regions.json').read_text());bg=bpy.data.objects['Varangian_Armour_BG']
weapon=bpy.data.objects[S['weapon']];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield']
BODY=[n for n in ['Varangian_Armour_BG','Varangian_Armour_Torso','Male_Peasant_Arms','Varangian_Armour_Throat'] if n in bpy.data.objects and not bpy.data.objects[n].hide_render]
def bvh(o):
 co,tri=ac.world_mesh(o);return BVHTree.FromPolygons([tuple(v) for v in co],[tuple(int(i) for i in t) for t in tri]),co,tri
def hand_zone(co,tri,centre,radius):
 keep=np.linalg.norm(co[tri].mean(1)-centre,axis=1)>radius;return keep
rows=[];poses=[]
N=(sc.frame_end-sc.frame_start)*2+1 if BASE else 121
for i in range(N):
 t=sc.frame_start+i*.5 if BASE else i*.5;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 verts=ac.world_mesh(bg)[0];sole={s:float(verts[soles[s]['all_ids'],2].min()) for s in soles};heel={s:float(verts[soles[s]['heel_ids'],2].min()) for s in soles};toe={s:float(verts[soles[s]['toe_ids'],2].min()) for s in soles}
 centre={s:verts[soles[s]['all_ids']].mean(0).tolist() for s in soles}
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;fore=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix
 wm=weapon.evaluated_get(dg).matrix_world;smx=shield.evaluated_get(dg).matrix_world
 grip=np.abs(np.array(hand.inverted()@wm)-np.array(S['weapon_in_hand'])).max();strap=np.abs(np.array(fore.inverted()@smx)-np.array(S['shield_in_forearm'])).max()
 poses.append({p.name:np.array(rig.matrix_world@p.matrix) for p in rig.pose.bones})
 legs={}
 for s in soles:
  P=lambda b:np.array((rig.matrix_world@rig.pose.bones[b].matrix).translation);hip,knee,ank=P('thigh_'+s),P('calf_'+s),P('foot_'+s)
  d=verts[soles[s]['toe_ids']].mean(0)-verts[soles[s]['heel_ids']].mean(0);d[2]=0;d/=np.linalg.norm(d);nrm=np.cross(ank-hip,d);nrm/=np.linalg.norm(nrm)
  u=knee-hip;v=ank-knee;fy=np.array(rig.pose.bones['foot_'+s].matrix.to_3x3().col[1]);by=np.array(rig.pose.bones['ball_'+s].matrix.to_3x3().col[1])
  yw=math.radians(7. if s=='l' else -7.);dw=np.array([math.sin(yw),-math.cos(yw),0.]);nw=np.cross(ank-hip,dw);nw/=np.linalg.norm(nw)
  legs[s]=dict(knee_off_walk_plane_m=float(u@nw),knee_flex_deg=float(np.degrees(np.arccos(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))),knee_off_plane_m=float(u@nrm),boot_yaw_deg=float(np.degrees(np.arctan2(d[0],-d[1]))),toe_joint_minus_bind_deg=float(np.degrees(np.arccos(np.clip(fy@by,-1,1))))-24.2888)
 row=dict(frame=t,sole_min_m=sole,heel_min_m=heel,toe_min_m=toe,sole_centre=centre,grip_matrix_error=float(grip),strap_matrix_error=float(strap),legs=legs)
 if i%2==0:
  wt,wco,wtri=bvh(weapon);st,sco,stri=bvh(shield);crossings={}
  for n in BODY:
   bt,bco,btri=bvh(bpy.data.objects[n]);pairs=wt.overlap(bt)
   if n=='Male_Peasant_Arms':
    hc=np.array(hand.translation);keep=hand_zone(bco,btri,hc,.12);pairs=[p for p in pairs if keep[p[1]]]
   crossings['weapon|'+n]=len(pairs);pairs=st.overlap(bt)
   if n=='Male_Peasant_Arms':
    fc=np.array((fore@Matrix.Translation((0,.13,0))).translation);keep=hand_zone(bco,btri,fc,.17);pairs=[p for p in pairs if keep[p[1]]]
   crossings['shield|'+n]=len(pairs)
  crossings['weapon|shield']=len(wt.overlap(st))
  for c in b.get('cloth_objects',[]):
   ct,cco,ctri=bvh(bpy.data.objects[c]);short=c.split('| ')[-1]
   for n in BODY+[S['weapon'],'Varangian_Core_sword_shield_Shield']:
    tt=wt if n==S['weapon'] else st if n=='Varangian_Core_sword_shield_Shield' else bvh(bpy.data.objects[n])[0];crossings['cloak '+short+'|'+n]=len(ct.overlap(tt))
   row.setdefault('cloak_lowest_m',{})[short]=float(cco[:,2].min())
  row['crossings']=crossings;row['weapon_lowest_m']=float(wco[:,2].min());row['shield_lowest_m']=float(sco[:,2].min())
 rows.append(row)
 if i%20==0:print('VERIFY',KEY,t,{k:round(v*1000,1) for k,v in sole.items()},row.get('crossings'),flush=True)
seam=max(float(np.abs(poses[0][n]-poses[-1][n]).max()) for n in poses[0])
vel=max(float(np.abs((poses[1][n]-poses[0][n])-(poses[-1][n]-poses[-2][n])).max()) for n in poses[0])
# Stance slip: while a boot's sole is within 6 mm of its lowest, its horizontal velocity should equal the treadmill speed.
slip={}
for s in 'lr':
 z=np.array([r['sole_min_m'][s] for r in rows]);c=np.array([r['sole_centre'][s] for r in rows]);stance=z<z.min()+.006;v=np.diff(c[:,:2],axis=0)/(1/60);sv=[v[i] for i in range(len(v)) if stance[i] and stance[i+1]]
 sv=np.array(sv);slip[s]=dict(stance_samples=len(sv),mean_ground_speed_mps=float(np.linalg.norm(sv.mean(0))) if len(sv) else None,lateral_speed_sd_mps=float(sv[:,0].std()) if len(sv) else None,forward_speed_sd_mps=float(sv[:,1].std()) if len(sv) else None)
cross={}
for r in rows:
 for k,v in r.get('crossings',{}).items():cross[k]=max(cross.get(k,0),v)
flat_rows={s:[r for r in rows if r['heel_min_m'][s]<.004 and r['toe_min_m'][s]<.006] for s in 'lr'}
leg_summary={s:dict(knee_off_walk_plane_max_m=max(abs(r['legs'][s]['knee_off_walk_plane_m']) for r in rows),flat_stance_knee_off_boot_plane_max_m=max((abs(r['legs'][s]['knee_off_plane_m']) for r in flat_rows[s]),default=None),knee_flex_range_deg=[min(r['legs'][s]['knee_flex_deg'] for r in rows),max(r['legs'][s]['knee_flex_deg'] for r in rows)],
 flat_stance_samples=len(flat_rows[s]),flat_stance_boot_yaw_deg=[min(r['legs'][s]['boot_yaw_deg'] for r in flat_rows[s]),max(r['legs'][s]['boot_yaw_deg'] for r in flat_rows[s])] if flat_rows[s] else None,
 flat_stance_toe_joint_minus_bind_deg=[min(r['legs'][s]['toe_joint_minus_bind_deg'] for r in flat_rows[s]),max(r['legs'][s]['toe_joint_minus_bind_deg'] for r in flat_rows[s])] if flat_rows[s] else None,
 toe_joint_max_minus_bind_deg=max(r['legs'][s]['toe_joint_minus_bind_deg'] for r in rows),flat_stance_knee_flex_deg=[min(r['legs'][s]['knee_flex_deg'] for r in flat_rows[s]),max(r['legs'][s]['knee_flex_deg'] for r in flat_rows[s])] if flat_rows[s] else None) for s in 'lr'}
summary=dict(variant=KEY,legs=leg_summary,scene=str(scene),scene_sha256=sha(scene),samples=len(rows),rest_bind_max_difference=rest_err,guards_validated=list(b['setups']),
 sole_min_m=min(min(r['sole_min_m'].values()) for r in rows),sole_max_of_min_m=max(min(r['sole_min_m'].values()) for r in rows),
 grip_matrix_error_max=max(r['grip_matrix_error'] for r in rows),strap_matrix_error_max=max(r['strap_matrix_error'] for r in rows),
 loop_seam_matrix_difference=seam,loop_velocity_difference=vel,stance_slip=slip,max_crossing_pairs=cross,
 weapon_lowest_m=min(r['weapon_lowest_m'] for r in rows if 'weapon_lowest_m' in r),shield_lowest_m=min(r['shield_lowest_m'] for r in rows if 'shield_lowest_m' in r),
 limitations=['Triangle overlap counts at integer frames; continuous collision not certified.','Hand-grip and forearm-strap zones are excluded from the arm crossing count (12 cm around the wrist, 17 cm around the strap).','Stance slip uses the boot sole centroid; in-place loop, runtime travel speed not tested.'])
json.dump(dict(summary=summary,rows=rows),open(out,'w'),indent=1);print('VERIFY_SUMMARY',json.dumps(summary),flush=True)
