"""Commit the R19 verdict/selected exporter without sweeping shared work."""
import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):
    return subprocess.run(['git',*args],cwd=ROOT,check=True,capture_output=True).stdout
current = json.loads((HERE/'CURRENT.json').read_text())
profile = json.loads((ROOT/'art/icon_bearer/cut_playback.json').read_text())
checks = json.loads((HERE/'selection_checks.json').read_text())
assert current['state'] == profile['state'] == 'TIMING_APPROVED'
assert current['approval'] == profile['approval']
assert checks['state'] == 'PASS_SELECTED_SOURCE_CLOCK' and checks['profile_sha256'] == sha(ROOT/'art/icon_bearer/cut_playback.json')
assert sha(current['candidate_file']) == checks['candidate_scene_sha256'] == current['candidate_sha256']
assert not current['exported'] and not current['installed'] and not profile['release_ready']
assert not current['promotion_allowed']
assert sha(HERE/'media/media_receipt.json') == current['media_receipt_sha256']
whole = ['art/icon_bearer/cut_playback.json',
         'runtime/preview/tools/icon_bearer_cut_timing.py',
         'runtime/preview/tools/unit_icon_bearer_attacks.py'] + [
    (HERE/n).relative_to(ROOT).as_posix() for n in
    ('CURRENT.json','USE_APPROVED_R19.md','check_selection.py','selection_checks.json','record_approval.py')]
board = json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'))
item = next(i for p in board['deliverables'] for i in p['items'] if i['id']=='U-ICO-04')
old = item['evidence']
note = (' 2026-10-08 R19 timing APPROVED: author "Good, that\'s good! Use that", '
        'review commit5dcc4ac002f63d366943dd0c269281dad6f137a8. '
        'Selected R17 source and80% whole-clip clock in art/icon_bearer/cut_playback.json; '
        'read-only attack exporter consumes the actual piecewise native clock for64 active cut phases '
        'and records1.531250-second intended runtime timing. Source/body/materials/grips/cache unchanged. '
        'Actual exporter selection/64 times/512 slots and provenance verified; thrust and136 cheer times '
        'unchanged,7 invalid clocks/phases rejected. Historical proposal/media receipts retained. '
        'Original cloak-return guard RED/open, no waiver inferred. Atlas export, matching native '
        'cadence and installation remain pending; U-ICO-04 stays QA.')
assert note not in old
issue = next(l.decode() for l in git('show','HEAD:ISSUES.md').splitlines() if l.startswith(b'| U-ICO-04 -'))
assert issue.count(old) == 1
check_text = git('show','HEAD:art/icon_bearer/ANIMATION_CHECKLIST.json').decode()
decoder = json.JSONDecoder()
hits = []
for i,c in enumerate(check_text):
    if c != '{':
        continue
    try:
        value,end = decoder.raw_decode(check_text[i:])
    except json.JSONDecodeError:
        continue
    if isinstance(value,dict) and value.get('id') == 'attack_cut':
        hits.append((i,end,value))
assert len(hits) == 1
i,end,cut = hits[0]
raw_cut = check_text[i:i+end]
historical = {k:v for k,v in cut.items() if k not in ('id','label','slots','pending_revision')}
new_cut = dict(cut)
new_cut.update(action=profile['action'],candidate_sha256=current['candidate_sha256'],
               scene=current['candidate_file'],review='review/varangian_cut_timing_r19',
               author_words=current['approval']['author_words'],
               approval_scope='Displayed R19 cut motion/timing selected at80%; native cloak-return guard remains RED/open',
               playback_profile='art/icon_bearer/cut_playback.json',historical_approval=historical)
new_cut['pending_revision'] = {'state':'pending_export_and_native_integration','timing_approved':True,
    'case':current['case'],'rate':0.8,'cloth_return':'RED/open; no waiver inferred',
    'exported':False,'installed':False}
new_raw = json.dumps(new_cut,indent=1,ensure_ascii=False).replace('\n','\n  ')
approval = git('show','HEAD:art/icon_bearer/APPROVALS.md').decode()
anchor = next(l for l in approval.splitlines() if l.startswith('| Attack 2: horizontal cut |'))
row = ('| Attack 2: selected Varangian cut, R17 source / R19 playback | 3D-APPROVED timing 2026-10-08 | '
       'Review5dcc4ac0, scene e455d2df,80% speed (1.531250s) | '
       'review/varangian_cut_timing_r19/CURRENT.json; cut_playback.json; author: "Good, that\'s good! Use that" | '
       'Native cloak-return guard RED/open; atlas/native cadence/install pending. No waiver inferred. |')
