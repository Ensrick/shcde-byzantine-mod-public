"""R51c step 1: Mameluke-side investigation record + the FITTED barding surface per gallop phase.

Author (2026-10-06): "The parts of the horse armor fastened to surfaces tightly don't need physics. The neck part is
clipping through the horses neck. It shouldn't even have physics there ..."

In the Border Rider scene (mameluke_scene.build + fix_bindings(): the R6/R7 shrinkwrap collider, the R15 front driver
and the reins' horse copy now follow the scene's galloping AnimalArmature), per gallop phase t = i*0.8/32 with the same
held upper body as capture.py:
  fitted_<armour>: R6/R7 exactly as their own stack evaluates them (original skin weights, MASK, ARMATURE, SHRINKWRAP;
                   SUBSURF/SOLIDIFY off as in capture.py), the tightly fitted surface that gets no physics in R51c;
  measure_common.record: pelvis / foot / ball heads, greave+boot mesh, R6 tack, horse bone heads and Torso2 frame.
Also: original vertex-group weights of the evaluated R6/R7 (same vertex order as capture.py's cloth_ arrays) and the
horse body's leg-region vertices (R53 render.py rule). No trunk skin is installed here.
Outputs: D:/.../design_r51/capture_fitted.npz, investigate/mameluke_gallop.npz; capture_fitted_receipt.json here.
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend <BR reference scene> -Script <this> -Tag claude_mameluke_r51_fitted -TimeoutSec 2400
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
import bpy
import numpy as np
import mameluke_scene as ms
import measure_common as mc

W = Path('D:/CodexArt/shcde-mameluke-design/design_r51'); (W / 'investigate').mkdir(parents=True, exist_ok=True)
receipt = json.loads((HERE / 'capture_receipt.json').read_text())
UPPER_T = float(receipt['upper'].split('(s, ')[1].split(')')[0])
ARMOR = receipt['armor']
cap = np.load(W / 'capture.npz')
m = ms.build(receipt['variant'])
by, rig, horse = m['by_name'], m['rig'], m['horse']
bindings = m['fix_bindings']()
print('## bindings fixed', json.dumps(bindings), flush=True)
armor = {n: by[n] for n in ARMOR}
for ob in armor.values():
    for x in ob.modifiers:
        if x.type in ('SUBSURF', 'SOLIDIFY'): x.show_viewport = False


def pose(phase):
    m['pose'](phase * .8 / 32, 'riding', upper_t=UPPER_T)


fitted = {n: [] for n in ARMOR}
data, names = mc.record(pose, range(32), rig, horse, by['Cataphract_R6_Original_Straps_Stirrups'],
                        by['Cataphract_Varangian_Bracers_Greaves_Boots_R2'],
                        extra={'fitted_' + n: (lambda ob=ob: mc.evaluated(ob)) for n, ob in armor.items()})
for n in ARMOR:
    assert data['fitted_' + n].shape == cap['cloth_' + n].shape, (n, data['fitted_' + n].shape, cap['cloth_' + n].shape)
# Original group weights on the evaluated (masked) vertices, in the same order as the capture.
weights = {}
dg = bpy.context.evaluated_depsgraph_get()
for n, ob in armor.items():
    e = ob.evaluated_get(dg); me = e.to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    gnames = [g.name for g in ob.vertex_groups]
    for gi, gname in enumerate(gnames):
        w = np.zeros(len(me.vertices))
        for v in me.vertices:
            for g in v.groups:
                if g.group == gi: w[v.index] = g.weight
        weights[f'w_{n.split("_")[1]}_{gname}'] = w
    e.to_mesh_clear()
body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
legs = {g.index for g in body.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
leg_vertices = np.array([v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in legs) > .5])
np.savez_compressed(W / 'capture_fitted.npz', **{'fitted_' + n: data['fitted_' + n] for n in ARMOR}, **weights, horse_leg_vertices=leg_vertices)
np.savez_compressed(W / 'investigate' / 'mameluke_gallop.npz', **{k: v for k, v in data.items() if not k.startswith('fitted_')})
info = {'bindings_fixed': bindings, 'horse_bones': names, 'upper_t': UPPER_T, 'horse_leg_vertices': int(len(leg_vertices)),
        'fitted_vs_trunk_capture_max_mm': {n: float(np.linalg.norm(data['fitted_' + n] - cap['cloth_' + n], axis=2).max() * 1000) for n in ARMOR},
        'groups': sorted({k.split('_', 2)[2] for k in weights}),
        'tack': {'parent': by['Cataphract_R6_Original_Straps_Stirrups'].parent.name if by['Cataphract_R6_Original_Straps_Stirrups'].parent else None,
                 'modifiers': [(x.type, getattr(x, 'object', None) and x.object.name) for x in by['Cataphract_R6_Original_Straps_Stirrups'].modifiers]}}
assert ms.sha(ms.MAM) == ms.MAM_SHA
(HERE / 'capture_fitted_receipt.json').write_text(json.dumps(info, indent=1))
print('## fitted capture saved', json.dumps({k: info[k] for k in ('horse_leg_vertices', 'fitted_vs_trunk_capture_max_mm', 'tack')}), flush=True)
