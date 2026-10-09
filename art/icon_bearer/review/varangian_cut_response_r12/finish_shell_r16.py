"""Retain R15 native positions; place its 2mm drawing thickness outward."""
import bpy,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r15/icon_bearer_varangian_cut_response_r15_LOCAL.blend')
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_response_r16')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE)=='ef95858b088b1bc9d9cdcbb7e8f9f270dca4675eaacee3e2ec851782c71fc987'
assert not OUT.exists();OUT.mkdir()
rep=json.loads((SOURCE.parent/'receipt.json').read_text());body=json.loads((SOURCE.parent/'body_receipt.json').read_text())
FINAL=OUT/(OUT.name+'_LOCAL.blend');INPUT=OUT/(OUT.name+'_INPUT.blend')
shutil.copy2(SOURCE,INPUT)
cache=OUT/('blendcache_'+FINAL.stem);shutil.copytree(SOURCE.parent/('blendcache_'+SOURCE.stem),cache)
bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
changes=[]
for name in (rep['native_cloths'][0]['object'],rep['native_cloths'][0]['solver']):
    o=bpy.data.objects[name];solid=[m for m in o.modifiers if m.type=='SOLIDIFY'];assert len(solid)==1;solid=solid[0]
    assert abs(solid.thickness-.002)<1e-8 and solid.offset==0
    # Cloth precedes Solidify in the solver stack; this draws the cloth's
    # thickness outward without changing any native collision surface or key.
    if name==rep['native_cloths'][0]['solver']:assert list(o.modifiers).index(next(m for m in o.modifiers if m.type=='CLOTH'))<list(o.modifiers).index(solid)
    solid.offset=1;changes.append({'object':name,'thickness':solid.thickness,'old_offset':0,'offset':1})
checkpoint=SOURCE.parent/body['body_file'];assert sha(checkpoint)==body['body_sha256']
body.update(revision='16',body_file=OUT.name+'_BODY_ONLY.blend')
shutil.copy2(checkpoint,OUT/body['body_file'])
rep.update(candidate_file=FINAL.name,source_complete_cloth_sha256=sha(SOURCE),draw_shell_correction={'method':'Existing2mm Solidify shell outward from the native cloth contact surface, instead of centered. Original native cache positions, thickness, rest, body, pins and force/timing inputs unchanged.','changes':changes,'diagnosis':'draw_shell_diagnosis.json'},limits=['Original R11 body/cape clock and R15 native simulation retained verbatim, source body checkpoint unchanged.','Rendered shell placement corrects inward drawing-thickness crossings; not filtered/projected native vertices or forced return.','Full saved contact, cache/material/attachment and production-material visual review remain required. No export/install or author approval.'])
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True)
rep['candidate_sha256']=sha(FINAL)
for name,data in (('body_receipt.json',body),('receipt.json',rep)):
    (OUT/name).write_text(json.dumps(data,indent=2)+'\n');(HERE/name).write_bytes((OUT/name).read_bytes())
(OUT/'executed_shell_recipe.py').write_text(Path(__file__).read_text())
print('## R16 outward shell; native unchanged',rep['candidate_sha256'],flush=True)