md = git('show','HEAD:art/icon_bearer/ANIMATION_CHECKLIST.md').decode()
md_old = next(l for l in md.splitlines() if l.startswith('| Attack 2: horizontal cut |'))
md_new = ('| Attack 2: horizontal cut | private cut512-1023 | Author-approved R19 timing; cloth-return gate open | '
          'R17 source / R19 at80%; [selected clock](cut_playback.json), [verdict](review/varangian_cut_timing_r19/CURRENT.json) | '
          '"Good, that\'s good! Use that"; next export/native cadence/install pending |')
claim = ('| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Icon Bearer R19 timing approval~~ | '
         'art/icon_bearer/cut_playback.json, runtime/preview/tools/unit_icon_bearer_attacks.py, '
         'runtime/preview/tools/icon_bearer_cut_timing.py, R19 approval files and own ledger rows | '
         'TIMING APPROVED: author says "Good, that\'s good! Use that". Selected80% R19 clock and unchanged '
         'R17 source in read-only exporter;64 times/512 slot tuples/provenance verified, thrust and136 cheer '
         'times unchanged,7 invalid-clock/phase refusals. Original cloak-return guard and atlas/native '
         'cadence/install remain open; no game writes. |')
rows = [
    {'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(old,ensure_ascii=False),json.dumps(old+note,ensure_ascii=False)]]},
    {'path':'ISSUES.md','text':'','replace':[[issue,issue.replace(old,old+note)]]},
    {'path':'art/icon_bearer/ANIMATION_CHECKLIST.json','text':'','replace':[[raw_cut,new_raw]]},
    {'path':'art/icon_bearer/ANIMATION_CHECKLIST.md','text':'','replace':[[md_old,md_new]]},
    {'path':'art/icon_bearer/APPROVALS.md','text':'','replace':[[anchor,anchor+'\n'+row]]},
    {'path':'WORK_LOG.md','text':claim,'after':'# Work log: who is editing what right now'}]
for version in ('HEAD',':','work'):
    for r in rows:
        data = (ROOT/r['path']).read_bytes() if version=='work' else git('show',(':'+r['path'] if version==':' else 'HEAD:'+r['path']))
        for a,b in r.get('replace',[]):
            assert data.count(a.encode()) == 1,(version,r['path'])
helper = ROOT/'tools/git/rowcommit.py'
assert sha(helper) == '908e0895b9af1b080b92892e8cac168aa75f8881c5e579ff15acb0bd0ec3f921'
if '--dry-run' in sys.argv:
    print('Verified8 owned files and6 owned ledger edits; source/media preserved')
    sys.exit(0)
out = Path(current['candidate_file']).parent
token = uuid.uuid4().hex
spec = out/('approval-spec-'+token+'.json');msg = out/('approval-message-'+token+'.txt')
spec.write_text(json.dumps({'whole':whole,'rows':rows},indent=2),encoding='utf-8')
msg.write_text('art(icon-bearer): select the approved swing timing\n\n'
              'R19 at5dcc4ac002f63d366943dd0c269281dad6f137a8. Author: "Good, that\'s good! Use that". '
              'Select unchanged R17 scene and80% playback (1.531250s); actual read-only cut exporter '
              'samples all64 phases through the piecewise native clock and records intended runtime time. '
              'Actual exporter selection/64 times/512 slots/provenance checked; thrust and136 cheer '
              'times unchanged,7 invalid clocks/phases rejected. Preserve historical media/proposal '
              'receipts and earlier source approval. No scene edits/bake, atlas export, native cadence '
              'or game installation. Original cloak-return guard remains RED/open; no waiver inferred.\n\n'
              'Agent: Sol (ChatGPT Codex)\n',encoding='utf-8')
wp = ROOT/'WORK_LOG.md';lines = wp.read_bytes().splitlines(keepends=True)
matches = [i for i,l in enumerate(lines) if b'Icon Bearer R19 timing approval' in l]
assert len(matches)==1
i=matches[0];newline=b'\r\n' if lines[i].endswith(b'\r\n') else b'\n'
lines[i]=claim.encode()+newline;wp.write_bytes(b''.join(lines))
sys.argv=[str(helper),str(ROOT),str(spec),str(msg)]
ns={'__name__':'__main__','__file__':str(helper)}
exec(compile(helper.read_text(),str(helper),'exec'),ns)
print('APPROVAL_COMMIT='+ns['commit'].strip())
