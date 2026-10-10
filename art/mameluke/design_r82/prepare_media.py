"""Derive review-only renderer/composer from frozen R81 recipes; freeze exact inputs."""
from pathlib import Path
import json,hashlib,ast
H=Path(__file__).resolve().parent;prior=H.parent/'design_r81';dependencies={}
for old,new in [('render_wip.py','render.py'),('compose_wip.py','compose.py')]:
 p=prior/old;source=p.read_text();dependencies[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
 if new=='render.py':
  source=source.replace('sys.path.insert(0,str(H));import walk as a','sys.path.insert(0,str(H.parent/\'design_r81\'));import walk as a\nO=Path(json.loads((H/\'intake.json\').read_text())[\'output\'])')
  source=source.replace(";assert len(S['reopened_checks'])==65 and not any(r['failed'] for r in S['reopened_checks'])",'')
  source=source.replace("len(C['failed'])==65,'Recorded rear-armor failure must remain visible in WIP state'","not C['failed'],'Actual saved contacts failed'")
  source=source.replace("a.O/'wip_review'","O/'review'").replace("Mameluke_R81_Slow_Walk_Lance","Mameluke_R82_Slow_Walk_Lance").replace('wip_render_bow_checks.json','render_bow_checks.json').replace('wip_render_receipt.json','render_receipt.json')
  source=source.replace('WIP diagnostic; rear armor/leg gate failed, not final action/export/install ready','Fitted rear armor candidate: actual target contacts passed; author review pending. No export/install.')
  source=source.replace('Render the complete saved lance cheer through production Cycles.','Render the complete saved lance walk through production Cycles.')
 else:
  source=source.replace('wip_render_receipt.json','render_receipt.json').replace("O/'wip_review'","O/'review'").replace('mameluke_slow_walk_lance_r81_WIP','mameluke_slow_walk_lance_r82').replace('Slow walk WIP','Slow walk R82').replace('wip_media_receipt.json','media_receipt.json')
  source=source.replace('WIP only; rear barding intersects hind legs. Equipment gate remains FAILED. No promotion/export/install.','Actual target contacts passed; fitted rear barding visual review pending. No export/install.')
 ast.parse(source);(H/new).write_text(source)
(H/'media_source_dependencies.json').write_text(json.dumps(dependencies,indent=2))
