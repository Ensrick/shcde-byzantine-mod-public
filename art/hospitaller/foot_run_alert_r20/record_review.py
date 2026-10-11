"""Record the actually opened complete R20 chronology pages after inspection."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
assert not a.out.exists()
result={}
for mode,cloth,media,raw in (
    ('sprint','run_cloth_d','run_media_d','run_render_d'),
    ('alert','alert_cloth_c','alert_media_c','alert_render_c')):
    folder=a.root/media
    bake=read(a.root/cloth/'bake.json')
    render=read(a.root/raw/'render.json')
    freeze=read(a.root/cloth/'verification.json')
    assert sha(Path(bake['candidate']))==bake['candidate_sha256']==render['candidate_sha256']
    assert len(render['frames'])==81 and len(render['views'])==6
    opened=[]
    for state in ('clothed','bare'):
        for page in range(7):
            path=folder/f'{state}_chronology_{page:02d}.jpg'
            assert path.is_file()
            frames=render['frames'][page*12:(page+1)*12]
            phases=['complete_cycle']+[f'frame_{f:g}' for f in frames]
            if page==0:
                phases.append('cycle_start')
            if page==6:
                phases.append('cycle_return')
            opened.append(dict(path=str(path),opened=True,views=render['views'],phases=phases,
                state=state,frames=frames,reviewer='Codex self-review',date='2026-10-11'))
    seam=max(value for g in freeze['garments'] for value in g['cycle_seam_local_delta'].values())
    defects=[
        'Sampled native/displayed garment contacts against the actual body and arms remain nonzero. Not a clear-cloth certification.',
        f'Periodic cloth is not exactly matched: maximum reviewed body-cycle seam delta {seam:.6f} local units. GIF restart and final bank joins need refinement.',
        'Only red/Heater1 motion fit reviewed; alternate loadouts, native speed/root travel and in-game routing remain unverified.']
    if mode=='sprint':
        observations=[
            'Opened all81 phases, six angles, both states: four full1-second in-place running cycles, forward lean and alternating stride/flight.',
            'Shield stays raised and the attached sword has restrained carry. Bare views expose the shoulder/arm and knee motion; no visible detached weapon or locked toe-up ankle.',
            'Corrected torso-aligned seed drapes more cleanly than rejected A. Steady headwind visibly moves the cloak; it remains frozen, not live physics.',
            'Mantle rolls/lifts at several running phases, especially around1.6s, while the cape varies between cycles. Keep this visible review debt open.',
            'Original tabard, cross textures, colour/material setup, model proportions and approved walk remain unchanged.']
        defects.insert(0,'Residual shoulder mantle lift/rolling in the sprint requires author review; do not claim the whole dressed outfit is solved.')
    else:
        observations=[
            'Opened all81 phases, six angles, both states: sword up/out ready and shield supported at chest level without covering the helmet.',
            'Feet remain planted, knees slightly flexed. Restrained source-backed torso/shoulder/head motion keeps the equipped stance quiet.',
            'Cloak and mantle stir gently in steady headwind. No large initial collar bunching like the failed unaligned seed is visible in these final sheets.',
            'Sword and shield remain attached to their original hands throughout. Bare review exposes both arm chains without changing fists or wrists.',
            'No blank/cropped unit or obvious weapon/helmet intersection in the opened sheets. Numeric cloth contacts and exact-loop debt are still separate.']
    result[mode]=dict(candidate_sha256=bake['candidate_sha256'],opened_evidence=opened,
        observations=observations,remaining_defects=defects,author_status='PROPOSED')
a.out.write_text(json.dumps(result,indent=2)+'\n')
print('ACTUALLY OPENED R20 REVIEW RECORDED',sum(len(x['opened_evidence']) for x in result.values()))
