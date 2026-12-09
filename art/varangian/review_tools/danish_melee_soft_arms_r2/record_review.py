"""Pin the reviewed revision and update only its owned approval and work rows."""
from datetime import datetime,timezone
import importlib.util
import subprocess
import sys

from common import *

sys.path.insert(0,str(TOOLS.parent/'axe_overhead_r1'))
from safe_rows import commit


def head(path):
    return subprocess.check_output(['git','-C',str(ROOT),'show','HEAD:'+path]).decode('utf-8')


def row(content,prefix):
    matches=[line for line in content.splitlines() if line.startswith(prefix)]
    assert len(matches)==1,prefix
    return matches[0]


def edit(path,old,new):
    return {'path':path,'text':'','replace':[[old,new]]}


manifest=read(WORK/'manifest.json')
checks=read(WORK/'checks.json')
delivery=read(WORK/'delivery.json')
visual=read(WORK/'visual.json')
digest=manifest['candidate_sha256']
assert sha(CANDIDATE)==digest==checks['candidate_sha256']==delivery['candidate_sha256']==visual['candidate_sha256']
assert sha(SOURCE)==SOURCE_HASH and visual['inspected_images']==164
assert sha(WORK/'visual.json')==delivery['visual_sha256']
for video in delivery['videos'].values():
    assert sha(video['path'])==video['sha256']
helpers=[p for p in TOOLS.iterdir() if p.is_file()]
receipt=TOOLS/'REVIEW_RECEIPT.json'
with receipt.open('x',encoding='utf-8') as file:
    json.dump(dict(state='PROPOSED_3D_REVIEW_PENDING',recorded_utc=datetime.now(timezone.utc).isoformat(),
                   source_author_report='His arms are too stiff',manifest=manifest,delivery=delivery,visual=visual,
                   fit_and_check_hashes={name:sha(WORK/name) for name in ('manifest.json','checks.json','fit.log','verify.log')},
                   failed_trials={str(path.relative_to(WORK)):sha(path) for folder in WORK.glob('failed_*')
                                  for path in folder.iterdir() if path.is_file()},
                   prior_review=read(ROOT/'_work/varangian/danish_melee_blood_r1_review_20261209/refresh_receipt.json'),
                   helpers={p.name:sha(p) for p in helpers}),file,indent=2)
    file.write('\n')
helpers.append(receipt)

checklist='art/varangian/CHECKLIST_DANISH_AXE.md'
check=head(checklist)
old_death=row(check,'| 7 | Death C (melee) |')
new_death=('| 7 | Death C (melee) | B3 forward fall | [Relaxed arms R2](review_tools/danish_melee_soft_arms_r2/README.md) '
           'on approved forward fall R4 with the R1 blood effect | R1 blood preview returned for arm stiffness on 2026-12-09. '
           'R2 proposed for 3D review. | Review the arm motion and blood effects. Settle the melee source before production. | [ ] |')
old_next=row(check,'2. Melee death: blood version R1')
new_next='2. Melee death: review the relaxed-arm R2 with the original blood effect. The approved R4 disease source remains available.'
old_summary=row(check,'motion decisions: all 9')
new_summary='motion decisions: R3 climb is approved. The melee arm correction and blood effect await review.'
items='PROJECT_WORK_ITEMS.json'
original=head(items)
lines=original.splitlines()
start=next(i for i,line in enumerate(lines) if '"id": "U-VAR-03"' in line)
old_evidence=next(line for line in lines[start:] if line.lstrip().startswith('"evidence":'))
data=json.loads(original)
item=next(c for p in data['deliverables'] for c in p['items'] if c['id']=='U-VAR-03')
item['evidence']+=(' December 9 author reported "His arms are too stiff" on the Danish melee blood R1. '
                  'R2 relaxes the arms after release and returns to the original floor contacts. '
                  f'Scene {digest}. Full game and side clips verified. Author review pending. '
                  'See art/varangian/review_tools/danish_melee_soft_arms_r2/README.md.')
new_evidence=old_evidence[:len(old_evidence)-len(old_evidence.lstrip())]+'"evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
spec=importlib.util.spec_from_file_location('project_work_items',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
issues='ISSUES.md'
new_issue=row(board.render(data).decode('utf-8'),'| U-VAR-03 -')
log='WORK_LOG.md'
claim=row(head(log),'2026-12-09 Sol CLAIM Danish melee fall arm relaxation R2:')
approval=('| 2026-12-09 | Danish melee blood R1 and relaxed arms R2 | R1 revision requested: "His arms are too stiff". R2 proposed '
          '| Asymmetric elbow bend and wrist follow-through after release on the approved fall '
          '| [Preview](review_tools/danish_melee_soft_arms_r2/README.md), [receipt](review_tools/danish_melee_soft_arms_r2/REVIEW_RECEIPT.json) '
          '| R2 author review pending |')
rows=[edit(checklist,old_death,new_death),edit(checklist,old_next,new_next),edit(checklist,old_summary,new_summary),
      edit(items,old_evidence,new_evidence),edit(issues,row(head(issues),'| U-VAR-03 -'),new_issue),
      edit(log,claim,claim.replace(' CLAIM ',' RELEASED CLAIM ',1)),
      {'path':'art/varangian/APPROVALS.md','after':None,'text':approval}]
commit(ROOT,{'whole':[p.relative_to(ROOT).as_posix() for p in helpers],'rows':rows},
       'art(varangian): relax both arms in the greataxe fall\n\nAuthor: His arms are too stiff.\n\nAgent: Sol (ChatGPT Codex)\n')
assert row(board.render(board.load_and_check()).decode('utf-8'),'| U-VAR-03 -')==row((ROOT/issues).read_text(encoding='utf-8'),'| U-VAR-03 -')
