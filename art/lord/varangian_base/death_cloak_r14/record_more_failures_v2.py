"""Retain failed48-step and small-margin cases without rewriting old receipts."""
from pathlib import Path
import hashlib,json
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
for case,name in [('soft_resolution_v1','REJECTED_SOFT_RESOLUTION_V1.json'),('head_margin_v1','REJECTED_HEAD_MARGIN_V1.json')]:
 folder=root/case;failure=json.loads((folder/'rejection.json').read_text())
 assert failure['state']=='REJECTED' and not (folder/'Lord_Death_Unified_R14.blend').exists()
 paths=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend','preview_160.npz','preview_180.npz'])]
 record=dict(case=case,state='REJECTED',failure=failure,authorApproved=False,fullCandidateSaved=False,
             artifacts={p.name:sha(p) for p in paths})
 (here/name).write_text(json.dumps(record,indent=2)+'\n')
failure_path=root/'head_margin_v1/guard_only_initial_shell.json';failure=json.loads(failure_path.read_text())
assert not failure['pass_initial_proxy_shell'] and failure['proxy_pairs']==20
record=dict(state='REJECTED_INPUT_BEFORE_SIMULATION',actual_proxy_pairs=20,source_case='head_margin_v1',
 initial_shell_receipt_sha256=sha(failure_path),corrected_initial_fit='rest_guard_fit_v5',
 corrected_fit_sha256=sha(root/'rest_guard_fit_v5/rest_fit.npz'),
 scope='Bad initial proxy fit preserved; separate corrected geometry passes reopened initial shell only. No complete fall claimed.')
(here/'REJECTED_GUARD_INITIAL_INPUT_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Recorded two rejected native trials and one rejected pre-simulation input.')
