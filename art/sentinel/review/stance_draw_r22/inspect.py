"""Read-only anatomical baseline measurements for stance planning."""
import json,sys,importlib.util
from pathlib import Path
sp=importlib.util.spec_from_file_location('r22_inspect_common',Path(__file__).parent/'common.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
from mathutils import Vector
sen=c.setup();fs=c.source_frames(sen)
result={'source_sha256':c.shot.sha(c.SOURCE),'H':c.shot.plain(sen.H),'frames':[]}
for f in fs:
    p=f['pose'];r={'phase':f['phase'],'points':{n:list(p.head(n)) for n in ('pelvis','spine_01','spine_03','Head','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r','upperarm_l','upperarm_r','hand_l','hand_r')},'chest_front':list(sen.chest_front(p)), 'nock':list(f['nock']),'bow_grip':list(f['bow'].translation)}
    result['frames'].append(r)
c.write('baseline_landmarks.json',result)
for p in (1,9,21):print('## LANDMARKS',json.dumps(result['frames'][p-1]),flush=True)
