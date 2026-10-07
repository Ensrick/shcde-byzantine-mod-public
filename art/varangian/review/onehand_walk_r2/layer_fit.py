"""Walk R2 garment layering: keep the trouser thighs under the quilted team-cloth skirt (both are Varangian_Armour_Torso).
When a thigh swings forward the trousers pierced the skirt panels. Per frame, trouser vertices (thigh-skinned, other
material) that lie under a skirt face and closer than 4 mm behind it, or in front of it, are moved back to 4 mm behind
the skirt along the skirt normal, with a 4 cm falloff on neighbouring trouser vertices and 3-frame smoothing. Only where
the approved rest does not already show the trousers at that spot. Stored as per-frame bind-space shape keys, so the
skirt itself is unchanged and everything still follows the armature."""
import bpy,json,sys,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];ART=REV.parents[1]
sys.path.insert(0,str(ART/'tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();report=json.loads((H/f'build_checks_{KEY}.json').read_text())
src=Path(report.get('panel_candidate',report['cloth_candidate']));assert sha(src)==report.get('panel_candidate_sha256',report['cloth_candidate_sha256'])
GAP=.004;FALL=.04
def setup(t,rig):
 me=t.data;me.calc_loop_triangles();bind_src=me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices;lv=np.array([list(x.vertices) for x in me.loop_triangles]);lm=np.array([me.polygons[x.polygon_index].material_index for x in me.loop_triangles])
 team=[i for i,m in enumerate(me.materials) if m and 'Padded_Team' in m.name][0];g={x.index:x.name for x in t.vertex_groups}
 th=np.array([sum(w.weight for w in v.groups if g[w.group] in ('thigh_l','thigh_r')) for v in me.vertices]);bind=np.array([v.co for v in bind_src]);belt=float((rig.matrix_world@rig.data.bones['pelvis'].head_local).z)
 skirt_tris=lv[(lm==team)&(bind[lv][:,:,2].mean(1)<belt)];team_v=set(np.unique(lv[lm==team]).tolist())
 trousers=np.array([i for i in range(len(bind)) if th[i]>.3 and i not in team_v and bind[i,2]<belt])
 return me,skirt_tris,trousers,bind,belt
def depth(co,skirt_tris,trousers):
 """Signed distance of each trouser vertex in front of the skirt surface (positive = in front), and the skirt normal,
 only where the closest skirt point is inside a face (the vertex is under the panel, not below the hem)."""
 tree=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(int(i) for i in x) for x in skirt_tris]);d=np.full(len(trousers),np.nan);N=np.zeros((len(trousers),3))
 for k,i in enumerate(trousers):
  h=tree.find_nearest(Vector(co[i]),.06)
  if h[0] is None:continue
  n=np.array(h[1]);s=(co[i]-np.array(h[0]))@n
  if abs(abs(s)-h[3])<.0015:d[k]=s;N[k]=n
 return d,N
cal=json.loads((H/'calibration.json').read_text());REST_SCENE=REV.parents[2]/cal['scenes'][KEY]['path'];assert sha(REST_SCENE)==cal['scenes'][KEY]['sha256']
bpy.ops.wm.open_mainfile(filepath=str(REST_SCENE));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
t=bpy.data.objects['Varangian_Armour_Torso'];me,skirt_tris,trousers,bind,belt=setup(t,bpy.data.objects['Shared_Humanoid_CC0_Rig']);rest_d,_=depth(ac.world_mesh(t)[0],skirt_tris,trousers)
print('REST_TROUSERS_UNDER_SKIRT',int(np.sum(~np.isnan(rest_d))),'IN_FRONT',int(np.sum(rest_d>0)),flush=True)
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
t=bpy.data.objects['Varangian_Armour_Torso'];me,skirt_tris,trousers,bind,belt=setup(t,rig)
groups={g.index:g.name for g in t.vertex_groups};W=[{groups[g.group]:g.weight for g in me.vertices[i].groups if groups[g.group] in rig.pose.bones} for i in trousers]
TB=bind[trousers];DD=np.linalg.norm(TB[:,None,:]-TB[None,:,:],axis=2);F=np.clip(1-DD/FALL,0,None)**2
T=60;raw=np.zeros((T,len(trousers),3));tw=np.array(t.matrix_world)
for f in range(T):
 sc.frame_set(f);bpy.context.view_layer.update();co=ac.world_mesh(t)[0];disp=np.zeros((len(trousers),3))
 for it in range(3):
  cur=co.copy();cur[trousers]+=disp;d,N=depth(cur,skirt_tris,trousers)
  allow=np.where(np.isnan(rest_d),-GAP,np.maximum(-GAP,rest_d))
  bad=(~np.isnan(d))&(d>allow+1e-4);mag=np.where(bad,d+GAP,0)
  if mag.max()<1e-5:break
  contrib=F*mag[None,:];j=np.argmax(contrib,axis=1);best=contrib[np.arange(len(trousers)),j];disp+=-N[j]*best[:,None]
 raw[f]=disp
 if f%10==0:print('LAYER_FIT',KEY,f,round(float(np.linalg.norm(disp,axis=1).max())*1000,1),int((np.linalg.norm(disp,axis=1)>1e-4).sum()),flush=True)
k=np.array([.25,.5,.25]);sm=np.array([sum(k[m]*raw[(f+m-1)%T] for m in range(3)) for f in range(T)])
mr=np.linalg.norm(raw,axis=2);ms=np.linalg.norm(sm,axis=2);fin=sm*np.where(ms>1e-9,np.maximum(1,mr/np.maximum(ms,1e-9)),1)[:,:,None]
basis=me.shape_keys.key_blocks[0] if me.shape_keys else t.shape_key_add(name='Walk R2 layer basis');twi=np.linalg.inv(tw[:3,:3])
for f in range(T+1):
 g=f%T;sc.frame_set(g);bpy.context.view_layer.update();M={b.name:np.array(rig.matrix_world@b.matrix@b.bone.matrix_local.inverted()@rig.matrix_world.inverted())[:3,:3] for b in rig.pose.bones}
 kb=t.shape_key_add(name=f'Walk R2 layer fit {f:03d}');co=bind.copy()
 for idx,i in enumerate(trousers):
  if np.linalg.norm(fin[g,idx])>0:
   w=W[idx];s=sum(w.values());Rv=sum(wt*M[b] for b,wt in w.items())/s;co[i]=bind[i]+twi@np.linalg.solve(Rv,fin[g,idx])
 for p,v in zip(kb.data,co):p.co=Vector(v)
 kb.value=0;kb.keyframe_insert('value',frame=f-1);kb.value=1;kb.keyframe_insert('value',frame=f);kb.value=0;kb.keyframe_insert('value',frame=f+1)
for fc in me.shape_keys.animation_data.action.fcurves:
 for kp in fc.keyframe_points:kp.interpolation='LINEAR'
t['walk_layer_fit']=__doc__.strip()
sc.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
out=H/f'Varangian_OneHand_Walk_R2_{KEY}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
report['candidate']=str(out);report['candidate_sha256']=sha(out);report.pop('skirt_fit',None);report['layer_fit']=dict(trouser_vertices=int(len(trousers)),gap_m=GAP,falloff_m=FALL,max_pull_m=float(np.linalg.norm(fin,axis=2).max()),frames_with_pull=int((np.linalg.norm(fin,axis=2).max(1)>1e-4).sum()))
(H/f'build_checks_{KEY}.json').write_text(json.dumps(report,indent=1));print('LAYER_FIT_SAVED',KEY,report['candidate_sha256'],report['layer_fit'],flush=True)
