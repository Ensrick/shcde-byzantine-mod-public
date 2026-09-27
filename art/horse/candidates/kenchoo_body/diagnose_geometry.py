"""Locate extreme mesh jumps/edge stretch without altering the proof."""
import bpy
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'
rig=bpy.data.objects['AnimalArmature']
body=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
names={g.index:g.name for g in body.vertex_groups}
def w(i):
    return sorted([(names[x.group],round(x.weight,3)) for x in body.data.vertices[i].groups],key=lambda x:-x[1])[:4]
def pts():
    dg=bpy.context.evaluated_depsgraph_get();ob=body.evaluated_get(dg);m=ob.to_mesh()
    out=[ob.matrix_world @ v.co for v in m.vertices];ob.to_mesh_clear();return out
def v3(p):return [round(x,4) for x in p]

report={}
for action,frames in [('Horse_Idle',(25,26)),('Kenchoo_Proof_Walk_Registered',(16,17)),
                       ('Kenchoo_Proof_Canter_Registered',(1,2)),
                       ('Kenchoo_Proof_Gallop_Registered',(30,31))]:
    rig.animation_data_create().action=bpy.data.actions[action]
    bpy.context.scene.frame_set(frames[0]);a=pts()
    bpy.context.scene.frame_set(frames[1]);b=pts()
    ds=sorted([((a[i]-b[i]).length,i) for i in range(len(a))],reverse=True)
    jump=[{'i':i,'delta_m':round(d,4),'rest':v3(body.data.vertices[i].co),
           'at0':v3(a[i]),'at1':v3(b[i]),'weights':w(i)} for d,i in ds[:12]]
    lengths=[]
    for e in body.data.edges:
        i,j=e.vertices
        rest=(body.data.vertices[i].co-body.data.vertices[j].co).length
        now=(a[i]-a[j]).length
        if rest>.005:lengths.append((now/rest,now-rest,i,j))
    lengths.sort(reverse=True)
    stretch=[{'ratio':round(r,2),'delta_m':round(d,4),'i':i,'j':j,
              'ri':v3(body.data.vertices[i].co),'rj':v3(body.data.vertices[j].co),
              'wi':w(i),'wj':w(j)} for r,d,i,j in lengths[:12]]
    report[action]={'frames':frames,'max_jump':jump,'extreme_edges':stretch}
(OUT/'diagnose_geometry.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
for action,r in report.items():
    print(action,'jump',[(x['delta_m'],x['rest'],x['weights']) for x in r['max_jump'][:3]],
          'stretch',[(x['ratio'],x['delta_m'],x['ri'],x['wi'],x['wj']) for x in r['extreme_edges'][:3]])
