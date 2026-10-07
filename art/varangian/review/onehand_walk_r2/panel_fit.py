"""Walk R2 garment fit, step 1: the quilted team-cloth skirt panels follow the thighs part of the way (as a padded skirt
is carried by the legs), more toward the hem: blend factor 0 at the belt rising to PANEL_FOLLOW at the hem, each side's
panel toward its own thigh (centre front toward both); front panels only, fading out over 4 cm at the hip line. Per-frame bind-space shape keys on the walk copy only;
the approved mesh, weights and materials are unchanged. Step 2 (layer_fit.py) then tucks any trouser still showing."""
import bpy,json,sys,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];ART=REV.parents[1]
PANEL_FOLLOW=float(args[2]) if len(args)>2 else .6
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();report=json.loads((H/f'build_checks_{KEY}.json').read_text())
src=Path(report['cloth_candidate']);assert sha(src)==report['cloth_candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
t=bpy.data.objects['Varangian_Armour_Torso'];me=t.data;assert not me.shape_keys;me.calc_loop_triangles()
lv=np.array([list(x.vertices) for x in me.loop_triangles]);lm=np.array([me.polygons[x.polygon_index].material_index for x in me.loop_triangles]);team=[i for i,m in enumerate(me.materials) if m and 'Padded_Team' in m.name][0]
bind=np.array([v.co for v in me.vertices]);tw=np.array(t.matrix_world);bw=bind@tw[:3,:3].T+tw[:3,3];belt=float((rig.matrix_world@rig.data.bones['pelvis'].head_local).z)
skirt=np.array([i for i in np.unique(lv[lm==team]) if bw[i,2]<belt-.02]);hem=float(bw[skirt,2].min());top=belt-.02
# Front panels only: the back skirt hangs under the cloak mantle (following there pushed it into the baked mantle).
hip_y=float((rig.matrix_world@rig.data.bones['thigh_l'].head_local).y);front=np.clip((hip_y-bw[skirt,1])/.04,0,1)
beta=np.clip((top-bw[skirt,2])/(top-hem),0,1)*PANEL_FOLLOW*front
side=np.clip((bw[skirt,0]+.03)/.06,0,1)  # 0 = character right (-X) -> thigh_r, 1 = left -> thigh_l
groups={g.index:g.name for g in t.vertex_groups};W=[{groups[g.group]:g.weight for g in me.vertices[i].groups if groups[g.group] in rig.pose.bones} for i in skirt]
print('PANEL_SKIRT',len(skirt),'hem',hem,'belt',belt,'follow',PANEL_FOLLOW,flush=True)
basis=t.shape_key_add(name='Walk R2 garment basis');twi=np.linalg.inv(tw[:3,:3]);T=60;mx=0
for f in range(T+1):
 g=f%T;sc.frame_set(g);bpy.context.view_layer.update();co=ac.world_mesh(t)[0]
 M={b.name:np.array(rig.matrix_world@b.matrix@b.bone.matrix_local.inverted()@rig.matrix_world.inverted()) for b in rig.pose.bones}
 kb=t.shape_key_add(name=f'Walk R2 panel fit {f:03d}');new=bind.copy()
 for k,i in enumerate(skirt):
  pw=np.r_[bw[i],1];thigh=(1-side[k])*(M['thigh_r']@pw)[:3]+side[k]*(M['thigh_l']@pw)[:3]
  d=beta[k]*(thigh-co[i]);mx=max(mx,float(np.linalg.norm(d)))
  w=W[k];s=sum(w.values());Rv=sum(wt*M[b][:3,:3] for b,wt in w.items())/s;new[i]=bind[i]+twi@np.linalg.solve(Rv,d)
 for p,v in zip(kb.data,new):p.co=Vector(v)
 kb.value=0;kb.keyframe_insert('value',frame=f-1);kb.value=1;kb.keyframe_insert('value',frame=f);kb.value=0;kb.keyframe_insert('value',frame=f+1)
for fc in me.shape_keys.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='LINEAR'
t['walk_panel_fit']=__doc__.strip()
sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
out=H/f'Varangian_OneHand_Walk_R2_{KEY}_panel.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
report['panel_candidate']=str(out);report['panel_candidate_sha256']=sha(out);report['panel_fit']=dict(front_vertices=int((front>0).sum()),skirt_vertices=int(len(skirt)),follow_at_hem=PANEL_FOLLOW,max_move_m=mx)
(H/f'build_checks_{KEY}.json').write_text(json.dumps(report,indent=1));print('PANEL_FIT_SAVED',KEY,report['panel_candidate_sha256'],report['panel_fit'],flush=True)
