"""Own paths and exact Lord evidence rows only; no shared-index sweep."""
from pathlib import Path
import json,subprocess,sys
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[3]
sys.path.insert(0,str(REPO/'tools'));from project_work_items import cell
review=json.loads((OWN/'PROPOSED_REVIEW.json').read_text())
assert review['saved_native_audit']=='PASS' and review['independent_shader_audit']=='PASS' and review['visual_review']=='SELF-REVIEW COMPLETE; AUTHOR PENDING'
def versions(path):return [(REPO/path).read_text(encoding='utf-8-sig'),subprocess.check_output(['git','-C',str(REPO),'show','HEAD:'+path],text=True,encoding='utf-8'),subprocess.check_output(['git','-C',str(REPO),'show',':'+path],text=True,encoding='utf-8')]
vv=versions('PROJECT_WORK_ITEMS.json');data=json.loads(vv[0]);lord=next(p for p in data['deliverables'] if p['id']=='U-LORD');issues=versions('ISSUES.md');replacements=[];issue_replacements=[]
suffix={
'U-LORD-01':' Author2026-10-11 accepts R32 elbow fit: Ok, that is pretty good. Let us use that (exact quote in purple_r33/R32_APPROVAL.json). R33 PROPOSED purple pants and four visible arm cloth underlays only; five private OBJECT-linked slots preserve shared mesh DATA and every original shader, mesh, skin, binding, action, armor, waist, fist and grip. Saved full241-phase actual surface/normals/rig/weapon preservation and independent clone-graph audit pass; complete180-frame three-view MP4 review. One compressed native, existing approved R32 ZIP backup; own PNG intermediates pruned only after decode/visual review. Evidence art/lord/varangian_base/purple_r33/PROPOSED_REVIEW.json. Purple author verdict, equipped cape, other actions, export and install remain open.',
'U-LORD-02':' R33 retains exact R32 complete carry action and actual motion at241 half-phases; no new animation authored. Three complete MP4 angles decoded/reviewed. R32 fit accepted; R33 palette pending author review. Other Lord actions remain open; see purple_r33/PROPOSED_REVIEW.json.',
'U-LORD-03':' R33 preserves existing cape objects/visibility/modifiers/replays; cape remains hidden during fit/material review. Fresh equipped cape and all-action coverage remain open; see purple_r33/PROPOSED_REVIEW.json.'}
for item in lord['items']:
    if item['id'] not in suffix:continue
    old=item['evidence'];assert 'R33 PROPOSED purple' not in old;new=old+suffix[item['id']];before=json.dumps(old,ensure_ascii=False);after=json.dumps(new,ensure_ascii=False);assert all(v.count(before)==1 for v in vv);replacements.append([before,after])
    lines=[l for l in issues[0].splitlines() if l.startswith('| '+item['id']+' - ')];assert len(lines)==1;line=lines[0];assert all(v.count(line)==1 for v in issues);columns=line.split(' | ');assert len(columns)==4 and columns[2]==cell(old);columns[2]=cell(new);issue_replacements.append([line,' | '.join(columns)])
section='''## R32 accepted fitting / R33 purple cloth (2026-10-11)

- [x] Author accepts R32 fitted elbow connection; previous pending R32 row is superseded only for this fit.
- [x] R33 five cloth material slots only; shared pants mesh DATA and all original materials preserved.
- [x] Reopened native all241-phase surface/normals/rig/grip match; negative damage probes reject changes.
- [x] Independent exact cloned shader/PBR/alpha/team/slot audit.
- [x] Three complete60-frame MP4 views, all180 decoded frames inspected, high-resolution stills.
- [x] One compressed candidate; existing approved ZIP reused; verified own frame intermediates reclaimed.
- [ ] Author R33 purple palette approval; no game/export acceptance inferred.
- [ ] Equipped cape and other action checks before export/install.

Evidence: [R33 source/material/motion/video review](purple_r33/PROPOSED_REVIEW.json), [reproducible procedure](purple_r33/README.md).'''
process='''### Lord R33 material isolation and video transport

Resolve actual visible cloth and mesh users before color changes. A visible pants mesh can share DATA with a hidden collider; use a private OBJECT-linked material slot to keep source DATA intact. Preserve original image/UV/vertex color/Normal/ORM branches, and bound albedo luminance when recoloring dark textures. Check complete saved native geometry/material stability independently from lossy preview transport. MP4 avoids per-frame GIF palettes and can be much smaller; verify every decoded frame and timing, retain manifests/review sheets, then prune only owned generated intermediates. Actual bounded case and recipe: [Lord R33](lord/varangian_base/purple_r33/README.md).'''
result='2026-10-11 Sol Lord R33 RESULT: R32 elbow fit AUTHOR ACCEPTED; R33 native purple pants/four arm cloth underlays PROPOSED. Only five private OBJECT slots/two material clones changed; shared DATA, original textures/normal/ORM/bump, geometry/skin/rig/actions/waist/hands/grip exact. Reopened241-half-phase native motion PASS, independent shader graph PASS, full180-frame three-angle MP4 review complete; own generated PNG intermediates verified/pruned. One compressed native and existing approved R32 ZIP retained; no new duplicate native archive. Author palette verdict/equipped cape/other actions/export/install pending. Claim released after isolated commit; art/lord/varangian_base/purple_r33/PROPOSED_REVIEW.json.'
whole=sorted(p.relative_to(REPO).as_posix() for p in OWN.rglob('*') if p.is_file() and '__pycache__' not in p.parts);assert all((REPO/p).stat().st_size<5_000_000 for p in whole)
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':replacements},{'path':'ISSUES.md','after':None,'text':'','replace':issue_replacements},{'path':'art/lord/varangian_base/CHECKLIST.md','after':None,'text':section},{'path':'art/AI_MODELING_WORKFLOW.md','after':None,'text':process},{'path':'WORK_LOG.md','after':None,'text':result}]}
out=Path('C:/CodexArtBackups/lord-varangian/purple_r33/commit');out.mkdir(exist_ok=False);(out/'spec.json').write_text(json.dumps(spec,indent=2),encoding='utf-8');(out/'message.txt').write_text('Give Lord pants and arm cloth isolated purple materials\n\nPreserve accepted R32 model and full carry motion. Verify private shaders and compact MP4 previews, reuse approved backup and reclaim owned render intermediates. Purple author review remains pending.\n',encoding='utf-8');print('Prepared isolated commit',len(whole),'owned files,5 owned ledger-row files')
