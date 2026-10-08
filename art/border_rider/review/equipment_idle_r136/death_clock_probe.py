import bpy,sys,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
rec=json.loads((O/'death_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/rec['source']));sc=bpy.context.scene
case=next(o for o in bpy.data.objects if 'Curved_Leather_Bow_Case' in o.name and not o.hide_render);tack=bpy.data.objects['BR_R89_Display_BR_Tack'];rows=[]
for f in (91,92,100,101,150,235,235.5,236):
 sc.frame_set(int(f),subframe=f-int(f));rows.append(dict(frame=f,case_clock=case.data.shape_keys.eval_time if case.data.shape_keys else None,tack_clock=tack.data.shape_keys.eval_time,case_matrix=[list(x) for x in case.matrix_world]))
data=dict(case=dict(name=case.name,keys=len(case.data.shape_keys.key_blocks) if case.data.shape_keys else 0,matrix=[list(x) for x in case.matrix_world]),tack=dict(keys=len(tack.data.shape_keys.key_blocks)),samples=rows)
(O/'death_clock_probe.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data),flush=True)
