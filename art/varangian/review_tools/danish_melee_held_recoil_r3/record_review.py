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
opening=read(WORK/'opening_sheet.json')
visual=read(WORK/'visual.json')
digest=manifest['candidate_sha256']
assert sha(CANDIDATE)==digest==checks['candidate_sha256']==delivery['candidate_sha256']==visual['candidate_sha256']
assert sha(SOURCE)==SOURCE_HASH and visual['inspected_images']==164
assert sha(WORK/'visual.json')==delivery['visual_sha256']
for video in delivery['videos'].values():
    assert sha(video['path'])==video['sha256']
assert opening['candidate_sha256']==digest and sha(opening['path'])==opening['sha256']
prior_review = TOOLS.parent/'danish_melee_soft_arms_r2/REVIEW_RECEIPT.json'
helpers=[p for p in TOOLS.iterdir() if p.is_file()]
receipt=TOOLS/'REVIEW_RECEIPT.json'
with receipt.open('x',encoding='utf-8') as file:
    json.dump(dict(state='PROPOSED_3D_REVIEW_PENDING',recorded_utc=datetime.now(timezone.utc).isoformat(),
                   source_author_report='His arms still look stiff at the start. Can you loosen them up while he’s still holding the axe? Maybe animated him loosening his grip or acting like he took a hit',
                   manifest=manifest,delivery=delivery,opening_sheet=opening,visual=visual,
                   validation=dict(pose_samples=checks['pose_samples'], contact_samples=checks['contact_samples'],
                                   protected_max_error=checks['protected_max_error'], joined_max_error=checks['joined_max_error'],
                                   grip_max_error=checks['grip_max_error'], contacts=checks['contacts']),
                   fit_and_check_hashes={name:sha(WORK/name) for name in ('manifest.json','checks.json','fit.log','verify.log')},
                   failed_trials={str(path.relative_to(WORK)):sha(path) for folder in WORK.glob('failed_*')
                                  for path in folder.iterdir() if path.is_file()},
                   prior_review={'path':prior_review.relative_to(ROOT).as_posix(),'sha256':sha(prior_review)},
                   helpers={p.name:sha(p) for p in helpers}),file,indent=2)
    file.write('\n')
helpers.append(receipt)

checklist='art/varangian/CHECKLIST_DANISH_AXE.md'
check=head(checklist)
old_death=row(check,'| 7 | Death C (melee) |')
new_death=('| 7 | Death C (melee) | B3 forward fall | [Held-axe recoil R3](review_tools/danish_melee_held_recoil_r3/README.md) '
           'with R2 arm follow-through and the R1 blood effect | Opening arm stiffness reported on R2 on 2026-12-09. '
           'R3 proposed for 3D review. | Review the opening recoil, fall and blood effects. | [ ] |')
old_next=row(check,'2. Melee death:')
new_next='2. Melee death: review the held-axe recoil R3 with the R2 follow-through and R1 blood effect.'
items='PROJECT_WORK_ITEMS.json'
original=head(items)
lines=original.splitlines()
start=next(i for i,line in enumerate(lines) if '"id": "U-VAR-03"' in line)
old_evidence=next(line for line in lines[start:] if line.lstrip().startswith('"evidence":'))
data=json.loads(original)
item=next(c for p in data['deliverables'] for c in p['items'] if c['id']=='U-VAR-03')
item['evidence']+=(' December 9 author reported that the arms still look stiff at the start of the Danish melee fall. '
                  'R3 dips and rolls the held axe through the hit reaction before rejoining R2 for release and landing. '
                  f'Scene {digest}. Full game and side clips verified. Author review pending. '
                  'See art/varangian/review_tools/danish_melee_held_recoil_r3/README.md.')
new_evidence=old_evidence[:len(old_evidence)-len(old_evidence.lstrip())]+'"evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
spec=importlib.util.spec_from_file_location('project_work_items',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
issues='ISSUES.md'
new_issue=row(board.render(data).decode('utf-8'),'| U-VAR-03 -')
log='WORK_LOG.md'
claim=row(head(log),'2026-12-09 Sol CLAIM Danish melee R3 held-axe recoil:')
approval=('| 2026-12-09 | Danish melee held-axe recoil R3 | R2 opening arm stiffness reported. R3 proposed '
          '| Two-handed impact recoil and axe dip before release, with the R2 fall and follow-through '
          '| [Preview](review_tools/danish_melee_held_recoil_r3/README.md), [receipt](review_tools/danish_melee_held_recoil_r3/REVIEW_RECEIPT.json) '
          '| R3 author review pending |')
rows=[edit(checklist,old_death,new_death),edit(checklist,old_next,new_next),
      edit(items,old_evidence,new_evidence),edit(issues,row(head(issues),'| U-VAR-03 -'),new_issue),
      edit(log,claim,claim.replace(' CLAIM ',' RELEASED CLAIM ',1)),
      {'path':'art/varangian/APPROVALS.md','after':None,'text':approval}]
commit(ROOT,{'whole':[p.relative_to(ROOT).as_posix() for p in helpers],'rows':rows},
       'art(varangian): add recoil before greataxe release\n\nAuthor: His arms still look stiff at the start.\n\nAgent: Sol (ChatGPT Codex)\n')
assert row(board.render(board.load_and_check()).decode('utf-8'),'| U-VAR-03 -')==row((ROOT/issues).read_text(encoding='utf-8'),'| U-VAR-03 -')
