"""Freeze scoped source/render/check evidence and publish discoverable shared IDs."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];SHARED=REPO/'art/shared_motions';REVIEW=REPO/'art/hoplite/review/dig_back_fix_r1_2026-10-03'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
entries={}
for id,status in [('dig_b4_installed','installed source with reopened knee/back-shield defects'),('dig_r1','candidate pending author review; not installed'),('cheer_b3','unchanged current source; transfer equipment review separate')]:
 p=SHARED/'banks'/f'{id}.json';bank=read(p);path=Path(bank['source']);assert sha(path)==bank['source_sha256']
 entries[id]={'bank':p.relative_to(REPO).as_posix(),'bank_sha256':sha(p),'source':path.relative_to(REPO).as_posix(),'source_sha256':sha(path),'action':bank['source_action'],'phase_count':len(bank['phase_bank']['frames']),'status':status,'fps':40,'updates_per_entry':5 if id=='cheer_b3' else 4,'playback':[[1,2,3,4,3,2,1,2,3,4,3,2],[5,5,6,6,7,7,8,8,5,5,6,6,7,7,8,8]] if id=='cheer_b3' else list(range(1,16)),'fill_playback':list(range(15,0,-1)) if id!='cheer_b3' else None}
write(SHARED/'catalog.json',{'schema':'shared_human_motion_catalog/1','handoff':'art/shared_motions/HUMAN_MOTION_HANDOFF.md','motions':entries,'legacy_warning':'sm_dig.py and dig_sentinel.json use B3; do not use as current Hoplite authority. Body motion and kit adapters are separate.'})
checked=read(HERE/'saved_checks.json');scene=HERE/'out/hoplite_dig_back_fix_r1.blend';assert sha(scene)==checked['candidate_sha256']
media=read(REVIEW/'review_receipt.json')
for name,record in media['movies'].items():assert sha(REVIEW/name)==record['sha256'] and record['duration_ms']==1500
dependencies=[HERE/'probe.py',HERE/'build.py',HERE/'render.py',HERE/'compose.py',HERE/'verify.py',HERE/'freeze.py',HERE.parent/'b1_common.py',HERE.parent/'b2_common.py',HERE.parent/'b3_common.py',HERE.parent/'b2_dig.py',HERE.parent/'b4_dig/dig.json',HERE.parent/'b3/celebrate.json',REPO/'runtime/preview/tools/render_hoplite_b3.py',REPO/'art/hoplite/sprites/render_sprites.py',REPO/'art/hoplite/game_ready_r1/render.py',REPO/'art/hoplite/game_ready_r1/sprite_config.json',REPO/'art/hoplite/gear/sleeve_colour.py',REPO/'art/hoplite/gear/helmet_metal.py',REPO/'art/hoplite/shield_icon_candidate/patterns_round1/decal.py',SHARED/'export_human_phase_bank.py',SHARED/'apply_human_phase_bank.py']
write(HERE/'manifest.json',{'request_date':'2026-10-03','request':'Review/fix backward left knee and unstable back shield in dig; make human motions shareable','source_motion':entries['dig_b4_installed'],'candidate':{'scene':scene.relative_to(REPO).as_posix(),'sha256':sha(scene),'motion':entries['dig_r1']},'review':media,'dependencies':{p.relative_to(REPO).as_posix():sha(p) for p in dependencies},'checks':{p.name:sha(p) for p in [HERE/'baseline_probe.json',HERE/'build_checks.json',HERE/'saved_checks.json',HERE/'vanguard_dig_transfer.json',HERE/'vanguard_cheer_transfer.json']},'actual_visual_review':['All15 game/side/rear rendered phase sheets opened; forward left knee/no backward kink in these held poses; shield follows torso throughout bend/turn/recovery','Matched baseline/candidate phase8 pixels opened','GIF decoded pixels, clipping and native1.5sec duration checked; full-speed acting verdict belongs to author'],'author_review':'pending','installed':False,'game_launched':False,'limits':['Vanguard checks are exact body FK only; unit-specific tool/shield/cloth fitting and rendered Vanguard motion remain separate','No continuous-collision or universal anatomy certification']})
casepath=REPO/'art/reference_workflow/cases/hoplite-dig-back-fix-r1/case.json';case=read(casepath)
case['allowed_changes']=['left thigh/calf knee plane with original ankle preserved','shield fixed torso-relative socket','isolated shared phase banks and FK transfer tooling']
case['protected_details']=['source appearance meshes/UV/weights/rest matrices','B4 arms/torso/right leg/fingers/tool/clod motion and native phase tables','all installed assets/runtime/audio/combat/climbing/speed/size']
case['candidate']={'path':scene.relative_to(REPO).as_posix(),'sha256':sha(scene)}
case['reference']['limitations']='UAL2 Idle_Shield_Loop is the existing stance calibration reference, not a replacement dig donor. This is a local correction to the installed complete B4 action.'
case['required_views']=['game','side','rear'];case['visual_review']={'status':'reviewed','candidate_sha256':sha(scene),'reviewer':'Codex','observations':['All15 native phases reviewed at game/side/rear angles; left knee remains forward and back shield moves with chest. Native held-phase timing retained.'],'remaining_defects':[]}
case['author_review']={'status':'not_reviewed','candidate_sha256':sha(scene),'evidence':None};case['scoped_evidence_manifest']='art/hoplite/actions/dig_back_fix_r1/manifest.json'
case['status']='scoped_complete_action_candidate_review_pending; generic workbench check has not been run'
write(casepath,case)
print('Frozen shared catalog and complete scoped candidate; author review pending')
