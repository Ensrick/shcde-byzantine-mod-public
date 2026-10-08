"""Read-only exact action difference, including orphan data users."""
import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from propagate import actions,O,R
rows=json.loads((O/'inputs.json').read_text());row=next(x for x in rows if x['id']=='riding')
bpy.ops.wm.open_mainfile(filepath=str(R/row['source']));old=actions();users={a.name:[a.users,a.use_fake_user] for a in bpy.data.actions}
bpy.ops.wm.open_mainfile(filepath=str(O/'_work/Border_Rider_riding_Saddle_Fit_R136D.blend'));new=actions()
out={'missing':{k:users[k] for k in old if k not in new},'changed':[k for k in old if k in new and old[k]!=new[k]],'added':[k for k in new if k not in old]}
(O/'action_diagnostic.json').write_text(json.dumps(out,indent=2)+'\n');print('## action diagnostic',out,flush=True)
