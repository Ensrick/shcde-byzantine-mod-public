"""Prepare immutable build evidence after actual original donor pixel inspection."""
from pathlib import Path
import json,hashlib
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[4]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
work=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/donor_v1')
review=dict(source='art/shared_humanoid/assets/UAL1_Standard.glb',
            source_sha256=sha(REPO/'art/shared_humanoid/assets/UAL1_Standard.glb'),
            action='Idle_Talking_Loop',all37_multiview_samples_inspected=True,
            source_rate_fps=30,source_seconds=88/30,views=['front','right','quarter'],
            receipt=dict(path=str(work/'receipt.json'),sha256=sha(work/'receipt.json')),
            personally_opened_sheets={str(work/'all_phase_sheets'/f'sheet_{i}.jpg'):sha(work/'all_phase_sheets'/f'sheet_{i}.jpg') for i in range(1,5)},
            observations=['Restrained chest-height left-hand talking motion with smaller right-hand gesture; no weapon.',
                          'Subtle coordinated head and torso motion; both source feet remain fixed.',
                          'Left wrist envelope52.8x86.0x137.4mm; right20.0x41.3x73.8mm; head10.6x37.5x9.5mm at sampled phases.'],
            equipment_gap='Current Lord has a right-hand mace and original closed fists. Retain that supporting grip; fit free-left gesture using native fixed-length controls. Do not copy open source fingers.',
            author_approval='not reviewed; source audition by greeting agent only')
with (OWN/'DONOR_REVIEW.json').open('x',encoding='utf-8') as f:json.dump(review,f,indent=2)
deps=[OWN/'build.py',OWN/'fit_native.py',OWN/'DONOR_REVIEW.json',OWN/'NATIVE_TIMING.json',
      REPO/'art/shared_humanoid/assets/UAL1_Standard.glb',REPO/'art/shared_humanoid/assets/LICENSE_AnimationLibrary.txt',
      REPO/'art/tools/anim_cookbook.py',REPO/'art/tools/gear_kit.py',
      REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
      REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',
      REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
      Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),
      Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json'),
      Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')]
with (OWN/'BUILD_V1_FREEZE.json').open('x',encoding='utf-8') as f:
    json.dump(dict(stage='Frozen original equipped actor/greeting donor/native fitting recipe; root resource grant required',sha256={str(p):sha(p) for p in deps}),f,indent=2)
print(OWN/'BUILD_V1_FREEZE.json')
