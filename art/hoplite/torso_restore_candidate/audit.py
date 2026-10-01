import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
"""Independently reopen the restored assembly and compare original torso source."""
from checks import *
m=json.loads((HERE/'manifest.json').read_text())
assert sha(bpy.data.filepath)==m['candidate_sha256']
assert sha(m['source'])==m['source_sha256'] and sha(m['restore_from'])==m['restore_from_sha256']
assert not any(o.name.startswith('Hoplite_Guard_') for o in bpy.data.objects)
assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
protected=[o for o in bpy.data.objects if o.name not in RESTORE]
assert beard_variant.protected_digest(protected)==m['protected_object_sha256']
report=original_matches(m['restore_from'])
assert report==m['restored']
for name,r in m['actions'].items():assert sha(r['candidate'])==r['candidate_sha256']
(HERE/'audit.json').write_bytes(json.dumps({'candidate_sha256':m['candidate_sha256'],'restored':report,'donor_objects_absent':True,'front_bib_absent':True,'all_other_objects_and_pose_exact_r4':True,'source_action_hashes_unchanged':True,'coverage':'Fresh reopened saved scene: original torso coordinates/topology/UVs/weights/material graphs/packed textures/modifier settings and visibility; R4 other-object/pose fingerprints. Equipped run/turnaround preview separate; no universal collision claim.'},indent=2).encode())
print('## Fresh restoration audit passed',flush=True)
