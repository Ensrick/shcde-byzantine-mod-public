"""Freeze fresh plans after the retained import/absent-preview-Ground failures."""
import argparse,hashlib,json,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--dig-plan',type=Path,required=True)
ap.add_argument('--triangle-plan',type=Path,required=True);ap.add_argument('--dig-out',type=Path,required=True)
ap.add_argument('--triangle-out',type=Path,required=True);a=ap.parse_args()
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
for src,out,triangle in [(a.dig_plan,a.dig_out,False),(a.triangle_plan,a.triangle_out,True)]:
 p=json.loads(src.read_text());old=Path(p['output']);out.mkdir(parents=True,exist_ok=False);(out/'logs').mkdir()
 for rel,digest in p['script_hashes'].items():
  if rel not in ['art/vanguard/game_ready_r138/render_triangle.py','art/vanguard/game_ready_r138/resume_triangle.py']:
   assert sha(R/rel)==digest,('Unrelated provider changed',rel)
 p.update(output=str(out.resolve()),sourceCommit=commit,priorPlanSha256=sha(src),priorOutput=str(old),promotionReady=False)
 for name in ['render_dig_optional.py','resume_dig.py']+(['render_triangle.py','resume_triangle.py'] if triangle else []):
  rel='art/vanguard/game_ready_r138/'+name;p['script_hashes'][rel]=sha(R/rel)
 if triangle:p['dig_output']=str(a.dig_out.resolve())
 (out/'plan.json').write_text(json.dumps(p,indent=2)+'\n')
 coverage=json.loads((old/'coverage_equivalence.json').read_text());assert coverage['passed']
 coverage['priorPlanSha256']=sha(src);coverage['scope']='Recipes preserved; explicit module discovery and optional absent preview Ground only. Rendered/native audits still required.'
 (out/'coverage_equivalence.json').write_text(json.dumps(coverage,indent=2)+'\n')
 print('Prepared fresh frozen plan',out,'NO INSTALL')
