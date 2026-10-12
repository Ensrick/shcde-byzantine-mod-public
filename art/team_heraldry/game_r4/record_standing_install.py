"""Record a completed guarded install and prepare only owned ledger rows.

This writes repository evidence, never game files. The original installer
receipt remains immutable; its portable copy records the original byte hash.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,required=True)
p.add_argument('--receipt',type=Path,required=True)
p.add_argument('--build-folder',default='committed_build_v4')
a=p.parse_args()
assert Path(a.build_folder).name==a.build_folder
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
build=json.loads((a.out/'standing'/a.build_folder/'build_receipt.json').read_bytes())
receipt=json.loads(a.receipt.read_bytes())
readback=json.loads((a.out/'standing/post_install_readback.json').read_bytes())
assert build['passed'] and receipt['abicheckAfterExit']==0 and readback['passed']
commit=build['sourceCommit']
assert len(receipt['newFiles'])==345
assert all(f['sourceCommit']==commit for f in receipt['newFiles'])
assert readback['sourceCommit']==commit and readback['originalAssetsVerified']==751
rollback=a.out/'standing/rollback_dry_run_v4.log'
assert 'DRY RUN: exact rollback preconditions pass for 345 files' in rollback.read_text(encoding='utf-8')
dest=HERE/'standing_test'
dest.mkdir(exist_ok=True)
receipt.pop('game')
receipt.update({'sourceCommit':commit,'originalReceiptSha256':sha(a.receipt),
    'sanitization':'Only the machine-specific game root was removed; original local receipt retained.',
    'scope':'Author-selected standing/idle color test; full action bake pending',
    'originalAssetsUnchanged':751,'rollbackDryRun':{'passed':True,'files':345,'logSha256':sha(rollback)},
    'artStandardAccepted':False,'sentinelDeathSymptomFixed':False})
def save(name,data):
    (dest/name).write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
save('install_receipt.json',receipt)
save('post_install_readback.json',readback)
save('build_receipt.json',build)
save('dependency_receipt.json',json.loads((a.out/'dependencies_standing_install.json').read_bytes()))
save('core_dependency_receipt.json',json.loads((a.out/'core_dependencies_standing_v4.json').read_text(encoding='utf-8-sig')))
authorization=HERE/'AUTHOR_TEST_AUTHORIZATION.json'
auth=json.loads(authorization.read_bytes())
auth.update({'installed':True,'installedScope':'standing/idle test only; all-action bake pending',
    'installedSourceCommit':commit,'installedReceipt':'standing_test/install_receipt.json'})
authorization.write_text(json.dumps(auth,indent=1)+'\n',encoding='utf-8')
board=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes())
rows=[]
wanted={'U-HOP-12','U-SEN-11','U-VAN-15','U-ICO-12','U-SEN-12'}
colour_tail=(' 2026-10-12 standing/idle test INSTALLED from '+commit[:12]+
    ': Preview0.1.10, Units0.1.69, IconController0.1.8 and heraldry helper0.1.0. '
    'art/team_heraldry/game_r4/standing_test/install_receipt.json and post_install_readback.json: '
    '345 owned files read back,751 original assets unchanged,4605 other plugin/config files preserved; '
    'whole native ABI PASS29 assemblies/8 pre-existing warnings, rollback dry-run PASS345. '
    '304 exact hash/load-folder/carrier/idle bindings disambiguate intentionally shared Vanguard PNGs. '
    'Committed production checks:2057 standing,30 paired,19 palette,6 matte; actual compiled Sentinel '
    'selector7000 cases and Fire startup118 cases pass at their stated simulated boundaries. '
    'All current idle appearances/8 facings/both Vanguard shapes covered; idles hold the first approved '
    'pose for color review. Other actions retain installed art. No game launch or live verdict. '
    'Full paired action bake, author color verdict and standard adoption remain OPEN.')
for parent in board['deliverables']:
    for item in parent['items']:
        if item['id'] not in wanted:continue
        old='\n'.join('        '+s for s in json.dumps(item,ensure_ascii=False,indent=2).splitlines())
        if item['id']=='U-SEN-12':
            item['evidence']+=(' 2026-10-12 final-assignment observer INSTALLED in Units0.1.69 from '+commit[:12]+
                ' with the standing-color test; art/team_heraldry/game_r4/standing_test/install_receipt.json. '
                '7000 compiled candidate selector cases pass, whole native ABI PASS29/8 existing warnings. '
                'Death art/motion unchanged. No causal reproduction or correction of the live missing-arrow/blood '
                'symptom is claimed; log marker sentinel-death-r4, author live output remains OPEN.')
        else:item['evidence']+=colour_tail
        assert item['status']=='open',item['id']
        new='\n'.join('        '+s for s in json.dumps(item,ensure_ascii=False,indent=2).splitlines())
        rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old,new]]})
sp=importlib.util.spec_from_file_location('delivery',ROOT/'tools/project_work_items.py')
delivery=importlib.util.module_from_spec(sp)
sp.loader.exec_module(delivery)
rendered=delivery.render(board).decode().splitlines()
issues=(ROOT/'ISSUES.md').read_text(encoding='utf-8').splitlines()
for identifier in sorted(wanted):
    old=next(line for line in issues if line.startswith('| '+identifier+' -'))
    new=next(line for line in rendered if line.startswith('| '+identifier+' -'))
    rows.append({'path':'ISSUES.md','text':'','replace':[[old,new]]})
claim='- 2026-10-11 Sol, team-heraldry R4 standing/idle first: author selects bounded standing color test. Own art/team_heraldry/game_r4 standing scripts, runtime/team-heraldry helper/graft/tests, associated four color work-item rows and guarded provider installation; preserve all original art/action banks and other owners.'
result=('- 2026-10-12 Sol, team-heraldry R4 standing/idle first INSTALLED from '+commit[:12]+
    ': Preview0.1.10/Units0.1.69/IconController0.1.8/helper0.1.0. '+
    'art/team_heraldry/game_r4/standing_test/install_receipt.json records345 files,751 original assets unchanged,4605 protected plugin/config files; '+
    receipt['abicheckAfter']+' Exact rollback dry-run PASS345. '+
    'Standing2057/paired30/palette19/matte6, actual compiled Sentinel selector7000 and Fire startup118 checks pass. '+
    '304 loader-folder-bound routes; no new native hooks/writes. Sentinel death observer installed, symptom OPEN. '+
    'No game launch/live verdict; full action bake and standard adoption remain OPEN.')
rows.append({'path':'WORK_LOG.md','text':result,'after':None,'replace':[[claim,'~~'+claim+'~~']]})
for path,heading,entry in [
    ('runtime/units/CHANGELOG.md','# Changelog: Byzantine units (runtime/units)',
     '## 0.1.69 standing color test (2026-10-12)\n\n- Install exact installed0.1.68 managed art callbacks for the author-selected R3 standing/idle test from '+commit[:12]+'. Preserve the Fire planner, Vanguard gait, all other compiled gameplay/audio and all original art. Add bounded Sentinel arrow-death final-assignment observations. Whole native ABI PASS29/8 pre-existing warnings; author color verdict and death diagnosis pending.'),
    ('runtime/icon-bearer/CHANGELOG.md','# Byzantine Icon Bearer controller',
     '## 0.1.8 standing color test (2026-10-12)\n\n- Install managed art callbacks from actual0.1.7, source '+commit[:12]+'; retain current95% size adapter across standing/white refreshes. Private attacks, Cheer, gameplay and original art preserved. Whole native ABI PASS29/8 pre-existing warnings; author standing-color verdict pending.')]:
    # Historical prep omitted these headings: its row text began with a blank
    # line, which rowcommit treated as already present. Use an exact owned
    # heading replacement, preserving every existing changelog entry.
    rows.append({'path':path,'text':'','replace':[[heading,heading+'\n\n'+entry]]})
preview=ROOT/'runtime/preview/CHANGELOG.md'
text=preview.read_text(encoding='utf-8').replace('- Prepare managed callbacks','- Install managed callbacks').replace('Exact Hoplite PNG/name/idle-slot bindings','Exact Hoplite PNG/load-folder/name/idle-slot bindings').replace('Installation/live verdict pending.','Installed from '+commit[:12]+'; whole native ABI PASS29/8 pre-existing warnings, author color verdict pending.')
preview.write_text(text,encoding='utf-8')
whole=['art/UNIT_COLOR_STANDARD.md','art/team_heraldry/game_r4/README.md',
    'art/team_heraldry/game_r4/AUTHOR_TEST_AUTHORIZATION.json',
    'art/team_heraldry/game_r4/record_standing_install.py',
    'art/team_heraldry/game_r4/sentinel_death/README.md',
    'runtime/team-heraldry/CHANGELOG.md','runtime/preview/CHANGELOG.md']
whole+=['art/team_heraldry/game_r4/standing_test/'+name for name in
    ('README.md','install_receipt.json','post_install_readback.json','build_receipt.json','dependency_receipt.json','core_dependency_receipt.json')]
(a.out/'standing_install_record_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=1)+'\n',encoding='utf-8')
(a.out/'standing_install_record_message.txt').write_text(
    'record(heraldry): document the installed standing color test\n\n'+
    'Source '+commit[:12]+':345 owned files,751 original assets unchanged,4605\n'+
    'protected plugin/config files. Whole native ABI PASS29/8 existing warnings;\n'+
    'rollback dry-run PASS345. Four color items and Sentinel death remain OPEN\n'+
    'pending author live output; full paired action bake separately pending.\n\n'+
    'Agent: Sol (ChatGPT Codex)\n',encoding='utf-8')
print('Prepared',len(whole),'owned files and',len(rows),'owned ledger edits')
