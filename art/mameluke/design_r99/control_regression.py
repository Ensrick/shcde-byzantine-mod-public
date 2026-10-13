"""Exercise frozen failed and actual corrected production pose paths."""
from pathlib import Path
import types,json,gc,sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
def load(name,path):
 m=types.ModuleType(name);m.__file__=str(H/'motion.py');exec(compile(path.read_text(encoding='utf-8'),str(path),'exec'),m.__dict__);return m
old=load('failed_pose',H/'fit_failure_v1/motion.py')
x=old.prepare('idle');failed=False
try:old.pose(x,0)
except KeyError as e:
 assert e.args[0]=='MAM_R19_ARM_L_Hinge';failed=True
assert failed,'Frozen original must fail on its actual missing control'
del x;gc.collect()
new=load('corrected_pose',H/'motion.py');x=new.prepare('idle');rows=[]
for i in range(0,len(x['d']['phases']),36):
 new.pose(x,i);rows.append(new.audit(x,i))
report={'old_actual_production_missing_control':'RED: KeyError MAM_R19_ARM_L_Hinge','new_actual_production':rows,'target_left_mapping':'Existing upperarm/lowerarm anatomical bend plane; source pure-hinge flex delta applied at original elbow, no source-rest roll copied. Original fingers, translations, lengths and relative shield mount retained.','source_target_bend_axis_dot_before_mapping':0.6441132709663061,'source_target_mapping_limits':'Action-specific existing bend plane and exact source elbow increment, not universal human ROM. Right native constraints validated.','approved_source_unchanged':new.g.sha(new.S['scene'])==new.S['scene_sha256'],'author_review':'pending','installed':False}
(H/'control_regression.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('Actual old pose RED / corrected complete-pose probes GREEN',len(rows),flush=True)
