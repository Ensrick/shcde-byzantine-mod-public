"""Replay the pinned forward-fall recipe in an isolated work directory."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

PINNED = {
    'physics.py': 'ddfb04a89a0b716c4d2cd5050764ed32c481432a3d367300de13ad49488f5964',
    'fit.py': 'ad592401c88316c8280850c3b3d45d99897637bde79b7a1a3313b7f564e0ce2f',
    'build.py': '5c9cd503d66bd065f60af0b6767d4b1b5011128b081427dd71caf8ac9cd1e24a',
    'cloth.py': '26cdf7cae3d368309c19bdf294b670554dde471b2d8ba9de2f32d25c37a217ef',
    'blood.py': '034fbe526725273c95e2c1a6a22cab419c47f0788197acaf4cb205fa46fe1347',
    'verify.py': '3f781047ece79b1a18fa2562eefa35a42754e39123fbd9b2e03dad744aab8da7',
}


def edit(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


stage = sys.argv[-1]
assert stage in {'simulate', 'fit', 'build', 'cloth', 'blood', 'verify'}
name = 'physics.py' if stage == 'simulate' else stage+'.py'
path = (BASE if stage == 'blood' else FALL) / name
assert sha(path) == PINNED[name]
source = path.read_text(encoding='utf-8')
source = edit(source, 'H=Path(__file__).absolute().parent', 'H=WORK')
source = source.replace('ART=H.parents[2]', "ART=ROOT/'art'").replace('H.parent/', 'REVIEWS/')
source = source.replace('compress=False', 'compress=True')

if stage == 'simulate':
    # A small eased impact can start the motion. The lead has no recovery or hang.
    source = edit(source, 'GRIP_BREAK=0.3', 'GRIP_BREAK=0.38')
    start = source.index('HAND=18;')
    end = source.index('\n', start)
    source = source[:start]+'LEAN_START=1;LEAN=11;SHOVE=.027;SLUMP_END=.73'+source[end:]
    source = edit(source, 'HIT_AMP=1.0', 'HIT_AMP=.26')
    source = edit(source, '(t-1)/5', '(t-1)/4')
    source = edit(source, '(t-2)/5', '(t-2)/4')
    source = edit(source, '  else:matrix=Matrix(propbase[n])@offsets[n]',
                  "  else:\n   bone='hand_r' if n=='axe' else 'spine_03'\n   matrix=Matrix(lead[int(f*2)]['matrices'][bone])@Matrix(mounts[n])@offsets[n]")
    source = edit(source, 'matrix.translation.y-=(f-(HAND-1))*SHOVE',
                  'matrix.translation.y+=(HAND-f)*SHOVE')
    start = source.index("human_reference='")
    end = source.index("')", start)
    source = source[:start] + ("human_reference='Quaternius CC0 UAL1 Hit_Chest, low-amplitude lead; "
        "connected equipped Bullet ragdoll from frame 6. No authored stand or recovery after handoff") + source[end:]

if stage == 'fit':
    # Preserve the recovered bind calibration and the initial velocities for the fit.
    source = edit(source, 't=i*.5;target=sample(max(HAND,t))', 't=i*.5;target=sample(t)')

if stage == 'build':
    # Complete the grip break in three frames. Preserve the active physics pose
    # through the break itself and avoid the original six-frame early separation.
    source = edit(source, 't<=max(HAND,grip-6)', 't<=max(HAND,grip-3)')
    source = edit(source, '(t-(grip-6))/6', '(t-(grip-3))/3')
    source = edit(source, "'Varangian_Danish_Forward_Fall_R4'", "'Varangian Danish melee early ragdoll R4'")
    source = edit(source, "'Varangian_Danish_Forward_Fall_R4_Axe'", "'Varangian Danish melee early ragdoll R4 axe'")
    # Load the original clothed build source and use the same weighted floor
    # correction, with the early ragdoll arm and leg fit.

if stage == 'cloth':
    # Keep the same cloth settings and run the solve from the new motion.
    source = edit(source, "bpy.ops.wm.save_as_mainfile(filepath=str(H/'R2_Cloth_Authoring.blend'),compress=True);", '')

if stage == 'blood':
    source = edit(source, "R4=REVIEWS/'danish_forward_death_r4'", 'R4=WORK')
    source = edit(source, "out=H/'Varangian_Danish_Melee_Death_Blood_R1.blend'", 'out=CANDIDATE')
    source = edit(source, "(H/'build_checks.json').write_text", "(H/'blood_checks.json').write_text")
    source = source.replace('frame=45', 'frame=POOL').replace('frame=60', 'frame=POOL+15').replace('frame=90','frame=POOL+45')
    source = source.replace('frame=39', 'frame=POOL-6').replace('frame=41', 'frame=POOL-4')
    source = source.replace('grows_frames=[45,90],drops_frame=40', 'grows_frames=[POOL,POOL+45],drops_frame=POOL-5')

if stage == 'verify':
    source = edit(source, "(H/'build_checks.json').read_text()", "(H/'blood_checks.json').read_text()")

if stage == 'simulate':
    assert sha(SOURCE) == SOURCE_HASH and not (WORK/'physics_trajectory.json').exists()
    old = read(FALL/'physics_trajectory.json')
    assert old['release_frame'] == 19 and old['release_frame'] - HAND >= 12
    print('BASELINE_HANDOFF_RED', old['release_frame'], 'expected physics by frame', HAND+1, flush=True)

if stage == 'fit':
    import numpy as np

    physics = read(WORK/'physics_trajectory.json')
    first = HAND - 1
    matrices = {row['frame']:row['matrices'] for row in physics['trajectory']}
    relative = lambda row: np.linalg.inv(row['hand_r']) @ row['axe']
    initial = relative(matrices[first])
    released = next(frame for frame, row in matrices.items()
                    if frame > HAND and np.linalg.norm(relative(row)[:3,3]-initial[:3,3]) > .018)
    write('grip_release.json', dict(frame=released, handoff=physics['release_frame'],
          method='First physical frame with 18 mm of axe displacement relative to the initial right-hand mount'))
    print('PHYSICAL_GRIP_RELEASE', released, flush=True)

namespace = dict(globals())
if stage == 'blood':
    trajectory = read(WORK/'physics_trajectory.json')['trajectory']
    impact = next(row['frame'] for row in trajectory if row['matrices']['Head'][2][3] < .32)
    namespace['POOL'] = max(impact+4, HAND+14)
exec(compile(source, str(path), 'exec'), namespace)

if stage == 'verify':
    from verify_timing import verify

    verify()
