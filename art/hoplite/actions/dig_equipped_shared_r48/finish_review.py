"""Publish approved body source and owned dig evidence; receiver approval separate."""
import json,hashlib,copy,subprocess,sys,ast
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';S=H.parent/'dig_smooth_dump_r47'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):
 p=Path(p);return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def write(p,v):
 t=p.with_name(p.name+'.r48.tmp');t.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');t.replace(p)
approval=json.loads((H/'R47_AUTHOR_APPROVAL.json').read_bytes());assert sha(ROOT/approval['scene']['path'])==approval['scene']['sha256'];bank=ROOT/'art/shared_motions/banks/dig_r47_approved.json';descriptor=json.loads(bank.read_bytes())
checks={n:json.loads((OUT/n).read_bytes()) for n in ('equipped_checks.json','vanguard_saved_checks.json','sentinel_saved_checks.json','video_receipt.json')};assert all(c['passed'] for c in checks.values());assert all(checks[u+'_saved_checks.json']['equipped_geometry_passed'] for u in ('vanguard','sentinel'));assert checks['equipped_checks.json']['maximum_approved_body_prop_shield_pose_error']==0
renders=[]
for folder in ('equipped_keys','hoplite_loop','vanguard_keys2','vanguard_loop','sentinel_keys3','sentinel_loop'):
 p=OUT/folder/'render_manifest.json';m=json.loads(p.read_bytes());assert m['status']=='complete';assert sha(ROOT/m['source_scene'])==m['source_sha256']
 for row in m['records']:
  for v in row['views'].values():assert sha(p.parent/v['image'])==v['sha256']
 renders.append(pin(p))
