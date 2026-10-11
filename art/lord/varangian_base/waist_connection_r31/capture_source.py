"""Freeze the exact full R30 source signature before narrow fitting."""
import bpy, hashlib, sys, json
from pathlib import Path

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0] = [str(repo/'art/lord/varangian_base/donor_arms_r30'),
               str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from stable_signature import signature
from evidence import write_evidence
source = Path(bpy.data.filepath); source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
assert source_sha == '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
write_evidence(out/'signature.json', signature())
(out/'receipt.json').write_text(json.dumps(dict(source=str(source), source_sha256=source_sha,
    signature_sha256=hashlib.sha256((out/'signature.json').read_bytes()).hexdigest(),
    status='EXACT NATIVE SOURCE CAPTURE; NO SAVE/MUTATION'), indent=2))
print('## R31 frozen full source signature', flush=True)
