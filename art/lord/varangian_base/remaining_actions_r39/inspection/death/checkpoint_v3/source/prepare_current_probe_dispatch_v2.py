from pathlib import Path
import hashlib,json,ast
own=Path(__file__).resolve().parent;repo=Path('${REPO_FWD}')
s=(own/'dispatch_floor_probe_v1.py').read_text(encoding='utf-8')
s=s.replace("SOURCE=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend')","SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')")
s=s.replace("ap.add_argument('--clock-check',action='store_true');",'')
s=s.replace("    if args.clock_check:command.append('--clock-check')\n",'')
s=s.replace("SOURCE_FLOOR_PROBE_V1_FREEZE.json","CURRENT_FLOOR_PROBE_V2_FREEZE.json").replace("probe_accepted_floor_v1.py","probe_current_floor_v2.py")
p=own/'dispatch_current_floor_probe_v2.py';ast.parse(s);p.write_text(s,encoding='utf-8')
files=[p,own/'probe_current_floor_v2.py',own/'retime_body_v2.py',own.parent.parent/'existing_actions/arm_model.py',Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend'),Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death/complete_plan_v4/PLAN.npz'),Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),repo/'art/tools/gear_kit.py',repo/'art/tools/anim_cookbook.py',repo/'art/lord/varangian_base/arm_reset_r26/guard.py',repo/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',repo/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json']
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for f in files:
    if f.suffix=='.py':ast.parse(f.read_text(encoding='utf-8'))
result=dict(status='PREPARED ONLY, no actual native witness; needs root exclusive slot after actual R9 source-floor observer',dependencies={str(f):sha(f) for f in files},scope='Exact action-only library import/copy into current protected source; actual source key/handle x2 verification,325 original-source body equivalence,649 original R26/R28/fist checks/current evaluated floor observations. No floor correction/production keys/native scene save/cloth/render/install.',native_clock=[0,324,60],duration_seconds=5.4,native_phase_count=649,resource='Conservative5GiBstartup/live2GiBreserve/2threads/BelowNormal/600s ownchild',limitations='No complete canonical188action/model preservation certificate. Mace quarter poses use world LRS interpolation, not future action local-key replay; that remains required for canonical final audit.')
(own/'CURRENT_FLOOR_PROBE_V2_FREEZE.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('CURRENT_PROBE_READY',sha(own/'CURRENT_FLOOR_PROBE_V2_FREEZE.json'),sha(p))
