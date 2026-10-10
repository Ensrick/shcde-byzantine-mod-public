"""Prepare13 triangular gear action recipes without copying old render banks."""
import argparse,hashlib,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
base=json.loads(Path('C:/CodexArtWork/vanguard-game-r135/plan.json').read_text())
dig=json.loads(Path('C:/CodexArtWork/vanguard-game-r137-dig/plan.json').read_text())
assert base['patterns']==dig['patterns'] and len(base['groups'])==12 and len(dig['groups'])==1
for p in (base,dig):
 for rel,digest in p['script_hashes'].items():assert sha(R/rel)==digest
 for g in p['groups']:assert sha(g['scene'])==g['sha256']
review=json.loads((H/'evidence/triangle_all_paints_checked.json').read_text());assert review['complete'] and review['actualViews']==27
audit=json.loads(Path('C:/CodexArtWork/vanguard-triangle-r138-actor_smoke/frames/chevrons_white/alert_javelin/frames.json').read_text())
assert audit['shield_shape']=='triangular' and len(audit['frames'])==8
assert all(x['team_on_shadow_only']==0 and x['shadow_only_pixels']>0 for x in audit['frames'])
assert json.loads(Path('C:/CodexArtWork/vanguard-triangle-r138-actor_smoke/frames/chevrons_white/alert_javelin/clipping.json').read_text())==[]
a.out.mkdir(exist_ok=False,parents=True);(a.out/'logs').mkdir()
paths=[H/'render_triangle.py',H/'triangle_patterns.py',H/'boundary.py',H/'resume_triangle.py',H.parent/'game_ready_r137/triangle.py']
plan={**base,'output':str(a.out),'groups':dig['groups']+base['groups'],
 'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 'script_hashes':{**base['script_hashes'],**dig['script_hashes'],**{str(p.relative_to(R)).replace('\\','/'):sha(p) for p in paths}},
 'shield_shape':'triangular','promotionReady':False,
 'scope':'Actual13 same-source action recipes for9 triangular paints; no rendered/full-action or installed acceptance inferred.'}
(a.out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
(a.out/'coverage_equivalence.json').write_text(json.dumps({
 'passed':True,'scope':'RECIPE ONLY: same12 original-source action groups plus exact120 native dig slots. Not rendered shape/motion acceptance.',
 'originalGroupsUnchanged':plan['groups'][1:]==base['groups'],'digGroupUnchanged':plan['groups'][0]==dig['groups'][0],
 'expectedBanks':117,'gearActualViews':27,'actorFirstPoseFacings':8,
 'sourcePlanSHA256':{'base':sha('C:/CodexArtWork/vanguard-game-r135/plan.json'),'dig':sha('C:/CodexArtWork/vanguard-game-r137-dig/plan.json')}},indent=2)+'\n')
print('Prepared117 triangular action/paint recipes; actual native-facing gate required before exports.')
