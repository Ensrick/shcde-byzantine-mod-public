"""Prepare a row-owned commit for the standing-first candidate (no game write)."""
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];OUT=Path('D:/CodexArtWork/team-heraldry-game-r4')
receipt=json.loads((OUT/'standing/package/asset_receipt.json').read_bytes())
assert receipt['pages']==111 and receipt['sourceFrames']==1408
dest=HERE/'standing_test';dest.mkdir(exist_ok=True)
(dest/'asset_receipt.json').write_text(json.dumps(receipt,indent=1)+'\n')
whole=['art/team_heraldry/game_r4/'+n for n in ('README.md','AUTHOR_TEST_AUTHORIZATION.json','render_standing.py','run_standing.py','pack_standing.py','build_standing.py','record_standing.py','standing_test/README.md','standing_test/asset_receipt.json')]
whole+=['runtime/team-heraldry/'+n for n in ('StandingPreview.cs','SpriteArtwork.cs','HeraldryRuntime.csproj','tools/Graft.cs','tests/StandingChecks.cs','tests/StandingChecks.csproj','tests/RuntimeChecks.csproj','tests/UnityBoundary.cs','CHANGELOG.md')]
board=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes());rows=[];updated={}
tail=' Author selects "Standing/idle color test first". art/team_heraldry/game_r4/standing_test/README.md records bounded current-appearance export:111 gold/65 white groups,1408 native projections,8 facings, exact paired native masks and crop round trips,298 exact original-PNG/carrier/idle bindings. Existing751 asset files/143 action tables remain unchanged; temporary idles hold the first approved pose. Runtime helper/graft and2054 standing-source/30 paired-source checks prepared; committed build, guarded installation and author live verdict pending. Full all-action bake and standard acceptance remain OPEN.'
for parent in board['deliverables']:
    for item in parent.get('items',[]):
        if item['id'] not in ('U-HOP-12','U-SEN-11','U-VAN-15','U-ICO-12'):continue
        old='\n'.join('        '+s for s in json.dumps(item,ensure_ascii=False,indent=2).splitlines())
        item['evidence']+=tail
        new='\n'.join('        '+s for s in json.dumps(item,ensure_ascii=False,indent=2).splitlines())
        rows.append({'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old,new]]});updated[item['id']]=item
sp=importlib.util.spec_from_file_location('board',ROOT/'tools/project_work_items.py');render=importlib.util.module_from_spec(sp);sp.loader.exec_module(render)
lines=render.render(board).decode().splitlines();issues=(ROOT/'ISSUES.md').read_text(encoding='utf-8')
for identifier in updated:
    old=next(line for line in issues.splitlines() if line.startswith('| '+identifier+' -'))
    new=next(line for line in lines if line.startswith('| '+identifier+' -'))
    rows.append({'path':'ISSUES.md','text':'','replace':[[old,new]]})
claim='- 2026-10-11 Sol, team-heraldry R4 standing/idle first: author selects bounded standing color test. Own art/team_heraldry/game_r4 standing scripts, runtime/team-heraldry helper/graft/tests, associated four color work-item rows and guarded provider installation; preserve all original art/action banks and other owners.'
rows.append({'path':'WORK_LOG.md','text':claim,'after':None})
for path,heading,text in [('runtime/units/CHANGELOG.md','# Changelog: Byzantine units (runtime/units)','## 0.1.69 standing color test (2026-10-12)\n\n- Prepare exact installed0.1.68 managed art callbacks for the author-selected R3 standing/idle test. Preserve the Fire planner, Vanguard gait, all other compiled gameplay/audio and all original art. Add bounded Sentinel arrow-death final-assignment observations. Installation/live verdict pending.'),('runtime/icon-bearer/CHANGELOG.md','# Byzantine Icon Bearer controller','## 0.1.8 standing color test (2026-10-12)\n\n- Prepare managed art callbacks from actual0.1.7; retain current95% size adapter across standing/white refreshes. Private attacks, Cheer, gameplay and original art preserved. Installation/live verdict pending.')]:
    rows.append({'path':path,'after':heading,'text':'\n'+text+'\n'})
preview=ROOT/'runtime/preview/CHANGELOG.md'
if preview.exists():assert preview.read_text().startswith('# Byzantine animation preview\n\n## 0.1.10')
preview.write_text('# Byzantine animation preview\n\n## 0.1.10 (2026-10-12)\n\n- Prepare managed callbacks from actual0.1.9 for the temporary Hoplite standing/idle R3 color test. Exact Hoplite PNG/name/idle-slot bindings; Border Rider and all original action art preserved. Installation/live verdict pending.\n')
whole.append('runtime/preview/CHANGELOG.md')
(OUT/'standing_commit_spec.json').write_text(json.dumps({'whole':whole,'rows':rows},indent=1)+'\n')
(OUT/'standing_commit_message.txt').write_text('art(heraldry): prepare the standing-first native color test\n\nAuthor: Standing/idle color test first. All current appearances, both Vanguard\nshapes, exact native mask/pivot/PPU; original animations preserved. Standard\nprovisional. Paired-source30 and standing2054 checks; committed build/install\nremain separate. Actual atlas loader lifetimes verified, no native changes.\n\nAgent: Sol (ChatGPT Codex)\n')
print('Prepared',len(whole),'owned files;',len(rows),'owned rows')
