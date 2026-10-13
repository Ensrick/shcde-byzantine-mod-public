"""Prepare a distinct short physical probe; never edit the rejected recipe."""
from pathlib import Path
import json, hashlib

own=Path(__file__).resolve().parent
base=own.parent/'walk_cloak_r37'
src=base/'build_native_uniform.py'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(src)=='bbe1db7f4c82cd44397ca56c88ae2bb93d26de38d2d5ee2a646aeb177adcdd96'
out=own/'cape_probe';out.mkdir(exist_ok=False)
text=src.read_text()
edits=[
 ('OWN=Path(__file__).resolve().parent; REPO=OWN.parents[3]','OWN=Path(__file__).resolve().parent; REPO=OWN.parents[4]; BASE=OWN.parent.parent/"walk_cloak_r37"'),
 ("str(OWN/'uniform_input_v1')","str(BASE/'uniform_input_v1')"),
 ("(OWN/'UNIFORM_NATIVE_DEPENDENCIES.json')","(BASE/'UNIFORM_NATIVE_DEPENDENCIES.json')"),
 ('cs.bending_damping=.1','cs.bending_damping=.02'),
 ('cloth.point_cache.frame_end=960','cloth.point_cache.frame_end=240'),
 ('s.frame_end=960','s.frame_end=240'),
 ("'maximum_native_steps':961","'maximum_native_steps':241"),
 ('for f in range(961):','for f in range(241):')
]
for old,new in edits:
    assert text.count(old)==1,old
    text=text.replace(old,new)
cut=text.index('# Reopen protected actor;')
text=text[:cut]+"\n(out/'PROBE_COMPLETE.json').write_text(json.dumps({'status':'DIAGNOSTIC ONLY; no saved candidate or promotion','actual_samples':len(raw),'selected':selected,'bending_damping':.02,'source_sha256':SOURCE_SHA,'native_samples_sha256':sha(out/'native_samples.npz')},indent=2))\nprint('R38 short probe complete',len(raw),flush=True)\n"
text=text.replace("'change_from_R36':", "'historical_change_from_R36':")
text=text.replace("'tuning_limit':'Combined uniform-area", "'diagnostic_change_from_R37':'Only bending damping0.1 to0.02;241 native samples; no saved candidate or weight acceptance',\n       'tuning_limit':'Combined uniform-area")
dst=out/'build_probe.py';dst.write_text(text)
manifest={'source':str(src),'source_sha256':sha(src),'recipe':str(dst),'recipe_sha256':sha(dst),'changes':edits,'scope':'Original241 native steps/cloth only. Diagnostic; no native scene save or accepted result.'}
(out/'FREEZE.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest))
