"""Preserve R86 gait; guarded shield carry with source-driven sword-arm swing."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'walk_r86/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
src=json.loads((HERE/'upper_capture.json').read_text())
for s in src.values():assert h.sha(s['scene'])==s['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
h.c.ac.play(rig,bpy.data.actions[m['action']]);bases=[]
for row in src['arms']['rows']:
 f=1+row['time']*2.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 bases.append({n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()})
rig.animation_data_clear()
def basis(n,matrices,rest=None,parents=None):
 b=rig.data.bones[n];parent=b.parent.name if b.parent else None
 local=b.matrix_local if rest is None else Matrix(rest[n])
 parent=parent if parents is None else parents[n]
 parlocal=rig.data.bones[parent].matrix_local if rest is None and parent else Matrix(rest[parent]) if parent else None
 return local.inverted()@parlocal@matrices[parent].inverted()@matrices[n] if parent else local.inverted()@matrices[n]
guard=src['guard'];gm={n:Matrix(v) for n,v in guard['matrices'].items()}
guard_basis={n:basis(n,gm,guard['rest_matrices'],guard['parents']).decompose() for n in ('upperarm_l','lowerarm_l')}
weights={'clavicle_r':.2,'upperarm_r':.75,'lowerarm_r':.45}
donor={n:[] for n in weights}
for row in src['arms']['rows']:
 mats={n:Matrix(v) for n,v in row['matrices'].items()}
 for n in weights:donor[n].append(basis(n,mats).to_quaternion())
mean={}
for n,qs in donor.items():
 ref=qs[0];acc=Vector((0,0,0,0))
 for q in qs[:-1]:
  q=q.copy();q.make_compatible(ref);acc+=Vector(q)
 # mathutils Vector.normalize treats the fourth component as homogeneous w,
 # not as the fourth quaternion component. Normalize the Quaternion itself.
 mean[n]=Quaternion(tuple(acc));mean[n].normalize()
 assert abs(sum(v*v for v in mean[n])-1)<1e-5
keys={};last={};records=[]
for index,row in enumerate(src['arms']['rows']):
 f=1+row['time']*2.5
 for n,p in ps.items():
  q,l,s=bases[index][n];q=q.copy()
  if n in guard_basis:l,q,s=guard_basis[n];q=q.copy()
  if n in weights:
   # Apply the donor offset in the parent/bind frame. Right-multiplying would
   # turn a fore/aft walk swing into sideways travel in the sword carry frame.
   delta=donor[n][index]@mean[n].inverted();delta.normalize();q=Quaternion().slerp(delta,weights[n])@q;q.normalize()
  p.rotation_quaternion=q;p.location=l;p.scale=s
 bpy.context.view_layer.update()
 hand=ps['hand_l'];wrist=hand.head.copy();fore=(wrist-ps['lowerarm_l'].head).normalized();knuckle=(ps['middle_01_l'].head-wrist).normalized()
 hand.matrix=Matrix.Translation(wrist)@(knuckle.rotation_difference(fore).to_matrix()@hand.matrix.to_3x3().normalized()).to_4x4();bpy.context.view_layer.update()
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,float(v)))
 records.append({'frame':f,'left_wrist':list(hand.head),'right_wrist':list(ps['hand_r'].head)})
action=h.c.ac.write_keys('Vanguard_R87_Guarded_Shield_Sword_Walk',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=81;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r87');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_walk_r87.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(m);new.update(scene=str(dest),sha256=h.sha(dest),action=action.name,source_scene=m['scene'],source_sha256=m['sha256'],raw_render_root=str(out),status='Guarded walk correction, complete inspection pending',author_review='pending',scope='Preserved R86 full gait and original appearance. R69 raised shield arm; Quaternius full walk shoulder/elbow offsets, no wrist/finger swing or grip changes.',construction_rows=records,upper_body_sources={k:{n:v for n,v in s.items() if n not in ('rows','matrices','rest_matrices','parents')} for k,s in src.items()},arm_swing_weights=weights)
(HERE/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
print('## R87 guarded walk saved',str(dest),flush=True)
print('## Wrist excursion', {side:[max(r[side][j] for r in records)-min(r[side][j] for r in records) for j in range(3)] for side in ('left_wrist','right_wrist')},flush=True)
