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
checks=read(WORK/'saved_checks.json')
delivery=read(WORK/'delivery.json')
timing=read(WORK/'timing.json')
visual=read(WORK/'visual.json')
digest=manifest['candidate_sha256']
assert sha(CANDIDATE)==digest==checks['candidate_sha256']==delivery['candidate_sha256']==visual['candidate_sha256']
assert sha(SOURCE)==SOURCE_HASH and visual['inspected_images']==164
assert sha(WORK/'visual.json')==delivery['visual_sha256']
for video in delivery['videos'].values():
    assert sha(video['path'])==video['sha256']
assert timing['candidate_sha256']==digest
prior_review = TOOLS.parent/'danish_melee_held_recoil_r3/REVIEW_RECEIPT.json'
helpers=[p for p in TOOLS.iterdir() if p.is_file()]
receipt=TOOLS/'REVIEW_RECEIPT.json'
with receipt.open('x',encoding='utf-8') as file:
    json.dump(dict(state='PROPOSED_3D_REVIEW_PENDING',recorded_utc=datetime.now(timezone.utc).isoformat(),
                   source_author_report="The whole body is a bit too stiff, we need to go to ragdoll sooner and let the ragdoll do it's job",
                   manifest=manifest,delivery=delivery,visual=visual,
                   timing={key:value for key,value in timing.items() if key not in ('source','candidate')},
                   validation={key:checks[key] for key in ('sample_count','ground_samples','contact_samples',
                       'native_limits_unchanged','limb_lengths_unchanged','minimum_visible_ground_height_m',
                       'max_normalized_quarter_frame_step','corpse_body_hold_matrix_error')},
                   fit_and_check_hashes={name:sha(WORK/name) for name in ('manifest.json','saved_checks.json',
                       'simulate.log','fit.log','build.log','cloth.log','blood.log','verify.log')},
                   failed_trials={str(path.relative_to(WORK)):sha(path) for folder in WORK.glob('failed_*')
                                  for path in folder.iterdir() if path.is_file()},
                   prior_review={'path':prior_review.relative_to(ROOT).as_posix(),'sha256':sha(prior_review)},
                   helpers={p.name:sha(p) for p in helpers}),file,indent=2)
    file.write('\n')
helpers.append(receipt)

checklist='art/varangian/CHECKLIST_DANISH_AXE.md'
check=head(checklist)
old_death=row(check,'| 7 | Death C (melee) |')
new_death=('| 7 | Death C (melee) | B3 forward fall | [Early ragdoll R4](review_tools/danish_melee_early_ragdoll_r4/README.md) '
           'with the blood effect adapted to the new landing | Whole-body stiffness reported on R3 on 2026-12-09. '
           'R4 proposed for 3D review. | Review the ragdoll transition, fall and blood effects. | [ ] |')
old_next=row(check,'2. Melee death:')
new_next='2. Melee death: review the early ragdoll R4 and the blood effect on the new landing.'
items='PROJECT_WORK_ITEMS.json'
original=head(items)
lines=original.splitlines()
start=next(i for i,line in enumerate(lines) if '"id": "U-VAR-03"' in line)
old_evidence=next(line for line in lines[start:] if line.lstrip().startswith('"evidence":'))
data=json.loads(original)
item=next(c for p in data['deliverables'] for c in p['items'] if c['id']=='U-VAR-03')
item['evidence']+=(' December 9 author reported whole-body stiffness on Danish melee R3 and requested an earlier ragdoll. '
                  f"R4 switches to Bullet at frame {timing['candidate_dynamic_frame']} from {timing['source_dynamic_frame']}, then bakes the motion and solves the cloak anew. "
                  f'Scene {digest}. Full game and side clips verified. Author review pending. '
                  'See art/varangian/review_tools/danish_melee_early_ragdoll_r4/README.md.')
new_evidence=old_evidence[:len(old_evidence)-len(old_evidence.lstrip())]+'"evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
spec=importlib.util.spec_from_file_location('project_work_items',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)
issues='ISSUES.md'
new_issue=row(board.render(data).decode('utf-8'),'| U-VAR-03 -')
log='WORK_LOG.md'
claim=row(head(log),'2026-12-09 Sol CLAIM Danish melee early ragdoll R4:')
approval=('| 2026-12-09 | Danish melee early ragdoll R4 | R3 returned for whole-body stiffness. R4 proposed '
          '| Earlier Bullet transition and freshly simulated cloak '
          '| [Preview](review_tools/danish_melee_early_ragdoll_r4/README.md), [receipt](review_tools/danish_melee_early_ragdoll_r4/REVIEW_RECEIPT.json) '
          '| R4 author review pending |')
rows=[edit(checklist,old_death,new_death),edit(checklist,old_next,new_next),
      edit(items,old_evidence,new_evidence),edit(issues,row(head(issues),'| U-VAR-03 -'),new_issue),
      edit(log,claim,claim.replace(' CLAIM ',' RELEASED CLAIM ',1)),
      {'path':'art/varangian/APPROVALS.md','after':None,'text':approval}]
commit(ROOT,{'whole':[p.relative_to(ROOT).as_posix() for p in helpers],'rows':rows},
       'art(varangian): hand the melee fall to Bullet sooner\n\nAuthor: The whole body is a bit too stiff.\n\nAgent: Sol (ChatGPT Codex)\n')
assert row(board.render(board.load_and_check()).decode('utf-8'),'| U-VAR-03 -')==row((ROOT/issues).read_text(encoding='utf-8'),'| U-VAR-03 -')
