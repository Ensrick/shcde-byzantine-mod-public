"""Extend actual engine target checks to444 integer and324 half-frame poses."""
from pathlib import Path
base=Path(__file__).with_name('audit_evaluated_attachment_targets_v1.py');code=base.read_text()
old='for frame in [1,50,120,140,180,250,444]:';assert code.count(old)==1
code=code.replace(old,'for frame in sorted(list(range(1,445))+[120.5+i for i in range(324)]):')
old='bpy.context.scene.frame_set(frame);';assert code.count(old)==1
code=code.replace(old,'bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));')
old="error=np.linalg.norm(q[pins]-fixture['positions'][frame-1],axis=1)";assert code.count(old)==1
code=code.replace(old,"index=int(frame)-1;alpha=frame-int(frame);wanted=fixture['positions'][index] if alpha==0 else fixture['positions'][index]*(1-alpha)+fixture['positions'][index+1]*alpha\n error=np.linalg.norm(q[pins]-wanted,axis=1)")
code=code.replace('at7 poses. No complete444/649 coverage','at444 integer and324 half-frame poses. Actual evaluated input768-pose coverage')
code=code.replace("'evaluated_attachment_targets.json'","'evaluated_attachment_targets_full.json'")
exec(compile(code,str(base),'exec'),globals())
