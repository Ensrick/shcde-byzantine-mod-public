"""Retain unused donor materials lost by the first disposable native save."""
import argparse
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
build=json.loads(a.source.with_name('build.json').read_text())
assert sha(a.source)==build['candidate_sha256']
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
missing=[n for n in build['source_asset_hashes']['materials'] if n not in bpy.data.materials]
assert missing==['M_Joints.001','M_Main.001'] or set(missing)=={'M_Joints.001','M_Main.001'},missing
with bpy.data.libraries.load(build['rejected_source'],link=False) as (source,target):
    assert all(n in source.materials for n in missing)
    target.materials=missing.copy()
for material in bpy.data.materials:
    material.use_fake_user=True
actual=compact_assets()
assert all(actual[k].get(n)==v for k,bank in build['source_asset_hashes'].items() for n,v in bank.items())
path=a.out/'inspection_precloth.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
build.update(candidate=str(path),candidate_sha256=sha(path),save_preservation=dict(failed_candidate_sha256=sha(a.source),restored_unused_source_materials=missing))
dump(a.out/'build.json',build)
print('R21 SOURCE MATERIALS RETAINED',sha(path),flush=True)
