"""Private eight-aim adaptation. Existing donor motion stays immutable."""
from pathlib import Path
import sys, json
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
OUT = Path('D:/CodexArt/shcde-mameluke-design/design_r57')
OUT.mkdir(parents=True, exist_ok=True)


def build(receipt_path=None):
    src = HERE.parent / 'design_r52/render.py'
    code = src.read_text().split('checks=[]')[0]
    receipt_path = receipt_path or HERE/'setup_receipt.json'
    code = code.replace("H/'render_setup_receipt.json'", f"Path({receipt_path.as_posix()!r})")
    r52 = {'__file__': str(src), '__name__': '__main__'}
    exec(compile(code, str(src), 'exec'), r52)
    g = r52['g']; m = g['m']; s = m['s']; forward = m['forward']
    import render_stationary_bank_r88 as bank
    rows = json.loads((bank.c.OUT / 'fit_probe.json').read_text())
    frames = []
    for j in range(32):
        f, _ = bank.rear.source.old.apply(s, j, rows)
        frames.append(bank.rear.approved.cache_source(s, bank.rear.source.correct(s, f)))
    s['rear_curve'] = bank.rear.approved.PoseCurve(frames)

    with bpy.data.libraries.load('D:/CodexArt/shcde-mameluke-design/design_r56/Saddle_Coverage_Underlap_R56.blend', link=False) as (a, b):
        b.objects = ['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
    patch = b.objects[0]; g['scene'].collection.objects.link(patch)
    patch.parent = None; patch.matrix_world = Matrix.Identity(4)
    torso0 = np.load('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz')['torso2'][0]
    torso0_inv = np.linalg.inv(torso0)
    angles = np.linspace(-.86, .86, 49); ys = np.linspace(-.155, .34, 41)
    body = g['horse_mesh']

    def update_patch():
        q, triangles = g['surface'](body)
        tree = BVHTree.FromPolygons([Vector(v) for v in q], triangles, all_triangles=True)
        tr = np.array(m['horse'].matrix_world @ m['horse'].pose.bones['Torso2'].matrix) @ torso0_inv
        positions = []
        for y in ys:
            center = (tr @ np.array((.015, y, 1.02, 1)))[:3]
            for angle in angles:
                direction = tr[:3,:3] @ np.array((np.sin(angle), 0, np.cos(angle)))
                direction /= np.linalg.norm(direction)
                hit = tree.ray_cast(Vector(center + direction*2), Vector(-direction))
                assert hit[0] is not None, ('Underlap missed horse', y, angle)
                positions.append(np.array(hit[0]) + direction*.032)
        positions = np.asarray(positions)
        patch.data.vertices.foreach_set('co', positions.ravel()); patch.data.update()
        return positions

    # Riding uses exactly the author-selected R51j/R52 cache. Standing uses
    # the original R42 horse-bound panels on native idle16, never a gallop
    # cache on a different horse pose. Capture the stationary gear only once.
    g['state'](False); m['pose'](0, 'stationary'); g['stirrup_update']()
    static = []
    # Native tails/edges are already fitted in this original stationary rig.
    replacements = [g['by'][n] for n in g['ARMOR']] + g['OLD_TRIMS']
    for ob in dict.fromkeys(replacements):
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(ev.matrix_world)
        cp = bpy.data.objects.new('R57_Standing_'+ob.name, me); g['scene'].collection.objects.link(cp)
        for i, slot in enumerate(ob.material_slots):
            if i < len(me.materials): me.materials[i] = slot.material
        cp.hide_render = True; static.append(cp)
    stationary_hidden = set(replacements)
    print('## R57 stationary surfaces', [(o.name,len(o.data.vertices)) for o in static], flush=True)

    def pose(aim, t, mode, upper_override=None):
        name, degrees, edit, _ = bank.AIMS[aim]
        # Tail ribbons are selected in the R52 state closure before each pose.
        g['TAIL']['Cataphract_R12_Leather_Tail_Parting_Edges'] = (r52['trim'], r52['candidate'])
        g['state'](mode == 'riding')
        r52['old'].hide_render = True
        r52['trim'].hide_render = mode != 'riding'
        for ob in static: ob.hide_render = mode != 'stationary'
        if mode == 'stationary':
            m['extra_hidden'].update(stationary_hidden)
            m['extra_hidden'].add(g['tack'])
            g['rehung'].hide_render = False
        up = upper_override if upper_override is not None else edit.upper(s,t)
        low = m['stand'] if mode == 'stationary' else forward.lower(s,t,0)
        # Direction adapters add diagnostic metadata around the same core
        # composition. Cached whole poses use the core directly; validate
        # equivalence against each original adapter before relying on replay.
        frame, carry = (forward.combine(s,up,low) if upper_override is not None else edit.combine(s,up,low))
        bow, fitting = forward.apply(s,frame)
        m['enforce'](); m['carry'](); bpy.context.view_layer.update()
        if mode == 'riding':
            phase = (t % .8)*40
            g['set_barding'](phase)
            i = int(np.floor(phase))%32; u = phase-np.floor(phase)
            q = r52['candidate'][i]*(1-u)+r52['candidate'][i+1]*u
            r52['trim'].data.vertices.foreach_set('co',q.ravel());r52['trim'].data.update()
        else: g['stirrup_update']()
        update_patch(); bpy.context.view_layer.update()
        return up, low, frame, carry, bow, fitting

    # The appended patch is an actual live pose dependency. Compare the
    # integer gallop samples against the exact approved native R56 geometry.
    expected = np.load('D:/CodexArt/shcde-mameluke-design/design_r56/saddle_coverage.npz')['positions']
    errors=[]
    for phase in range(32):
        pose(0,phase*.8/32,'riding')
        q=np.array([v.co[:] for v in patch.data.vertices])
        errors.append(float(np.max(np.abs(q-expected[phase]))))
    print('## R57 live underlap reproduction max error',max(errors),flush=True)
    assert max(errors)<2e-5, ('R56 live fit regression', max(errors))
    return dict(g=g,r52=r52,m=m,s=s,bank=bank,forward=forward,pose=pose,patch=patch,static=static,underlap_errors=errors)
