"""Keep the actual force-driven onset; guide the late body into a low corpse pose."""
import json, hashlib, copy
from pathlib import Path
from mathutils import Matrix, Vector
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_disease_r5'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
raw_path=O/'body_physics.json';ref_path=R/'art/varangian/review/sword_disease_r4/body_physics.json'
raw=json.loads(raw_path.read_text(encoding='utf-8'));ref=json.loads(ref_path.read_text(encoding='utf-8'))
assert raw['force_pulse']['active_frames']==[2,6]
assert ref['source_sha256']==raw['source_sha256']
offset=Vector((0,raw['rows'][18]['matrices']['pelvis'][1][3]-ref['rows'][18]['matrices']['pelvis'][1][3],0))
rows=copy.deepcopy(raw['rows']);weights=[]
for row in rows:
    f=row['frame'];u=max(0,min(1,(f-18)/30));w=u*u*(3-2*u);weights.append({'frame':f,'finish_weight':w})
    for n,a in row['matrices'].items():
        if n=='sword' or w==0:continue
        la,qa,sa=Matrix(a).decompose();lb,qb,sb=Matrix(ref['rows'][f]['matrices'][n]).decompose()
        row['matrices'][n]=[list(x) for x in Matrix.LocRotScale(la.lerp(lb+offset,w),qa.slerp(qb,w),sa.lerp(sb,w))]
out={'rows':rows,'raw_body_physics_sha256':sha(raw_path),'r4_rest_path_sha256':sha(ref_path),'offset_world':list(offset),'blend_frames':[18,48],'weights':weights,'method':'Actual R5 force-driven body onset0..18; smooth artist-guided finish18..48 toward preserved unapproved R4 low-rest body path, translated to retain the new pelvis travel. Sword remains the actual force-pulse native solve. Final native bake preserves original bone lengths; no claim of one fully dynamic solve. R4 is a pose checkpoint, not a quality benchmark.'}
(O/'controlled_body_path.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('GUIDED_FINISH_PATH_READY',flush=True)
