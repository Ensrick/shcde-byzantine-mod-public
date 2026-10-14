"""Prepare a distinct bounded source-floor observer; does not launch Blender."""
from pathlib import Path
import json,hashlib,ast
own=Path(__file__).resolve().parent
s=(own/'dispatch_death_v1.py').read_text(encoding='utf-8')
s=s.replace("SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')","SOURCE=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend')")
s=s.replace("ap.add_argument('--native',type=Path,required=True);", "ap.add_argument('--clock-check',action='store_true');")
s=s.replace(" and not args.native.exists()", "")
s=s.replace("freeze=OWN/'DEATH_BUILD_V1_FREEZE.json'", "freeze=OWN/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'")
s=s.replace("str(OWN/'build_death_v1.py'),'--',str(args.out),str(args.native)", "str(OWN/'probe_accepted_floor_v1.py'),'--',str(args.out)")
s=s.replace("    args.log.parent.mkdir", "    if args.clock_check:command.append('--clock-check')\n    args.log.parent.mkdir")
s=s.replace('Original canonical full-collector5GiB launch floor','Source observer conservative5GiB launch floor')
s=s.replace('Bounded exclusive canonical body job','Bounded exclusive source-floor observer')
p=own/'dispatch_floor_probe_v1.py';ast.parse(s);p.write_text(s,encoding='utf-8')
repo=Path('${REPO_FWD}')
files=[Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend'),Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/candidate_signature.json'),Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'),own/'probe_accepted_floor_v1.py',own/'retime_body_v2.py',p,repo/'art/tools/gear_kit.py',repo/'art/lord/varangian_base/skirt_restore_r29/model_signature.py']
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
result=dict(status='PREPARED ONLY; needs explicit root exclusive native slot',dependencies={str(p):sha(p) for p in files},probe_policy='Actual stored approved R9 noncloth body/equipment and Ground witnesses only, no scene save/bake; optional disposable actual sourceaction x2 key/handle/curve preflight, removed afterward.',phases=[0,21,24,30,46,49.5,53,68.5,85,132,162],resource='5GiB conservative startup /2GiB live reserve/2threads/BelowNormal/600s ownchild; cannot stop another process.',source_sha256='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9')
(own/'SOURCE_FLOOR_PROBE_V1_FREEZE.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('SOURCE_PROBE_READY',sha(own/'SOURCE_FLOOR_PROBE_V1_FREEZE.json'),sha(p))
