"""R51 probe: how the appended R6/R7 barding's hidden dependencies behave in the Border Rider scene.

R6/R7 evaluate MASK -> ARMATURE -> SUBSURF -> SHRINKWRAP('Kenchoo_Barding_Collider', group Full_upper_barding) ->
SOLIDIFY. R50 appends R6/R7 but not the shrinkwrap target, nor the R15 trims' 'Cataphract_R15_Unthickened_Front_Driver'.
This records which objects those modifiers now reference, whether those follow the scene's AnimalArmature, and how far
the barding surface is from where the Cataphract recipe expects it (capture-style evaluation, SUBSURF/SOLIDIFY off),
at the standing reference pose and at gallop phase 8. Read-only; writes scene_probe.json next to this file.
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
import mameluke_scene as ms

m = ms.build('lance')
by, horse = m['by_name'], m['horse']
scene = bpy.context.scene
ARMOR = ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']


def arm_of(o):
    return [(x.name, x.object.name if x.object else None) for x in o.modifiers if x.type == 'ARMATURE']


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear(); return q


report = {'scene_objects_named_barding_collider': [o.name for o in scene.objects if 'Barding_Collider' in o.name],
          'all_barding_collider_datablocks': [o.name for o in bpy.data.objects if 'Barding_Collider' in o.name],
          'front_driver_datablocks': [o.name for o in bpy.data.objects if 'Front_Driver' in o.name],
          'horse_armatures': [o.name for o in bpy.data.objects if o.type == 'ARMATURE' and 'Torso2' in o.data.bones],
          'armor': {}, 'trims': {}}
for o in bpy.data.objects:
    if 'Barding_Collider' in o.name or 'Front_Driver' in o.name:
        report.setdefault('dependency_objects', {})[o.name] = {
            'in_scene': o.name in scene.objects, 'parent': o.parent.name if o.parent else None, 'armature_modifiers': arm_of(o),
            'modifiers': [(x.type, x.name, getattr(x, 'target', None) and x.target.name) for x in o.modifiers],
            'vertices': len(o.data.vertices) if o.type == 'MESH' else None, 'hide_render': o.hide_render}
for n in ARMOR:
    ob = by[n]
    report['armor'][n] = {'object': ob.name, 'armature_modifiers': arm_of(ob),
                          'shrinkwrap_targets': [(x.name, x.target.name if x.target else None, x.target.name in scene.objects if x.target else None) for x in ob.modifiers if x.type == 'SHRINKWRAP']}
for o in m['loaded']:
    sd = [x for x in o.modifiers if x.type == 'SURFACE_DEFORM' and x.target]
    if sd: report['trims'][o.name] = [(x.target.name, x.target.name in scene.objects, arm_of(x.target)) for x in sd]
# Body collider in this scene vs the Cataphract capture (7422 vertices, leg groups)
body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
legs = {g.index for g in body.vertex_groups if 'Leg' in g.name or 'Shoulder' in g.name or g.name.startswith('FF')}
report['horse_body'] = {'armature_modifiers': arm_of(body), 'evaluated_vertices': len(evaluated(body)),
                        'leg_vertices': sum(1 for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in legs) > .5)}
# Shrinkwrap-on vs shrinkwrap-off barding surface (SUBSURF/SOLIDIFY off, as capture.py evaluates), standing and gallop
for o in ARMOR:
    for x in by[o].modifiers:
        if x.type in ('SUBSURF', 'SOLIDIFY'): x.show_viewport = False
for label, t in (('standing', None), ('gallop_phase_08', 8 * .025)):
    if t is not None: m['pose'](t, 'riding', upper_t=0.)
    row = {}
    for n in ARMOR:
        ob = by[n]; sw = [x for x in ob.modifiers if x.type == 'SHRINKWRAP']
        on = evaluated(ob)
        for x in sw: x.show_viewport = False
        off = evaluated(ob)
        for x in sw: x.show_viewport = True
        row[n] = {'vertices': len(on), 'bbox': [on.min(0).round(4).tolist(), on.max(0).round(4).tolist()],
                  'shrinkwrap_effect_max_mm': float(np.linalg.norm(on - off, axis=1).max() * 1000) if on.shape == off.shape else None}
    report[label] = row
(HERE / 'scene_probe.json').write_text(json.dumps(report, indent=1))
print('## probe', json.dumps(report), flush=True)
