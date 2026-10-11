"""Commit only owned R34 files/rows; preflight tracked shared paths."""
from pathlib import Path
import json,subprocess,sys
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[3]
sys.path.insert(0,str(REPO/'tools'));from project_work_items import cell
review=json.loads((OWN/'PROPOSED_REVIEW.json').read_text());assert review['saved_native_audit']=='PASS' and review['independent_shader_and_still_review']=='PASS' and review['visual_review']=='SELF-REVIEW COMPLETE; AUTHOR PENDING'
def versions(path):
    # Required before any spec write; untracked shared docs are never committed whole.
    raw=[(REPO/path).read_bytes(),subprocess.check_output(['git','-C',str(REPO),'show','HEAD:'+path]),subprocess.check_output(['git','-C',str(REPO),'show',':'+path])]
    # Reversible read only; rowcommit edits original bytes, preserving unrelated encoding.
    text=[b.decode('utf-8-sig',errors='surrogateescape') for b in raw]
    assert all(t.encode('utf-8',errors='surrogateescape') == (b[3:] if b.startswith(bytes([239,187,191])) else b) for t,b in zip(text,raw))
    return text
shared=['PROJECT_WORK_ITEMS.json','ISSUES.md','art/lord/varangian_base/CHECKLIST.md','WORK_LOG.md','DESIGN.md'];vv={p:versions(p) for p in shared};data=json.loads(vv['PROJECT_WORK_ITEMS.json'][0]);lord=next(d for d in data['deliverables'] if d['id']=='U-LORD');item=next(i for i in lord['items'] if i['id']=='U-LORD-01');old=item['evidence'];suffix=' R34 PROPOSED2026-10-11 corrects boot splints from steel to matching forearm gold. Actual visible boot slot0 was original steel; gold slot1 belonged to hidden arms. One private OBJECT boot slot0 uses original UV lower-splint gate times native metal mask and exact forearm gold multiplier. Leather, upper steel fittings, existing PBR routes, original source shaders and all R33 purple/model/motion preserved. Saved241-phase native preservation and independent graph/slot/UV/still audit pass; all180 decoded three-view MP4 frames reviewed with matched boots proof. One new compressed native, existing approved backup; own verified PNG caches reclaimed. R33 palette and R34 gold author verdict pending; no export/install. Evidence art/lord/varangian_base/boot_gold_r34/PROPOSED_REVIEW.json.';assert suffix not in old;new=old+suffix
before=json.dumps(old,ensure_ascii=False);after=json.dumps(new,ensure_ascii=False);assert all(v.count(before)==1 for v in vv['PROJECT_WORK_ITEMS.json'])
lines=[l for l in vv['ISSUES.md'][0].splitlines() if l.startswith('| U-LORD-01 - ')];assert len(lines)==1;line=lines[0];assert all(v.count(line)==1 for v in vv['ISSUES.md']);columns=line.split(' | ');assert len(columns)==4 and columns[2]==cell(old);columns[2]=cell(new)
section='''## R34 boot splint gold (2026-10-11)

- [x] Actual boot slot and nonempty source UV metal region identified; upper fittings/leather preserved.
- [x] One private native shader/OBJECT slot, exact existing forearm gold tint.
- [x] Saved model and full241-phase carry geometry/normals/rig/grip equal R33.
- [x] Independent exact shader and still review; complete180-frame three-angle MP4 self-review.
- [x] Matched boot close-ups and rear; one native, no duplicated ZIP, verified own PNG cache cleanup.
- [ ] Author gold/purple palette verdict; equipped cape/other actions/export/install remain open.

Evidence: [R34 proposal](boot_gold_r34/PROPOSED_REVIEW.json), [repeatable material method](boot_gold_r34/README.md).'''
result='2026-10-11 Sol Lord R34 RESULT: boot splints matching forearm gold PROPOSED; one private OBJECT slot0 with six native color-mask nodes. Visible original steel assignment reproduced; source UV gate preserves leather/upper fittings, all source PBR and R33 purple/model exact. Reopened241-phase native full-carry match, independent shader/still review and all180 decoded MP4 frames inspected. One native, existing backup, verified own PNG cache cleanup. Author verdict/cape/other actions/export/install pending; claim released after isolated commit. art/lord/varangian_base/boot_gold_r34/PROPOSED_REVIEW.json.'
design='2026-10-11 Lord R34 confirmed direction: boot metal splints match forearm gold, preserving current boot leather, purple pants/arm cloth and approved fit. Review native material correction before export/install; no new action authored. See art/lord/varangian_base/boot_gold_r34/BRIEF.md.'
whole=sorted(p.relative_to(REPO).as_posix() for p in OWN.rglob('*') if p.is_file() and '__pycache__' not in p.parts);assert all((REPO/p).stat().st_size<5_000_000 for p in whole)
spec={'whole':whole,'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':[[before,after]]},{'path':'ISSUES.md','after':None,'text':'','replace':[[line,' | '.join(columns)]]},{'path':'art/lord/varangian_base/CHECKLIST.md','after':None,'text':section},{'path':'WORK_LOG.md','after':None,'text':result},{'path':'DESIGN.md','after':None,'text':design}]}
out=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/commit');out.mkdir(exist_ok=False);(out/'spec.json').write_text(json.dumps(spec,indent=2),encoding='utf-8');(out/'message.txt').write_text('art(lord): match boot splints to forearm gold\n\nR34 builds on R33 7f2d466b149b. Isolate the original boot splint UV\nmetal region; retain leather, upper fittings and purple cloth.\nSaved241-phase native carry and independent shader/still checks pass.\nThree full MP4s and matched boots proof reviewed; author verdict pending.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8');print('Prepared R34 isolated commit',len(whole),'owned files and5 owned ledger rows')
