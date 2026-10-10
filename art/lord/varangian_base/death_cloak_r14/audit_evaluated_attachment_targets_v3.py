"""Actual768-time target gate with precise scope and bounded console output."""
from pathlib import Path
base=Path(__file__).with_name('audit_evaluated_attachment_targets_v1.py');code=base.read_text()
edits=[('for frame in [1,50,120,140,180,250,444]:','for frame in sorted(list(range(1,445))+[120.5+i for i in range(324)]):'),
 ('bpy.context.scene.frame_set(frame);','bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));'),
 ("error=np.linalg.norm(q[pins]-fixture['positions'][frame-1],axis=1)","index=int(frame)-1;alpha=frame-int(frame);wanted=fixture['positions'][index] if alpha==0 else fixture['positions'][index]*(1-alpha)+fixture['positions'][index+1]*alpha\n error=np.linalg.norm(q[pins]-wanted,axis=1)"),
 ('at7 poses. No complete444/649 coverage or physical attachment claim.','at768 times:444 integer and324 review half-frames. Evaluated input motion only; no physical attachment, body preservation or visual acceptance claim.'),
 ("'evaluated_attachment_targets.json'","'evaluated_attachment_targets_full_v3.json'"),
 ("print('## Actual evaluated target checks',json.dumps(record),flush=True)","print('## Actual evaluated target768 poses; max error',max(r['maximum_evaluated_target_error_m'] for r in rows),flush=True)")]
for old,new in edits:
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(base),'exec'),globals())
