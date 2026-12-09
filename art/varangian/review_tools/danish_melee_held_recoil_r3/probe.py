"""Compare opening recoil directions against both native joint guards."""
from pathlib import Path

path = Path(__file__).with_name('fit.py')
scope = {'__file__': str(path)}
source = path.read_text(encoding='utf-8').split('pose = {}', 1)[0]
exec(source.replace(' and not CANDIDATE.exists()', ''), scope)
scene, rig, limbs, solve, Matrix, Euler, Vector, radians = (
    scope[key] for key in ('scene','rig','limbs','solve_arm','Matrix','Euler','Vector','radians'))
from bpy import context

directions = {
    'dip': (0,0,-.08,0,0,0),
    'pull': (0,.07,0,0,0,0),
    'push': (0,-.07,0,0,0,0),
    'left': (-.07,0,0,0,0,0),
    'right': (.07,0,0,0,0,0),
    'pitch_up': (0,0,0,10,0,0),
    'pitch_down': (0,0,0,-10,0,0),
    'roll_in': (0,0,0,0,10,0),
    'roll_out': (0,0,0,0,-10,0),
    'pull_dip': (0,.055,-.075,0,0,0),
    'hit': (.017,.055,-.075,2,-6,-2),
    'yield': (-.018,.060,-.095,4,-7,2),
}
for time in (2,6,13,17,21):
    scene.frame_set(time)
    context.view_layer.update()
    world = rig.matrix_world.copy()
    hands = {side: rig.pose.bones['hand_'+side].matrix.copy() for side in 'rl'}
    pivot = sum((world @ bone.translation for bone in hands.values()), Vector()) / 2
    for name, (x,y,z,rx,ry,rz) in directions.items():
        delta = (Matrix.Translation(pivot+Vector((x,y,z))) @
                 Euler(tuple(radians(a) for a in (rx,ry,rz))).to_matrix().to_4x4() @ Matrix.Translation(-pivot))
        print(time, name, [(side,round(p*1000,2),round(a,2)) for side,limb in limbs.items()
                          for _,p,a in (solve(limb,side,world.inverted()@delta@world@hands[side]),)],flush=True)
