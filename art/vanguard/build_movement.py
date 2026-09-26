"""Append one two-kit Vanguard gait to Vanguard_Actions.blend (walk or run)."""
import json
import math
import sys
from pathlib import Path

from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_common as c
import b2_common as b2

kind = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'walk'
assert kind in ('walk', 'run')
source = ('local', 'Byzantine_Walk_Carry') if kind == 'walk' else ('UAL1', 'Run_Loop')
ctx = c.b1.Ctx()
assert ctx.uniform
action, first, last = ((c.bpy.data.actions[source[1]],0.0,32.0) if source[0]=='local'
                       else ctx.retarget(*source))
times = [first + (last-first)*i/32 for i in range(32)]
donor = c.b1.sample(ctx, action, times)
ref = donor[c.b1.closest_to_mean(donor)]
keep = {'core':1.0, 'legs':1.0, 'spine':1.0, 'neck':1.0,
        'arm_r':0.13 if kind == 'walk' else 0.17,
        'arm_l':0.13 if kind == 'walk' else 0.12}
result = {'state':kind, 'source':list(source),
          'carrier':{'facings':8,'primary_phases':16,'inbetweens':16,
                     'primary_updates':2 if kind=='walk' else 1,
                     'inbetween_review_updates':1,
                     'run_cadence_note':'run cadence unresolved offline' if kind=='run' else None},
          'kits':{}}
for kit in ('javelin', 'sword'):
    guard = c.guard_pose(ctx, kit)
    posture = {n: (guard[n][0] if c.b1.REGION[n].startswith('arm_') else ref[n][0]).copy()
               for n in c.b1.BODY}
    loc = {n: ref[n][1].copy() for n in c.b1.MOVE}
    layered = [c.b1.layer(p, ref, posture, keep, loc) for p in donor]
    step = c.speed(ctx, layered, 0.03 if kind == 'run' else 0.025)
    locked, foot = c.b1.lock_feet(ctx, layered, step_world=(0.0,step,0.0), cyclic=True,
                                 plant_height=0.03 if kind == 'run' else 0.025,
                                 plant_speed=0.035 if kind == 'run' else 0.018, ease=3)
    smoothed = c.smooth_arm_loop(locked)
    for i, pose in enumerate(smoothed):
        wave = math.sin(2*math.pi*i/32)
        for bone, share in (('upperarm_r',1.0),('upperarm_l',-0.8)):
            q, xyz = pose[bone]
            pose[bone] = (Quaternion((0,0,1), math.radians(1.4*share*wave)) @ q, xyz)
    # The calibrated grip keeps its wrist channel; sword/javelin angles come
    # from the elbow and shoulder rather than from bending the hand.
    for pose in smoothed:
        pose['hand_r'] = (b2.WRIST_STRAIGHT.copy(), pose['hand_r'][1].copy())
    name = f'Vanguard_{kind.capitalize()}_{kit.capitalize()}'
    for suffix in ('', '_Javelin_Path'):
        old = c.bpy.data.actions.get(name+suffix)
        if old: c.bpy.data.actions.remove(old)
    c.write_body(ctx, name, smoothed)
    if kit == 'javelin':
        c.socket_path(ctx, smoothed, f'{name}_Javelin_Path')
    result['kits'][kit] = {'action':name, 'slots': ('0-127 + x' if kit=='javelin' else '128-255 + x')
                            if kind=='walk' else ('256-383 + x' if kit=='javelin' else '384-511 + x'),
                            'primary_phase_frames':list(range(1,32,2)),
                            'inbetween_frames':list(range(2,33,2)),
                            'source_frames':[round(t,3) for t in times],
                            'metrics':c.report_pose(ctx, smoothed, foot),
                            'stride_m':round(step*32,3)}
    print('GAIT_KIT',kit,json.dumps(result['kits'][kit]['metrics']))

c.ac.play(c.RIG,c.bpy.data.actions[f'Vanguard_{kind.capitalize()}_Javelin'])
c.ac.play(c.JAVELIN,c.bpy.data.actions[f'Vanguard_{kind.capitalize()}_Javelin_Javelin_Path'])
c.bpy.context.scene.frame_set(1)
c.gear('javelin')
out = c.HERE / f'{kind}_report.json'
c.backup(out)
out.write_text(json.dumps(result,indent=2),encoding='utf8')
blend = c.HERE / 'Vanguard_Actions.blend'
c.backup(blend)
c.bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
print('SAVED',blend)
