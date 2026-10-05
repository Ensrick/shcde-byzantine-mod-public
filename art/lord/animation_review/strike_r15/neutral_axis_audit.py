"""Read-only anatomical marker audit; does not install new joint limits.

Compare the source A-pose's index-to-little-finger knuckle row with a forward
thumb-side reference projected onto the forearm's transverse plane. This is an
artist calibration aid, not a clinical range or a certified neutral pose.
"""
from pathlib import Path
import json,numpy as np,math
root=Path(__file__).resolve().parent;data=json.loads((root/'targets_shoulder.json').read_text());out={}
for s,c in data['frames'][0]['arms'].items():
 setup=c['setup'];rest={n:np.array(M) for n,M in setup['original_rest'].items()};pose={n:np.array(M) for n,M in setup['neutral_matrices'].items()}
 handrest=rest['hand_'+s];index=rest['index_01_'+s][:3,3];little=rest['pinky_01_'+s][:3,3]
 radial_local=np.linalg.inv(handrest[:3,:3])@(index-little);radial=pose['hand_'+s][:3,:3]@radial_local
 F=pose['hand_'+s][:3,3]-pose['lowerarm_'+s][:3,3];F/=np.linalg.norm(F)
 radial-=F*(F@radial);radial/=np.linalg.norm(radial);forward=np.array([0,-1,0.]);forward-=F*(F@forward);forward/=np.linalg.norm(forward)
 offset=math.degrees(math.atan2(F@np.cross(radial,forward),radial@forward))
 out[s]={'source_forearm_axis':F.tolist(),'source_knuckle_radial_projected':radial.tolist(),'forward_thumb_reference_projected':forward.tolist(),'provisional_neutral_roll_deg':offset,'scope':'source marker comparison; no range/profile change installed'}
(root/'neutral_axis_audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
