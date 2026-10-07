"""Fresh-open whole-motion contacts and native contact/finger preservation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--step', type=float, default=1)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
frames = np.array(sorted(set(np.arange(1, 144.001, a.step).tolist() + [144.0])))
contact_names = ['mixamorig:' + side + part for side in ('Left', 'Right') for part in ('Hand', 'Foot')]
references = []
bpy.ops.wm.open_mainfile(filepath=str(a.source))
rig = bpy.data.objects['Templar']
finger_names = [b.name for b in rig.pose.bones if 'Hand' in b.name and not b.name.endswith('Hand')]
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        o.hide_viewport = True
        o.hide_set(True)
for frame in frames:
    bpy.context.scene.frame_set(int(frame), subframe=float(frame % 1))
    fit.update()
    references.append(dict(contacts={n: np.array(fit.world(rig, rig.pose.bones[n])) for n in contact_names},
                           fingers={n: np.array(rig.pose.bones[n].matrix_basis) for n in finger_names}))
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
for o in bpy.context.scene.objects:
    o.hide_viewport = False
    o.hide_set(False)
scene = bpy.context.scene
rig = bpy.data.objects['Templar']
carrier = bpy.data.objects['R21 | sheathed longsword carrier']
props = [carrier, *list(carrier.children)]
targets = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and o not in props]
rows = []
max_contacts = max_fingers = 0
minimum_z = 10
max_connections = 0
mouth = Vector((0, 0, max(v.co.z for v in carrier.data.vertices)))
mouths = []
for frame, reference in zip(frames, references):
    scene.frame_set(int(frame), subframe=float(frame % 1))
    fit.update()
    max_contacts = max(max_contacts, max(float(np.abs(np.array(fit.world(rig, rig.pose.bones[n])) - m).max()) for n, m in reference['contacts'].items()))
    max_fingers = max(max_fingers, max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis) - m).max()) for n, m in reference['fingers'].items()))
    for b in rig.pose.bones:
        if b.bone.use_connect:
            max_connections = max(max_connections, (fit.position(rig, b) - fit.position(rig, b.parent, True)).length)
    for side in ('Left', 'Right'):
        for chain in (('Arm', 'ForeArm', 'Hand'), ('UpLeg', 'Leg', 'Foot')):
            for proximal, distal in zip(chain, chain[1:]):
                gap = (fit.position(rig, rig.pose.bones['mixamorig:' + side + proximal], True)
                       - fit.position(rig, rig.pose.bones['mixamorig:' + side + distal])).length
                max_connections = max(max_connections, gap)
    hip = fit.world(rig, rig.pose.bones['mixamorig:Hips'])
    mouths.append(list(hip.inverted() @ carrier.matrix_world @ mouth))
    surfaces = [(o.name, *fit.evaluated(o)) for o in targets]
    hits = {}
    for prop in props:
        pp, pf = fit.evaluated(prop)
        minimum_z = min(minimum_z, min(v.z for v in pp))
        for name, tp, tf in surfaces:
            pairs = fit.crossings(pp, pf, tp, tf)
            if pairs:
                hits[prop.name + ' / ' + name] = len(pairs)
    rows.append(dict(frame=float(frame), contacts=hits))
    if hits or int(frame) % 24 == 0:
        print('CONTACT', float(frame), hits, flush=True)
live = [(o.name, m.name) for o in scene.objects for m in o.modifiers if m.type in ('CLOTH', 'COLLISION') and (m.show_viewport or m.show_render)]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = dict(state='PROPOSED', source_sha256=sha(a.source), candidate_sha256=sha(a.candidate),
              samples=len(rows), step_frames=a.step, contact_transform_max_error=max_contacts,
              original_finger_basis_max_error=max_fingers, connected_joint_max_gap_m=max_connections,
              sword_min_z_m=minimum_z, mouth_hip_max_drift=float(np.ptp(np.array(mouths), axis=0).max()),
              live_simulation=live, contacts=rows,
              limitations=['Surface triangle crossings only; not volumetric/continuous certification',
                           'Does not certify unrelated garment contacts or human anatomy; visual review required'])
a.out.write_text(json.dumps(report, indent=2))
print('CHECK', json.dumps({k: v for k, v in report.items() if k != 'contacts'}), flush=True)
