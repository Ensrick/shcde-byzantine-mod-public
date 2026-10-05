"""Record skin fingerprints of the repaired padded sleeves in the dig-branch scene (read-only).

The R17 guard accepts these two meshes only if they match this record; all other skins still
match the frozen R13 profile. Usage: blender -b out/r16_sleeve_join.blend --python freeze_dig_prints.py
"""
import bpy, json, sys, hashlib
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'actions' / 'dig_safety_r10'))
from fingerprints import skin_fingerprints

rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
names = ['Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R']
for n in names:
    assert bpy.data.objects[n].get('hoplite_sleeve_join'), 'Sleeve join not applied: ' + n
prints = skin_fingerprints([bpy.data.objects[n] for n in names], rig)
src = Path(bpy.data.filepath)
out = H / 'dig_branch_fingerprints.json'
assert not out.exists(), 'Refusing to overwrite frozen fingerprints'
out.write_text(json.dumps({'scene': str(src.relative_to(H.parent.parent.parent.parent)).replace('\\', '/'),
                           'scene_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
                           'skin_fingerprints': prints,
                           'scope': 'Dig-branch padded sleeves after sleeve_join_r1 (3 loops to t=0.58 under tunic)'}, indent=1) + '\n')
print('FROZEN', hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
