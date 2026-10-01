"""R2 checkpoint: fitted torso articulation, chest flare, tapered waist, calibrated left wrist."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'actions'),str(HERE.parents[1]/'gear'),str(HERE.parents[1]/'sprites')]
import b1_common as b1
import b2_common as b2
import b3_common
import beard_variant
import render_sprites as rs
PART='Hoplite_Guard_Torso'
ALLOWED={PART,'Hoplite_Guard_Undershirt',b1.RIG}
TORSO={'pelvis','spine_01','spine_02','spine_03'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def weights(obj,ids,row):
 for g in obj.vertex_groups:g.remove(ids)
 for n,w in row.items():
  if w>1e-7:(obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)).add(ids,float(w),'REPLACE')
def smooth(t):
 t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def body_sampler(body):
 """Nearest actual torso triangle with interpolated torso weights; arm influences excluded explicitly."""
 body.data.calc_loop_triangles();names={g.index:g.name for g in body.vertex_groups}
 rows=[{names[g.group]:g.weight for g in v.groups if names[g.group] in TORSO} for v in body.data.vertices]
 triangles=[tuple(t.vertices) for t in body.data.loop_triangles if t.material_index==1 and all(sum(rows[i].values())>.55 for i in t.vertices)]
 assert len(triangles)>100
 points=[body.matrix_world@v.co for v in body.data.vertices]
 tree=BVHTree.FromPolygons(points,triangles,all_triangles=True)
 def sample(co):
  hit,_,i,_=tree.find_nearest(co);a,b,c=(points[k] for k in triangles[i])
  v0=b-a;v1=c-a;v2=hit-a
  d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1)
  den=d00*d11-d01*d01
  if abs(den)<1e-16: bary=(1.,0.,0.)
  else:
   v=(d11*d20-d01*d21)/den;w=(d00*d21-d01*d20)/den;bary=(1.-v-w,v,w)
  row={n:sum(max(0.,f)*rows[k].get(n,0.) for f,k in zip(bary,triangles[i])) for n in TORSO}
  total=sum(row.values());assert total>.5
  return {n:w/total for n,w in row.items() if w/total>1e-7}
 return sample,len(triangles)
def wrist_calibration(rig):
 bones=rig.data.bones;lo=bones['lowerarm_l'];ha=bones['hand_l']
 knuckles=sum((bones[n+'_01_l'].head_local for n in ('index','middle','ring','pinky')),Vector())/4
 palm=(knuckles-ha.head_local).normalized();forearm=(lo.tail_local-lo.head_local).normalized()
 correction=palm.rotation_difference(forearm)
 frame=ha.matrix_local.to_quaternion()
 channel=frame.inverted()@correction@frame;channel.normalize()
 return channel,{'method':'Shortest swing aligns actual wrist-to-average four knuckle-root direction to forearm; original finger local rotations retained',
                 'bind_palm_direction':list(palm),'bind_forearm_direction':list(forearm),'bind_palm_bend_deg':math.degrees(palm.angle(forearm)),
                 'straight_hand_l_channel_wxyz':list(channel),'knuckle_bones':[n+'_01_l' for n in ('index','middle','ring','pinky')]}
def main():
 base=HERE.parent/'round2/hoplite_guard_refit_r2.blend';old=json.loads((base.parent/'manifest.json').read_text())
 assert sha(base)==old['candidate_sha256'] and Path(bpy.data.filepath).resolve()==base.resolve()
 ctx=b1.Ctx();saved=b1.capture(ctx.rig)
 protected=[o for o in bpy.data.objects if o.name not in ALLOWED];digest=beard_variant.protected_digest(protected)
 obj=bpy.data.objects[PART];obj.data=obj.data.copy()
 by={}
 for v,c in zip(obj.data.vertices,obj.data.attributes['guard_source_component'].data):by.setdefault(c.value,[]).append(v.index)
 sample,torso_triangles=body_sampler(bpy.data.objects['Male_Peasant_Body'])
 parents={r['component']:r['source_parent_component'] for r in old['changes']['shoulders']}
 rigid=[];records=[]
 for component,ids in by.items():
  p=parents.get(component,component)
  if p in {108,112,127,131}:
   side='l' if p in {108,112} else 'r';sign=1 if side=='l' else -1
   anchor=ctx.rig.data.bones['clavicle_'+side].tail_local
   for i in ids:
    v=obj.data.vertices[i];v.co.x=anchor.x+(v.co.x-anchor.x)*1.15+sign*.022
    v.co.y=anchor.y+(v.co.y-anchor.y)*1.35;v.co.z+=.012
  elif p in {109,110,111,128,129,130}:
   side='l' if p in {109,110,111} else 'r';bone=ctx.rig.data.bones['upperarm_'+side]
   axis=(bone.tail_local-bone.head_local).normalized()
   for i in ids:
    v=obj.data.vertices[i];center=bone.head_local+axis*(v.co-bone.head_local).dot(axis);r=v.co-center
    if r.length>1e-6:v.co=center+r.normalized()*(r.length*1.08+.016)
  elif component<443:
   # Flare above the unchanged belt, taper the neckline separately. No cumulative whole-body scaling.
   for i in ids:
    v=obj.data.vertices[i];flare=smooth((v.co.z-1.01)/.23)
    if abs(v.co.x)<.085 and v.co.z>1.34:flare*=1.-smooth((v.co.z-1.34)/.075)
    v.co.x*=1.+.14*flare;v.co.y=-.020+(v.co.y+.020)*(1.+.12*flare)
   if component in {107,113,132}:
    # Leather collar/straps articulate continuously with the torso, never the arm bones.
    for i in ids:weights(obj,[i],sample(obj.matrix_world@obj.data.vertices[i].co))
   else:
    # Each metal lamella remains rigid, but neighboring rows follow their own seated torso station.
    rows=[sample(obj.matrix_world@obj.data.vertices[i].co) for i in ids]
    row={n:sum(r.get(n,0.) for r in rows)/len(rows) for n in TORSO}
    weights(obj,ids,row);rigid.append(component)
    records.append({'component':component,'weights':row})
 obj.data.update()
 # R1 shrank the retained cloth to 80%, leaving a false gap under the widened shell.
 shirt=bpy.data.objects['Hoplite_Guard_Undershirt'];shirt.data=shirt.data.copy()
 for v in shirt.data.vertices:v.co.x/=.80;v.co.y/=.80;v.co.z=1.+(v.co.z-1.)/.97
 shirt.data.update()
 q,wrist=wrist_calibration(ctx.rig)
 actions={}
 for name,source,action in [('run','run_candidate/round2/run.json','Hoplite_Run_Phases'),('walk','b3/walk.json','Hoplite_B3_Walk_Phases'),('rest','b6_rest_relaxed/D3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases')]:
  path=HERE.parents[1]/'actions'/source;data=json.loads(path.read_text());original=json.loads(path.read_text())
  # Change only the left wrist channel. Shield is forearm-parented, so its mount stays exact.
  if name!='rest':
   seq=data['actions'][action]['rotation_quaternion']['hand_l'];seq[:]=[list(q) for _ in seq]
   data['meta']['guard_r3_left_wrist']={**wrist,'source_sha256':sha(path),'protected':'All other bone channels, finger poses, prop matrices, frames, timing and metadata unchanged'}
  out=HERE/(name+'.json');out.write_text(json.dumps(data,indent=1),encoding='utf-8')
  actions[name]={'source':source,'source_sha256':sha(path),'candidate':str(out),'candidate_sha256':sha(out),'action':action}
 saved['hand_l']=(q,saved['hand_l'][1]);b1.apply_pose(ctx,saved)
 assert beard_variant.protected_digest(protected)==digest
 candidate=HERE/'hoplite_guard_refit_r3.blend';bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 manifest={'object':beard_variant.OBJECT,'variant':'black_beard','candidate':str(candidate),'candidate_sha256':sha(candidate),
           'source':str(base),'source_sha256':sha(base),'protected_object_sha256':digest,
           'allowed_objects':sorted(ALLOWED),'builder_sha256':sha(Path(__file__)),
           'changes':{'upper_chest_width_flare':.14,'upper_chest_depth_flare':.12,'waist_fixed_below_z':1.01,
                      'pauldron_outward_m':.022,'pauldron_height_m':.012,'pauldron_depth_scale':1.35,
                      'torso_weight_source':'Actual original torso triangles, torso-only influences normalized; each metal lamella rigid separately',
                      'torso_reference_triangles':torso_triangles,'rigid_components':rigid,'component_weights':records,
                      'undershirt':'Restored original core cloth dimensions; removed old shoulder pads stay removed',
                      'wrist':wrist},'actions':actions,
           'status':'R2 rejected: front/back clipping, detachment and shield wrist; R3 proposed correction pending author review; no atlas/install'}
 (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
 print('## R3 saved; rigid lamellae',len(rigid),'torso triangles',torso_triangles,'bind palm bend',wrist['bind_palm_bend_deg'],flush=True)
if __name__=='__main__':main()