media=json.loads((OUT/'receiver_media.json').read_bytes());assert media['duration_s']==3.2
for row in media['outputs']:assert sha(ROOT/row['path'])==row['sha256']
receivers={u:{'candidate':checks[u+'_saved_checks.json']['candidate'],'transfer':pin(OUT/f'{u}_transfer.json'),'saved_check':pin(OUT/f'{u}_saved_checks.json'),'body_source_approved':True,'equipped_author_approved':False,'installed':False} for u in ('vanguard','sentinel')}
manifest={'schema':'hoplite_r48_equipped_shared_dig/1','status':'R47_COMPLETE_MOTION_AUTHOR_APPROVED_EQUIPPED_R48_REVIEW','accepted_motion':pin(H/'R47_AUTHOR_APPROVAL.json'),'candidate':pin(OUT/'hoplite_equipped_dig.blend'),'scope':'Approved3.2s R47 motion unchanged; show smooth Chi-Rho shield fixed on back; no ground/spear; exact shared body/shovel/dirt transferred to isolated receivers with their own back kit.','motion_author_approved':True,'equipped_author_approved':False,'native_source_immutable':approval['scene'],'native_source_commit':approval['source_commit'],'shared_bank':pin(bank),'importer':pin(ROOT/descriptor['importer']),'equipped_check':pin(OUT/'equipped_checks.json'),'receiver_trials':receivers,'renders':renders,'preview':pin(OUT/'motion_4view.gif'),'game_preview':pin(OUT/'game_loop.gif'),'video':pin(OUT/'motion_4view.mp4'),'video_check':pin(OUT/'video_receipt.json'),'receiver_preview':pin(OUT/'receivers_game.gif'),'receiver_media':pin(OUT/'receiver_media.json'),'all_time_overviews':pin(OUT/'overview_manifest.json'),'visual_review':pin(H/'VISUAL_REVIEW.md'),'timing':{'native_fps':120,'native_frames':385,'duration_s':3.2,'review_fps':15,'playback_frames':48},'same_agent_checks':True,'independent_review':False,'installed':False,'known_remaining':['New equipped appearance author verdict and per-unit sprite/game integration.','Reverse fill and native phase/timing mapping are not part of this equipment/share review.','Inherited full outfit/grasp surfaces are separately tracked; sampled back-kit crossing clearance is not a universal contact certificate.']};write(H/'manifest.json',manifest)
entry={'bank':str(bank.relative_to(ROOT)).replace('\\','/'),'bank_sha256':sha(bank),'source':approval['scene']['path'],'source_sha256':approval['scene']['sha256'],'status':'AUTHOR_APPROVED_COMPLETE_3D_MOTION; equipped receiver trials separately pending','author_approved':True,'fps':120,'frames':385,'duration_s':3.2,'body_bones':65,'importer':descriptor['importer'],'approval':manifest['accepted_motion'],'review':str(H.relative_to(ROOT)/'manifest.json').replace('\\','/'),'blocked_for_new_transfer':False,'installed':False,'receiver_requirements':descriptor['receiver_requirements']}
p=ROOT/'art/shared_motions/catalog.json';c=json.loads(p.read_bytes());c['motions']['dig_r47_approved']=entry;c['current_approved_dig_source']='dig_r47_approved';c['current_dig_review_candidate']='art/hoplite/actions/dig_equipped_shared_r48/manifest.json';c['active_dig_correction']='art/hoplite/actions/dig_equipped_shared_r48';write(p,c)
begin='<!-- HOPLITE_R48_APPROVED_DIG_BEGIN -->';end='<!-- HOPLITE_R48_APPROVED_DIG_END -->'
section='''<!-- HOPLITE_R48_APPROVED_DIG_BEGIN -->
## Current approved digging (2026-10-09, R47 approval / R48 equipped sharing)

**Use `banks/dig_r47_approved.json` with `apply_dense_human_dig.py`.** The
author approved the complete 3.2s loaded dig/toss/recovery. Approval is pinned
in `../hoplite/actions/dig_equipped_shared_r48/R47_AUTHOR_APPROVAL.json`.
Historical R47 pending metadata is superseded by this verdict; older R4/R5/R13
entries below are historical/quarantined, not current transfer instructions.
Cheer remains its separate unchanged catalog entry.

The dense importer preserves all65 original body bones/fingers and coordinated
shovel/dirt. It requires matching native rests, hierarchy, inheritance and root
placement; it rejects incompatible rigs rather than re-solving the grips.
Always specify the actual visible deforming rig. Vanguard uses
`Vanguard_R73_Original_Motion_Review_Rig` (66bones including its original helper),
not its hidden70-bone reference. Sentinel uses `Shared_Humanoid_CC0_Rig`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --factory-startup -b RECEIVER.blend -t 2 --python-exit-code 1 -P art/shared_motions/apply_dense_human_dig.py -- --bank art/shared_motions/banks/dig_r47_approved.json --rig ACTUAL_RIG --out NEW_DIR/dig_body_props.blend --report NEW_DIR/transfer.json
```

This command transfers body/shovel/dirt only; fit each receiving unit's own
equipment in that isolated copy. No ground is needed; active weapon may be
hidden according to the unit's digging convention. Do not rewrite the approved
arm path to fit a shield. `../hoplite/actions/dig_equipped_shared_r48/README.md`
and `build_receivers.py` provide completed Vanguard/Sentinel fittings and
per-unit render/mask recipes. Final Vanguard trial2 and Sentinel trial3 pass
769 saved body/prop/mount samples and9 actual kit/body surface samples each;
four-cardinal keys and full three-view/game loops are in their R48 `out/`.
Their equipped appearance and export/install approval remain separate. This
handoff does not modify either receiver chat's authority or deploy the game.
The Hoplite's R48 equipped scene retains its exact approved body/grips/timing,
shows the smooth Chi-Rho shield on the back, removes ground and hides spear.

<!-- HOPLITE_R48_APPROVED_DIG_END -->

'''
for name in ('HUMAN_MOTION_HANDOFF.md','README.md'):
 p=ROOT/'art/shared_motions'/name;t=p.read_text(encoding='utf-8')
 if begin in t:t=t[:t.index(begin)]+t[t.index(end)+len(end):].lstrip('\n')
 first,rest=t.split('\n',1);p.write_text(first+'\n\n'+section+rest.lstrip('\n'),encoding='utf-8')
