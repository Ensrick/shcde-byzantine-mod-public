import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
checks=H/'out/saved_aj_pose_checks.json';c=json.loads(checks.read_bytes());assert c['passed'],c['failures']
value={'schema':'hoplite_r43_static_diagnostic/1','status':'UNAPPROVED_REFERENCE_POSE_GRASP_AND_COSTUME_CONTACTS_OPEN',
       'motion_scope':'checkpoint','fps':60,'duration':0,'phase_times':{'start':0},
       'static_validation_receipt':{'path':checks.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(checks.read_bytes()).hexdigest()},
       'limitations':['Finger/tool surface fit open','RIGHT costume intersections remain open','No animation or promotion']}
(H/'static_review_aj.json').write_text(json.dumps(value,indent=2)+'\n')
print('AJ saved native pose checks pass; no grasp/equipped acceptance inferred.')
