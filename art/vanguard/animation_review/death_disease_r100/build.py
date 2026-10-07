"""Create a separate blood-free copy; run verify.py after this script."""
import bpy, hashlib, json, os, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
kit=args[0] if args else 'sword'
assert kit in ('sword','javelin3')
name='death_melee_r98' if kit=='sword' else 'death_melee_r99'
m=json.loads((HERE.parent/name/'manifest.json').read_text())
a=json.loads((HERE.parent/name/'approval.json').read_text())
src=Path(m['scene'])
assert hashlib.sha256(src.read_bytes()).hexdigest()==m['sha256']==a['scene_sha256']
work=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))
out=work/'vanguard-disease-death-r100'/kit
out.mkdir(parents=True,exist_ok=True)
dest=out/'vanguard_disease_death_r100.blend'
assert not dest.exists(), 'Use a new output directory rather than overwrite a review scene.'
bpy.ops.wm.open_mainfile(filepath=str(src))
blood_name=m['blood'] if isinstance(m['blood'],str) else m['blood']['object']
if blood_name not in bpy.data.objects:
    # R99 stores a provenance description here, not an object identifier.
    inherited=json.loads((HERE.parent/'death_melee_r98/manifest.json').read_text())
    assert m['source_sha256']==inherited['sha256']
    blood_name=inherited['blood']['object']
assert [o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Vanguard_Death_Blood_')]==[blood_name]
blood=bpy.data.objects[blood_name]
assert blood.name=='Vanguard_Death_Blood_R98'
assert not any(f.data_path in ('hide_render','hide_viewport') for f in blood.animation_data.action.fcurves) if blood.animation_data and blood.animation_data.action else True
blood.hide_render=True;blood.hide_viewport=True;blood.hide_set(True)
bpy.context.scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
assert hashlib.sha256(src.read_bytes()).hexdigest()==m['sha256']
print('## R100 saved blood-free copy; independent verification still required',kit,str(dest),flush=True)