status=manifest['status'];candidate={'revision':'R48 equipped approved R47 digging','state':status,'scene':manifest['candidate'],'verification':manifest['equipped_check'],'preview':manifest['preview'],'mechanical_passed':True,'body_source_author_approved':True,'equipped_author_approved':False,'author_approved':False,'installed':False,'scope':manifest['scope']};accepted={'state':'AUTHOR_APPROVED_COMPLETE_R47_LOADED_DIGGING','evidence':manifest['accepted_motion'],'scene':approval['scene'],'source_commit':approval['source_commit'],'quote':approval['quote'],'scope':approval['scope'],'author_approved':True,'installed':False};shared={'state':'AUTHOR_APPROVED_R47_SHARED_BODY_SHOVEL_DIRT','descriptor':manifest['shared_bank'],'source_scene':approval['scene'],'importer':manifest['importer'],'fps':120,'duration_s':3.2,'bones':65,'frames':385,'author_approved':True,'receiver_trials':receivers,'receiver_equipped_approval_required':True}
p=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(p.read_bytes());d.update(latest_request='2026-10-09: approve complete R47 loaded digging; show shield on back, no ground/spear; share with other humans.',dig_motion_status=status,manifest=pin(H/'manifest.json'),verification=manifest['equipped_check'],current_review_notes='art/hoplite/actions/dig_equipped_shared_r48/README.md',accepted_r47_motion=accepted,current_dig_candidate=candidate,current_motion={**accepted,'revision':'Approved R47 complete smooth/faster loaded dig','preview':approval['preview']},current_arm_drive_study={**accepted,'revision':'Approved R47 complete body motion'},current_shared_dig_candidate=shared,unapproved_reusable_body_source={'state':'HISTORICAL_CANDIDATES_SUPERSEDED_BY_AUTHOR_APPROVED_R47','use':shared['descriptor']},unapproved_reusable_body_source_motion_verdict='Complete R47 loaded digging motion is author-approved; receiver equipment and game delivery remain separate.',preview=manifest['preview'],current_direction_review=pin(OUT/'hoplite_loop/render_manifest.json'),next_work='Review equipped Hoplite/Vanguard/Sentinel previews; preserve approved R47 motion and shared importer. Reverse fill/native phase adaptation and per-unit sprites/game integration remain open.',limitations=manifest['known_remaining'],active_full_motion_development={'state':status,'source_scene':approval['scene'],'loaded_dig_stroke_dump_and_recovery':True,'motion_author_approved':True,'complete_loaded_dig_fill':False},latest_author_dig_correction={'date':'2026-10-09','type':'R47_COMPLETE_MOTION_APPROVED_KIT_SHARING_REQUEST','quote':approval['quote']},author_feedback={'date':'2026-10-09','on':'R47 complete smooth faster loaded dig','quote':approval['quote'],'verdict':'Complete motion approved; back shield/no ground/no spear and reusable receivers requested.'},current_grip_study={'state':'AUTHOR_APPROVED_R47_GRIPS_PRESERVED','scene':approval['scene'],'scope':'Original fingers; LEFT underhand and RIGHT overhand T bar, max8cm controlled LEFT axial travel; exact source motion retained.'},accepted_detail_to_preserve='Author approves complete R47 digging including smooth timing, dirt toss and recovery. Preserve body/arm/grips/tool/dirt,120fps385frames3.2s; fit kit independently and keep all non-dig approvals.')
start={**copy.deepcopy(candidate),'frame':1,'scope':'Exact approved R47 initial body/tool pose with equipped back shield.'};d['current_static_initial_pose']=start;d['current_static_study']=copy.deepcopy(start);write(p,d)
p=ROOT/'PROJECT_WORK_ITEMS.json';w=json.loads(p.read_bytes());hop=next(x for x in w['deliverables'] if x['id']=='U-HOP');dig=next(x for x in hop['items'] if x['id']=='U-HOP-02');hop['current_parts']='Non-dig approvals/installation preserved. Author approves complete R47 smooth3.2s loaded digging with dirt toss/recovery. R48 exact equipped Hoplite shows fixed back shield/no ground/spear. Approved dense source/importer tested on isolated Vanguard/Sentinel with original body meshes/UVs/weights;769 saved motion/prop/mount checks and sampled kit clearance pass. Equipped receiver verdict, reverse fill/native phases/sprites/game delivery remain open.';dig['status']='open';e=' 2026-10-09 AUTHOR APPROVES COMPLETE R47 (verbatim quote in art/hoplite/actions/dig_equipped_shared_r48/R47_AUTHOR_APPROVAL.json). R48 manifest.json credits full3.2s motion/dirt/recovery approval and shows unchanged Hoplite with smooth Chi-Rho back shield, ground removed, spear hidden. Approved reusable descriptor art/shared_motions/banks/dig_r47_approved.json and apply_dense_human_dig.py; final Vanguard trial2/Sentinel trial3 preserve65 native bone motion and original receiver meshes/UVs/weights.769 saved body/shovel/dirt/mount times perreceiver pass;9 sampled kit/body crossings clear; Hoplite17 shield/body samples clear. New equipped look/receiver verdict, reverse fill/native phases/export/game remain open; B4 unchanged.'
if e not in dig['evidence']:dig['evidence']+=e
dig['acceptance']='Complete R47 loaded digging/body/grip/timing/dirt recovery is author-approved. Preserve it and approved appearance while reviewing own back kit, finishing reverse fill/native game-window mapping, per-unit sprites and actual game acceptance. Shared approved bank/importer now available; receiving equipped approval remains separate.';write(p,w)
result='2026-10-09 Sol Hoplite R48 RESULT: Complete R47 digging motion author-approved; exact body/grips3.2s timing/dirt retained. Equipped smooth Chi-Rho back shield, no ground/spear. Approved dense shared descriptor/importer preserves65-bone rests/body/grips and original receiving geometry/UVs/weights; Vanguard actualR73 rig66bones, SentinelR65 body65bones. Final own-shield/back-kit trials pass769 saved motion/prop/fixed-mount checks,9 kit/body crossing samples each; Hoplite17 sampled shield/coat/arms clear. Complete native multi-angle/game previews. Excluded Sentinel reference and sideways Vanguard fitting failures preserved; corrected active assembly/intrinsic shield axes and2cm Sentinel kit clearance. Equipped appearance author review, reverse fill/native phases/sprites/game remain open; no game writes. art/hoplite/actions/dig_equipped_shared_r48/manifest.json'
decision='2026-10-09 Hoplite R48 animation direction: Author approves complete R47 smooth/faster loaded dig/toss/recovery. Preserve its body/grips/timing; back shield visible, ground removed and spear may be hidden. Share the exact dense body/shovel/dirt source first, then fit each humanoid receiver kit independently; original matching rigs/weights need no arm re-authoring. Receiver equipped appearance and game delivery have separate verdicts.'
for p,line in ((ROOT/'WORK_LOG.md',result),(ROOT/'DESIGN.md',decision)):
 b=line.encode('utf-8')
 if b not in p.read_bytes().splitlines():
  with p.open('ab') as f:f.write(b'\n'+b+b'\n')
