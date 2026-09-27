"""All-frame, native-body geometry QA for the isolated registered gait proof."""
import bpy
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'
rig=bpy.data.objects['AnimalArmature']
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
edges=[tuple(e.vertices) for e in body.data.edges]
rest=[v.co.copy() for v in body.data.vertices]
restlen=[(rest[a]-rest[b]).length for a,b in edges]

def points():
    dg=bpy.context.evaluated_depsgraph_get()
    obj=body.evaluated_get(dg)
    mesh=obj.to_mesh()
    out=[obj.matrix_world @ v.co for v in mesh.vertices]
    obj.to_mesh_clear()
    return out

def percentile(x,q):
    xs=sorted(x)
    return xs[min(len(xs)-1,int(q*(len(xs)-1)))]

report={}
for label,action in [('Idle','Horse_Idle'),
                     ('Walk','Kenchoo_Proof_Walk_Registered'),
                     ('Canter','Kenchoo_Proof_Canter_Registered'),
                     ('Gallop','Kenchoo_Proof_Gallop_Registered')]:
    rig.animation_data_create().action=bpy.data.actions[action]
    frames=[]
    for f in range(33):
        bpy.context.scene.frame_set(f)
        p=points()
        edge_ratio=[(p[a]-p[b]).length/l if l>1e-5 else 1 for (a,b),l in zip(edges,restlen)]
        frames.append({'f':f,'points':p,'edge_p99':round(percentile(edge_ratio,.99),3),
                       'edge_max':round(max(edge_ratio),3)})
    steps=[max((a-b).length for a,b in zip(frames[i]['points'],frames[i+1]['points']))
           for i in range(32)]
    closure=max((a-b).length for a,b in zip(frames[0]['points'],frames[32]['points']))
    report[label]={'action':action,'max_vertex_step_m':round(max(steps),4),
                   'median_vertex_step_m':round(percentile(steps,.5),4),
                   'seam_step_m':round(steps[31],4),'loop_closure_m':round(closure,6),
                   'edge_stretch_p99_max':round(max(x['edge_p99'] for x in frames[:32]),3),
                   'edge_stretch_max':round(max(x['edge_max'] for x in frames[:32]),3),
                   'max_step_frame':steps.index(max(steps)),
                   'per_frame_max_step_m':[round(x,4) for x in steps]}
    print('VERIFY',label,report[label],flush=True)
(OUT/'geometry_qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
