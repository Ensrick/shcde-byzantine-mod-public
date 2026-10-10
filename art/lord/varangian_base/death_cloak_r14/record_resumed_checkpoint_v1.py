"""Freeze scoped rejected-trial receipts and recheck protected source hashes."""
from pathlib import Path
import hashlib,json
here=Path(__file__).parent
root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for case,name in [('shoulder_only_v1','REJECTED_SHOULDER_ONLY_V1.json'),
                  ('resolution_v1','STOPPED_RESOLUTION_V1.json'),
                  ('fitted_rest_native_v1','REJECTED_FITTED_REST_NATIVE_V1.json'),
                  ('soft_goals_v1','REJECTED_SOFT_GOALS_V1.json')]:
 folder=root/case;rejection=json.loads((folder/'rejection.json').read_text())
 files=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend'] or p.name=='preview_140.npz')]
 record=dict(case=case,state=rejection['state'],reason=rejection['reason'],authorApproved=False,
             fullCandidateSaved=(folder/'Lord_Death_Unified_R14.blend').exists(),
             artifacts={p.name:sha(p) for p in files})
 assert not record['fullCandidateSaved']
 (here/name).write_text(json.dumps(record,indent=2)+'\n')
sources=[('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend','f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'),
 ('C:/CodexArtBackups/lord-varangian/idle_cloak_r13/sewn_v2/Lord_Rest_Idle_Soft_R13.blend','68d0168cf961e3589bb89bfb4911657a09ef0040ee08aa9165a61ab851e9bbd4'),
 ('D:/CodexArtBackups/lord-varangian/cloth_repair_r11/sewn_v3/Lord_Right_Diagonal_Seam_R11.blend','45cdd4437288d5b2bf4f7d46d889dadbc04450a1780f5f587a7b7d5cc5468fca')]
for path,expected in sources:assert sha(path)==expected,path
(root/'resumed_protected_sources.json').write_text(json.dumps(dict(all_original_hashes_unchanged=True,sources=[dict(path=p,sha256=h) for p,h in sources]),indent=2))
print('Retained four failed/incomplete trials; all three approved source hashes unchanged.')
