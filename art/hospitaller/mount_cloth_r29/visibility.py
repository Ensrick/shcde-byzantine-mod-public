"""Resolve copied review garments and reject duplicate visible cloth layers."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--receipt',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads(a.receipt.read_text())
assert receipt['candidate_sha256']==sha(a.scene)
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s=bpy.context.scene
bank=json.loads(s['r12_bank'])
roles=('shoulder mantle','back cape')
selected={r:bpy.data.objects[bank['copies']['Hospitaller R11 | '+r]] for r in roles}


def candidates(role):
    count=2850 if role=='shoulder mantle' else 10530
    return [o for o in s.objects if o.type=='MESH' and len(o.data.vertices)==count
            and role in o.name and not o.name.startswith('R29 collider | ')]


def check():
    actual={r:[o.name for o in candidates(r) if not o.hide_render] for r in roles}
    return all(actual[r]==[selected[r].name] for r in roles),actual


before_pass,before=check()
original_visibility={o.name:o.hide_render for o in s.objects}
changed=[]
for role in roles:
    for o in candidates(role):
        desired=o!=selected[role]
        if o.hide_render!=desired:
            changed.append(o.name)
            o.hide_render=desired
after_pass,after=check()
assert after_pass
probe=next(o for o in candidates('shoulder mantle') if o!=selected['shoulder mantle'])
probe.hide_render=False
injected_pass,injected=check()
probe.hide_render=True
assert not injected_pass
assert check()[0]
assert all(o.hide_render==original_visibility[o.name] for o in s.objects if o.name not in changed)
s['r29_visible_garments']=json.dumps(after)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
candidate=a.out/'crusader_mount_cloth_r29.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt.update(unfiltered_candidate_sha256=sha(a.scene),candidate=candidate.name,
               candidate_sha256=sha(candidate),visibility_correction=dict(hidden_obsolete_garments=changed,
                   before=before,after=after,regression=[before_pass,after_pass,injected_pass]))
(a.out/'build.json').write_text(json.dumps(receipt,indent=2))
(a.out/'visibility.json').write_text(json.dumps(dict(source_sha256=sha(a.scene),candidate_sha256=sha(candidate),
    before=before,after=after,injected=injected,regression=[before_pass,after_pass,injected_pass],
    hidden=changed,limitations=['Visible-layer identity only, not physics or contact quality']),indent=2))
print('VISIBLE_GARMENTS',json.dumps(receipt['visibility_correction']),flush=True)
