"""Isolated test of Euler branch restriction; not a changed production profile.

Retains the positive elbow hinge, wrist and actual-skin contact residuals.
The shoulder Euler box is replaced only in this disposable scene. Physical
upper-arm/elbow measurements remain in the fit; numerical completion is not
visual approval or evidence for a production joint limit.
"""
from pathlib import Path
p=Path(__file__).with_name('exact_skin_endpoint.py')
code=p.read_text()
code=code.replace("for s,module in modules.items():controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)","""for s,module in modules.items():
 controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)
 pb=rig.pose.bones[target['arms'][s]['setup']['names']['Shoulder']]
 c=pb.constraints[module.ROT]
 for axis in 'xyz':setattr(c,'min_'+axis,-math.pi);setattr(c,'max_'+axis,math.pi)
""")
code=code.replace('[-90,-120,-120,10-neutral','[-180,-180,-180,10-neutral').replace('[150,120,120,140-neutral','[180,180,180,140-neutral')
code=code.replace("120*(np.array(mid)-goal_mid)","600*(np.array(mid)-goal_mid)")
code=code.replace("range(65)","range(90)")
code=code.replace("exact_skin_endpoint_report.json","shoulder_branch_report.json").replace("Lord_R15_Exact_Skin_Endpoint_ONLY.blend","Lord_R15_Shoulder_Branch_Endpoint_ONLY.blend")
code=code.replace("Lord_R15_Exact_Skin_Endpoint_ONLY'","Lord_R15_Shoulder_Branch_Endpoint_ONLY'")
code=code.replace("'author_review':'pending'","'author_review':'pending','experiment':'shoulder Euler branch diagnosis only; unapproved profile'")
exec(compile(code,str(p),'exec'))
