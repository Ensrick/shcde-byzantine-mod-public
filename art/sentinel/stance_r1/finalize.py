"""Reassemble the candidate from the baked action library without recomputing IK."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hoplite_body_candidate'))
import common as c
import bpy
manifest=json.loads((HERE/'manifest.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));assert c.sha(c.CANDIDATE)==manifest['source_sha256']
assert c.action_digest()==manifest['source_actions_sha256']
with bpy.data.libraries.load(str(HERE/'carry_actions.blend'),link=False) as (src,dst):dst.actions=list(manifest['actions'].values())
for a in dst.actions:a.use_fake_user=True
candidate=HERE/'Sentinel_Carry_R1.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
manifest['candidate_sha256']=c.sha(candidate);(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2))
