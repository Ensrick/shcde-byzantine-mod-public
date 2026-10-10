"""Own only R20 files and exact Lord board/checklist/log rows."""
import json,copy,importlib.util,sys
from pathlib import Path
owned=Path(__file__).resolve().parent;repo=owned.parents[3];out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('board',repo/'tools/project_work_items.py');board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
data=json.loads((repo/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));before=copy.deepcopy(data)
adds={'U-LORD-01':' R19 model FAILED author3D review2026-10-10: His biceps are missing. Inherited visibility masks reproduced missing921 original upper-arm faces. R20 PROPOSED restores original arms/padded sleeves with original skinning and existing padded team shader;121-time old RED/new coverage GREEN, all body/actions/grip/cape/other surfaces preserved. Complete two-angle garment-motion review and close-ups in Downloads/Lord_Upperarms_R20; evidence art/lord/varangian_base/upper_arm_r20/PROPOSED_REVIEW.json and README.md. Author verdict and propagation to other actions pending; no sprites/install.',
'U-LORD-03':' R19 author upper-arm report rejects current walk appearance, not evidence of altered body/cape. Separate rejection art/lord/varangian_base/walk_cloak_r19/REJECTED_REVIEW.json; failed bytes retained. R20 restores hidden original arms while preserving exact R19 cloth through121 samples and zero restored-arm/padding cape crossings. Model/walk preview author verdict pending; all-action cloth/export/install still open.'}
replacements=[]
for parent in data['deliverables']:
 for item in parent['items']:
  if item['id'] in adds:
   old=item['evidence'];item['evidence']=old+adds[item['id']];replacements.append([json.dumps(old,ensure_ascii=False),json.dumps(item['evidence'],ensure_ascii=False)])
def row(rendered,key):return next(s for s in rendered.decode('utf-8').splitlines() if s.startswith('| '+key+' - '))
issue=[[row(board.render(before),key),row(board.render(data),key)] for key in adds]
check=(repo/'art/lord/varangian_base/CHECKLIST.md').read_text(encoding='utf-8');old=next(s for s in check.splitlines() if s.startswith('| 2 | Armed walk |'));new=old[:-1].rstrip()+'; R19 appearance failed author upper-arm review. [R20 upper-arm restoration](upper_arm_r20/PROPOSED_REVIEW.json) proposed, original body/grip/cape retained; author model verdict pending |'
claim=next(s for s in (repo/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if s.startswith('- Sol 2026-10-10 CLAIM: Lord upper-arm R20 investigation,'))
finished='- Sol 2026-10-10 Lord R20 upper-arm PROPOSED: reproduced inherited masks removing all921 selected biceps faces; restored original geometry/skinning and padded team surface. Old baseline0/921 vs new921/921 at121 poses; restored padding283/523 vs523/523; all original body/actions/raw topology/UV/deform weights/grip/cape protected, new cape contacts0. Complete two-angle31-frame15fps garment review and close-ups inspected in Downloads/Lord_Upperarms_R20. Native60fps action untouched; author verdict/other-action propagation pending. Exact failed R19 bytes/rejection retained. Scoped receipts/gates/process lesson in art/lord/varangian_base/upper_arm_r20. No sprites/install/runtime/game/desktop.'
whole=[str(p.relative_to(repo)).replace('\\','/') for p in sorted(owned.iterdir()) if p.is_file()]+['art/lord/varangian_base/walk_cloak_r19/REJECTED_REVIEW.json']
rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=replacements),dict(path='ISSUES.md',text='',replace=issue),dict(path='art/lord/varangian_base/CHECKLIST.md',text='',replace=[[old,new]]),dict(path='WORK_LOG.md',after=None,text=claim),dict(path='WORK_LOG.md',after=None,text=finished)]
(out/'spec.json').write_text(json.dumps(dict(whole=whole,rows=rows),indent=2));(out/'message.txt').write_text('Restore missing Lord upper-arm coverage without changing approved motion\n\nPreserve failed R19 review; recover original padded sleeves and upper arms from inherited masks. Check actual donor face visibility throughout the unchanged walk and archive reviewed two-angle model evidence. No sprites or installation.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared R20 files and own Lord rows only.')