p=ROOT/'ISSUES.md';before=p.read_bytes();subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,capture_output=True,check=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
new={x.split(b'|')[1].strip():x for x in p.read_bytes().splitlines() if own(x)};assert len(new)==2;lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
 if own(line):lines[i]=new[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
p.write_bytes(b''.join(lines));result=subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],cwd=ROOT,capture_output=True);(OUT/'work_items_noargs.log').write_bytes(result.stdout+result.stderr)
# Other owners' stale rows must not be rewritten just to make a global check green.
import importlib.util
spec=importlib.util.spec_from_file_location('_r48_work_items',ROOT/'tools/project_work_items.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);data=mod.load_and_check();expected=mod.render(data)
def rows(block):return {r.split(b'|')[1].strip():r for r in block.splitlines() if r.startswith(b'| ')}
raw=p.read_bytes();start=raw.index(mod.START);end=raw.index(mod.END)+len(mod.END);actual_section=raw[start:end]+b'\n';actual,wanted=rows(actual_section),rows(expected);owned=[k for k in wanted if k==b'U-HOP' or k.startswith(b'U-HOP-02 -')];assert len(owned)==2 and all(actual[k]==wanted[k] for k in owned)
foreign=[k.decode('utf-8') for k in wanted if actual.get(k)!=wanted[k]];assert not result.returncode or actual_section!=expected,'Unexpected tracking failure'
write(OUT/'tracking_validation.json',{'schema':'r48_owned_tracking_validation/1','structured_references_dependencies_passed':True,'owned_Hoplite_rows_match_renderer':True,'full_noargs_passed':result.returncode==0,'foreign_row_mismatches':foreign,'normalised_delivery_lines_match':actual_section.splitlines()==expected.splitlines(),'scope':'Only U-HOP/U-HOP-02 rendered/spliced; foreign section header/format/rows and legacy bytes preserved. Global noargs diagnostic retained separately.'})
for p in list(H.glob('*.py'))+[ROOT/descriptor['importer']]:ast.parse(p.read_text(encoding='utf-8'))
print('PINNED_R48_APPROVED_SHARED',sha(bank),flush=True)
