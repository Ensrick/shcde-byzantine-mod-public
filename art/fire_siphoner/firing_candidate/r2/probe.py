"""Read-only lower-chain observation of the accepted firing joins."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,b1
import finish_common
r=json.loads((UNIT/'finish_r1/final_receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
m=Motion();report={}
for label in ('rest','ready','aim','rest_to_ready','rest_to_aim','ready_to_aim'):
    pair=r['pairs'][label];rows=[]
    for i in range(9 if pair['range'][1]>1 else 1):
        t=1+(pair['range'][1]-1)*i/8
        finish_common.pose(r,label,t);bpy.context.view_layer.update()
        row={'frame':t,'feet':{},'knees':{},'rot':{}}
        for s in 'lr':
            a,k,e=[m.rig.pose.bones[n+'_'+s] for n in ('thigh','calf','foot')]
            d=(e.head-a.head).normalized();bend=k.head-a.head-d*(k.head-a.head).dot(d)
            toe=e.matrix.col[1].xyz
            row['feet'][s]={'point':list(m.rig.matrix_world@e.head),'sole':b1.sole_min(m.ctx,s),'toe':list(toe)}
            row['knees'][s]={'bend_length':bend.length,'direction':list(bend.normalized()),
                            'flexion':180-math.degrees((a.head-k.head).angle(e.head-k.head)),
                            'point':list(k.head)}
            row['rot'][s]={n:list(m.rig.pose.bones[n+'_'+s].matrix.to_quaternion()) for n in ('thigh','calf','foot')}
        rows.append(row)
    report[label]=rows
(HERE/'source_lower_chain.json').write_text(json.dumps(report,indent=2)+'\n')
print('SOURCE LOWER-CHAIN OBSERVATION',len(report),'actions',flush=True)
