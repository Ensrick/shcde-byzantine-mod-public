import json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).parent))
import review_common as c

src=Path('C:/CodexArtReviews/hoplite_shield_gold_r52/candidates')
approved=json.loads((c.ROOT/'art/hoplite/review/shield_gold_r52/candidate_manifest.json').read_text())
rows=[]
for pattern in c.artwork.POLICY['units']['Hoplite']['gold_patterns']:
    path=src/pattern/f'hoplite_{pattern}.blend'
    assert c.sha(path)==approved['patterns'][pattern]['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path))
    ob=bpy.data.objects['Byzantine_Left_Forearm_Shield']
    edits,audit=c.audit_apply('Hoplite',pattern,ob.data.materials)
    dest=c.OUT/'Hoplite/candidates'/pattern/f'hoplite_{pattern}.blend';dest.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    manifest=json.loads((path.parent/'manifest.json').read_text())
    manifest.update(candidate=str(dest),candidate_sha256=c.sha(dest),
                    appearance='yellow_white',status='source review candidate; not installed')
    (dest.parent/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    # Do not touch the source material's packed images or graph connections.
    c.artwork.restore(edits)
    assert c.sha(path)==approved['patterns'][pattern]['candidate_sha256']
    rows.append({'pattern':pattern,'source':str(path),'source_sha256':c.sha(path),
                 'candidate':str(dest),'candidate_sha256':c.sha(dest),'exact_restore':True,**audit})
    print('HOPLITE WHITE',pattern,flush=True)
c.write_receipt('Hoplite',rows)
