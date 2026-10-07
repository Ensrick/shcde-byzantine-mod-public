"""Package the additive mesh and correct the review receipt; no shape edits."""
import bpy,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r56')
ob=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
bpy.data.libraries.write(str(O/'Saddle_Coverage_Underlap_R56.blend'),{ob},fake_user=True)
audit=json.loads((H/'coverage_audit.json').read_text())
audit.pop('offset_m',None);audit['radial_offset_m']=.032
audit['check_sampling']='32 native integer samples and 32 linearly interpolated cached half-phases, evaluated 4 mm Solidify shell. Not continuous motion or other actions.'
audit['fit']='Regular angular/longitudinal band in the original Torso2 frame; outward ray onto actual cached horse surface, plus fixed 32 mm radial clearance. Only the additive panel is fitted.'
audit['scene_scope']='Frozen native 3D review assembly, not a production rig or game asset. Gallop cache and recipes retained for reconstruction.'
(H/'coverage_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
baseline=json.loads((H.parent/'CURRENT_BARDING.json').read_text())
checks=[]
for r in baseline['sources_verified']:
    p=Path(r['path']);actual=hashlib.sha256(p.read_bytes()).hexdigest()
    checks.append({'path':str(p),'expected':r['sha256'],'actual':actual,'unchanged':actual==r['sha256']})
assert all(r['unchanged'] for r in checks),'Protected source changed'
(H/'source_preservation.json').write_text(json.dumps({'checks':checks,'all_unchanged':True},indent=2),encoding='utf-8')
print('## R56 separate native underlap exported; all',len(checks),'protected source hashes unchanged',flush=True)
