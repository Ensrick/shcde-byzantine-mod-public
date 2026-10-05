"""Inspect native standing horse poses against the newly observed shield contact."""
import sys, json
from pathlib import Path
import bpy
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_stationary_bank_r88 as bank
base, c = bank.base, bank.c
OUT = bank.OUT / 'diagnosis'
CASES = [('forward', bank.forward, 2.10), ('front_right', bank.front_right, 32/30),
         ('right', bank.right, 31/30)]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = bank.forward.setup()
    results, fitted = [], {}
    # Choose only existing native idle poses; never move a horse body/head mesh
    # independently, float the seated rider or change accepted upper actions.
    for index in (0, 4, 8, 12, 16, 20, 24, 28):
        low = bank.forward.r28.synchronize_seat(s['stage'],
            {**s['idle'][index], 'pose': s['idle'][index]['pose'].clone(), 'reins': []})
        low['action'] = 'R88_diagnostic_native_idle'
        for name, edit, t in CASES:
            up = edit.upper(s, t)
            frame, carry = edit.combine(s, up, low)
            bow, fitting = edit.apply(s, frame)
            row = edit.check(s, up, low, frame, carry, bow, fitting)
            row.update(idle_index=index, aim=name)
            results.append(row)
            fitted[index, name] = frame
        print('## R88 horse probe', index,
            [(r['aim'], r['shield_contacts']['horse']) for r in results if r['idle_index'] == index], flush=True)
    scores = {i:sum(r['shield_contacts']['horse'] for r in results if r['idle_index']==i)
              for i in (0, 4, 8, 12, 16, 20, 24, 28)}
    best = min(scores, key=scores.get)
    base.rs.setup_render(base.CFG, 8)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    bpy.context.scene.cycles.device='GPU'
    cam=base.hc.gk.ensure_camera('R88_stationary_contact_diagnosis')
    frames = {}
    for index in sorted({0, best}):
        for name, edit, t in CASES:
            frame = fitted[index, name]
            edit.apply(s, frame)
            for view, direction in {'side':(-1,0,-.12),'game':(0,.866,-.5)}.items():
                path = OUT / f'idle{index:02d}_{name}_{view}.png'
                base.hc.gk.aim_camera(cam, Vector((0,0,1.55)), Vector(direction), 4.25)
                base.hc.gk.render_png(cam, path, (672,672))
                frames[path.name]=base.sha(path)
    (OUT / 'native_idle_probe.json').write_text(json.dumps(dict(
        source_sha256={str(Path(__file__)):base.sha(Path(__file__)),str(Path(bank.__file__)):base.sha(Path(bank.__file__))},
        checks=results, scores=scores, best_native_idle_index=best,
        frames=frames, candidate_only=True, author_review='pending', installed=False),indent=2))
    print('## R88 native idle candidate',best,'score',scores[best],flush=True)

if __name__=='__main__':
    main()
