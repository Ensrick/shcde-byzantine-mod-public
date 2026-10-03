"""Real saved-scene renders, using unchanged R6 production camera/light helpers."""
import sys,json,bpy,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parents[3]/'art/cataphract/candidates/saddle_fit_r6')]
import common as c
helper=c.R/'art/cataphract/candidates/saddle_fit_r6/render.py'
module=importlib.util.spec_from_file_location('saddle_r6_render_helper',helper)
base=importlib.util.module_from_spec(module);module.loader.exec_module(base)
rec=json.loads((c.OUT/'manifest.json').read_text());spec=rec['contract']
assert c.sha(c.R/rec['scene'])==rec['sha256'] and c.sha(c.R/spec['source'])==spec['source_sha256']
base.OUT=c.OUT;base.frames=c.OUT/'frames';base.frames.mkdir(exist_ok=True)
base.views=[];base.cameras={};base.horse_names.add(c.HIND)
bpy.ops.wm.open_mainfile(filepath=str(c.R/spec['source']))
base.draw('before_horse_side',1)
base.draw('before_side_close',1,close=True)
bpy.ops.wm.open_mainfile(filepath=str(c.R/rec['scene']))
base.draw('after_horse_side',1)
base.draw('after_side_close',1,close=True)
base.draw('after_horse_front',3)
base.draw('after_horse_back',7)
base.draw('after_full_threequarter',2,horse_only=False)
assert c.sha(c.R/rec['scene'])==rec['sha256'] and c.sha(c.R/spec['source'])==spec['source_sha256']
(c.OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':rec['sha256'],
 'render':'Cycles 8 samples, production hoplite-b lighting; matched R6 before/R7 after cameras',
 'views':base.views},indent=2))
print('## rear trim review renders complete',flush=True)
