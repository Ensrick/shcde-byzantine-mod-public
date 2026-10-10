"""Read-only installed failure capture, source pin and scoped work claim."""
import datetime, hashlib, json, shutil, subprocess
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
OUT = Path('C:/Users/danjo/source/repos/_codex_review_outputs/sentinel_dig_belt_axe_r81')
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
OUT.mkdir(parents=True, exist_ok=True)
assert not (OUT/'baseline.json').exists(), 'Preserve the original failure capture'
at = datetime.datetime.now().astimezone().isoformat()
baseline = OUT/'baseline'; baseline.mkdir()
installed = GAME/'BepInEx/plugins/ByzantineUnits'
paths = [installed/'ByzantineUnits.dll', installed/'info.json']
paths += list((installed/'units/Sentinel/body_archer').glob('*'))
paths += list((GAME/'BepInEx/config').glob('*'))
log = GAME/'BepInEx/LogOutput.log'
if log.exists(): paths.append(log)
rows = []
for p in paths:
    if not p.is_file(): continue
    rel = p.relative_to(GAME)
    before = sha(p); target = baseline/rel
    # Non-dig atlas pages are pinned in place; preserve affected pages 25/26.
    copy = not p.name.startswith('page') or p.name in ('page25.png','page25_m.png','page26.png','page26_m.png')
    if copy:
        target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, target)
    rows.append({'path':rel.as_posix(), 'before':before, 'captured':sha(target) if copy else None, 'after':sha(p)})
source = ROOT/'art/sentinel/review/dig_back_shield_r79/out/Sentinel_Dig_Back_Shield_R79.blend'
assert sha(source) == '94a5c20741a5f866f7115bef9cf1cdfcef5f4896b458c8439ccb811a0aceca1f'
case = {'request':"I just realized the axe isn't moving with him. It's not attached during this animation.",
        'source':source.relative_to(ROOT).as_posix(), 'source_sha256':sha(source),
        'source_reason':'R79 approved equipped dig, rendered into installed R80; retain body/shield approval separately from failed axe attachment.',
        'allowed':['Rigid belt-axe attachment transform/animation only'],
        'protected':['All meshes/UVs/materials/weights','65-bone body motion and fingers','Shovel and dirt','Quiver and fitted shield','Bow/string hidden','All other actions and runtime files'],
        'state':'OPEN_INVESTIGATION','author_approved':False,'installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2)+'\n')
record = {'at':at,'source_commit':subprocess.check_output(['git','log','-1','--format=%H','--',case['source']],cwd=ROOT,text=True).strip(),
          'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'installed_version':json.loads((installed/'info.json').read_bytes()),'files':rows,
          'collection_changed':[r['path'] for r in rows if r['before'] != r['after'] or r['captured'] is not None and r['captured'] != r['before']],
          'log_session_boundary':'No game restarted; log copied read-only. Live session boundaries not independently established.'}
(OUT/'baseline.json').write_text(json.dumps(record,indent=2)+'\n')
public = {k:v for k,v in record.items() if k!='files'}
public['files']=[r for r in rows if '/body_archer/' in r['path'] or r['path'].endswith(('ByzantineUnits.dll','info.json','LogOutput.log'))]
(H/'baseline_receipt.json').write_text(json.dumps(public,indent=2)+'\n')
spec={'whole':[str(p.relative_to(ROOT)).replace('\\','/') for p in (H/'capture.py',H/'case.json',H/'baseline_receipt.json')],
      'rows':[{'path':'WORK_LOG.md','after':None,'text':'2026-10-10 Sol CLAIM U-SEN-03 / Sentinel dig belt axe R81: author reports axe detached during installed R80 digging. Own only art/sentinel/review/dig_belt_axe_r81 and Sentinel dig evidence rows. Freeze current installed art/DLL/config/log read-only; reproduce evaluated belt-relative attachment RED, correct axe mount only, preserve R79 body/shield/tools, then full motion preview before sprite export. No game launch or install.'}]}
(OUT/'claim_spec.json').write_text(json.dumps(spec));(OUT/'claim_message.txt').write_text('Open Sentinel R81 belt axe attachment investigation\n')
subprocess.run(['C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe','tools/git/rowcommit.py','.',str(OUT/'claim_spec.json'),str(OUT/'claim_message.txt')],cwd=ROOT,check=True)
print('R81_CAPTURE',len(rows),'changed',record['collection_changed'],'version',record['installed_version'])
