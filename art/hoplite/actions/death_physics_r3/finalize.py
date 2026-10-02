"""Restore donor-rounding scales; map baked physics to 24 native review phases."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
import b1_common as b1
KIND=sys.argv[sys.argv.index('--')+1]
record=json.loads((HERE/(KIND+'_build.json')).read_text())
bpy.ops.wm.open_mainfile(filepath=record['base']);rig=bpy.data.objects[b1.RIG]
scales={b.name:list(b.scale) for b in rig.pose.bones}
bpy.ops.wm.open_mainfile(filepath=record['candidate']);rig=bpy.data.objects[b1.RIG]
for b in rig.pose.bones:b.scale=scales[b.name]
bpy.context.scene.frame_set(0);bpy.ops.wm.save_as_mainfile(filepath=record['candidate'])
record['saved_scales']=scales;record['candidate_sha256']=hashlib.sha256(Path(record['candidate']).read_bytes()).hexdigest().upper()
(HERE/(KIND+'_build.json')).write_text(json.dumps(record,indent=2))
state=json.loads((HERE/('death_'+KIND+'.json')).read_text());act=next(iter(state['actions'].values()))
poses=[{n:(Quaternion(act['rotation_quaternion'][n][i]),Vector(act['location'].get(n,[[0,0,0]]*len(act['frames']))[i])) for n in b1.BODY} for i in range(len(act['frames']))]
times=[i*45/19 for i in range(20)]+[51,60,70,82]
phaseposes=[b1.interp(poses,t) for t in times]
def interp_m(rows,t):
 i=int(t);w=t-i;a=Matrix([rows[i][j:j+4] for j in range(0,16,4)]);b=Matrix([rows[min(i+1,len(rows)-1)][j:j+4] for j in range(0,16,4)])
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose()
 return Matrix.LocRotScale(la.lerp(lb,w),qa.slerp(qb,w),sa.lerp(sb,w))
state['meta']['props_armature_space_4x4_row_major']={k:[[float(v) for row in interp_m(rows,t) for v in row] for t in times] for k,rows in state['meta']['props_armature_space_4x4_row_major'].items()}
state['meta']['phase_source_frames']=times;state['meta']['native_phase_ms']=75
state['meta']['retiming']='Initial fall 0..45 physical frames over 20 phases; settling 51/60/70/82. Original trajectory retained.'
state['actions']={'Hoplite_Bullet_'+KIND+'_Phases_R3':dict(frames=list(range(1,25)),**b1.pose_rows(phaseposes))}
(HERE/('death_'+KIND+'_phases.json')).write_text(json.dumps(state,indent=1))
print('FINALIZED',KIND,flush=True)
