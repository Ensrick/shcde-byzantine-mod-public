"""Reuse guarded whole-arm builder, with explicit diagonal/source adaptation."""
import sys
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
sys.path.insert(0,str(LOCAL))
template=LOCAL.parent/'whole_arm_overhead_r37/build.py'
code=template.read_text()
changes={
    'from arm_drive import *':'from diagonal import *',
    "scripts={name:(local/name).read_text() for name in ('build.py','arm_drive.py','coherent.py')}":
        "builder_template=NATIVE_TEMPLATE,scripts={name:(local/name).read_text() for name in ('build.py','diagonal.py')}",
    "    original['source_asset_hashes']=compact_assets()\n":"",
    "    dump(a.out/'source_baseline.json',original)\n":"",
    '    selected=continuous_path(banks,step)':"    selected=continuous_path(banks,step)\n    frame(START)\n    restore(rig,initial)\n    original['source_asset_hashes']=compact_assets()\n    dump(a.out/'source_baseline.json',original)",
    'Foot R37 | whole-arm overhead cut and ready recovery':'Foot R38 | left-shoulder diagonal cut and ready recovery',
    "scene['r37_scope']":"scene['r38_scope']",
    'Whole-arm overhead body review only; no fresh garment physics or export.':'Left diagonal body review only; no fresh garment physics or export.',
    "body_changes=['RightShoulder']":"body_changes=BODY_CHANGES",
    'PROPOSED whole-arm body candidate':'PROPOSED left-diagonal body candidate',
    'R35 body/feet/left shield arm retimed; new shoulder-led upper-arm controls, not donor fidelity.':
        'Approved R37 step/feet/left raw arm retained; bounded torso/head turn and new upper-arm path, not donor fidelity.',
}
for before,after in changes.items():
    assert code.count(before)==1,(before,code.count(before))
    code=code.replace(before,after)
exec(compile(code,str(template),'exec'),dict(__file__=__file__,__name__='__main__',NATIVE_TEMPLATE=template.read_text()))
