"""Sol's eight placeholder wearables on the uniform-scale shared body.

Only this local module changes appearance. The shared rig, frame manifests, gear-kit
implementation, and Hoplite source remain read-only.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / 'tools'))
import anim_cookbook as ac
import gear_kit as gk

RIG = 'Shared_Humanoid_CC0_Rig'
UNITS = ('Hoplite', 'Vanguard', 'Sentinel', 'Cataphract', 'Varangian',
         'Fire_Siphoner', 'Icon_Bearer', 'Border_Rider')
ARMOR = ('Vanguard', 'Cataphract', 'Varangian', 'Fire_Siphoner')
COLORS = {
    'Vanguard': (0.64, 0.70, 0.75, 1),
    'Cataphract': (0.35, 0.40, 0.45, 1),
    'Varangian': (0.43, 0.48, 0.53, 1),
    'Fire_Siphoner': (0.72, 0.52, 0.17, 1),
}


def backup(path):
    path = Path(path)
    if not path.exists():
        return
    n = 1
    while path.with_name(path.name + f'.bak.v{n}').exists():
        n += 1
    path.rename(path.with_name(path.name + f'.bak.v{n}'))


def material(name, rgba, metallic=0.0, roughness=0.7):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    return m


def recolor(obj, slot, mat):
    obj.data = obj.data.copy()
    obj.data.materials[slot] = mat


def hide(obj):
    obj.hide_render = True
    obj.hide_viewport = True


def hide_original_props():
    for name in ('Byzantine_Right_Hand_Spear', 'Byzantine_Left_Forearm_Shield',
                 'Shield_Leather_Forearm_Band', 'Shield_Band_upper_Rivet',
                 'Shield_Band_lower_Rivet'):
        hide(bpy.data.objects[name])


def mesh_box(verts, faces, mats, x0, x1, y0, y1, z0, z1, mid=0):
    idx = len(verts)
    verts.extend(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                  (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)))
    fs = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
          (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5))
    faces.extend(tuple(idx + j for j in f) for f in fs)
    mats.extend([mid] * 6)


def lamellar(rig, color):
    """Fitted torso-to-hip coat with nine rows of raised metal plates."""
    sources = [bpy.data.objects['Male_Peasant_Body']]
    z0, z1, step = 0.84, 1.38, 0.02
    coat = gk.shell_garment('Sol_Lamellar_Coat', sources, rig,
                            (z0, z1), offset=0.018, ring_step=step,
                            radii=(0.235, 0.210), center=(0.0, 0.010),
                            slit_below=None, smooth_iterations=2)
    coat.data.materials.append(material('Sol_Lamellar_Undercoat',
                                        tuple(c * 0.42 for c in color[:3]) + (1,),
                                        0.28, 0.72))
    gk.ensure_skinned(coat, rig)
    coat_inf, coat_err = gk.transfer_weights(coat, sources)
    # Dark gaps around broad plates survive at native game resolution.
    rings = int(round((z1 - z0) / step)) + 1
    sectors = 40
    assert len(coat.data.vertices) == rings * sectors
    verts, faces, mats = [], [], []
    def surface(r, j):
        ri = min(rings-2, int(math.floor(r)))
        rt = r-ri
        ji = int(math.floor(j)) % sectors
        jt = j-math.floor(j)
        a = coat.data.vertices[ri*sectors+ji].co.lerp(
            coat.data.vertices[ri*sectors+(ji+1)%sectors].co, jt)
        b = coat.data.vertices[(ri+1)*sectors+ji].co.lerp(
            coat.data.vertices[(ri+1)*sectors+(ji+1)%sectors].co, jt)
        return a.lerp(b, rt)
    for row in range(9):
        r0 = row * 3
        r1 = r0 + 3
        for col in range(10):
            j0 = col * 4 + (2 if row % 2 else 0)
            idx = len(verts)
            for ring in (r0+0.35, r1-0.35):
                for j, lift in ((j0+0.35,0.010),(j0+2,0.016),(j0+3.65,0.010)):
                    p = surface(ring, j)
                    radial = Vector((p.x, p.y - 0.010, 0)).normalized()
                    p += radial * lift
                    verts.append(tuple(p))
            faces.extend(((idx+0, idx+1, idx+4, idx+3),
                          (idx+1, idx+2, idx+5, idx+4)))
            mats.extend((row % 2,) * 2)
    me = bpy.data.meshes.new('Sol_Lamellar_Plates_Mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new('Sol_Lamellar_Plates', me)
    bpy.context.collection.objects.link(obj)
    light = tuple(min(1, c * 1.18) for c in color[:3]) + (1,)
    dark = tuple(c * 0.91 for c in color[:3]) + (1,)
    obj.data.materials.append(material('Sol_Lamellar_Light', light, 0.83, 0.3))
    obj.data.materials.append(material('Sol_Lamellar_Dark', dark, 0.80, 0.36))
    for p, mi in zip(me.polygons, mats):
        p.material_index = mi
    gk.ensure_skinned(obj, rig)
    influences, error = gk.transfer_weights(obj, [coat])
    assert max(influences, coat_inf) <= 4 and max(error, coat_err) < 1e-5
    return obj, max(influences, coat_inf), max(error, coat_err)


def make_curtain(rig):
    """Extended mail aventail under the Varangian helmet, open across the face."""
    verts, faces = [], []
    # Behind the cheeks and around the neck; face remains clear.
    steps = 18
    angles = [math.radians(30 + 300 * i / steps) for i in range(steps + 1)]
    for a in angles:
        x, y = 0.154 * math.cos(a), 0.144 * math.sin(a)
        verts.extend(((x, y, 1.490), (x * 1.07, y * 1.09, 1.345)))
    for i in range(steps):
        faces.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    me = bpy.data.meshes.new('Sol_Varangian_Aventail_Mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new('Sol_Varangian_Aventail', me)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material('Sol_Aventail_Mail', (0.27, 0.31, 0.34, 1), 0.72, 0.5))
    gk.ensure_skinned(obj, rig)
    obj.vertex_groups.new(name='Head').add(list(range(len(verts))), 1, 'REPLACE')
    return obj


def make_cap(rig, name, color):
    # A soft eight-panel cap, plain cloth so the light rider stays unarmoured.
    verts = [(0, 0, 1.664)]
    for z, r in ((1.637, 0.090), (1.585, 0.136), (1.548, 0.135)):
        for i in range(12):
            a = 2 * math.pi * i / 12
            verts.append((r*math.cos(a), r*math.sin(a), z))
    faces = []
    for i in range(12):
        faces.append((0, 1+i, 1+(i+1)%12))
    for row in range(2):
        a = 1 + row*12
        b = a + 12
        for i in range(12):
            faces.append((a+i, b+i, b+(i+1)%12, a+(i+1)%12))
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material(name + '_Cloth', color, 0.0, 0.9))
    gk.ensure_skinned(obj, rig)
    obj.vertex_groups.new(name='Head').add(list(range(len(verts))), 1, 'REPLACE')
    return obj


def big_gloves(rig):
    obj = bpy.data.objects['Male_Peasant_Arms']
    obj.data = obj.data.copy()
    centers = {s: rig.pose.bones['hand_' + s].head.copy() for s in 'lr'}
    groups = {g.index: g.name for g in obj.vertex_groups}
    scores = {}
    enlarged = 0
    for v in obj.data.vertices:
        hand = {}
        for s in 'lr':
            hand[s] = sum(g.weight for g in v.groups if groups[g.group] == 'hand_' + s or
                          groups[g.group].endswith('_' + s) and groups[g.group].split('_')[0] in
                          ('thumb', 'index', 'middle', 'ring', 'pinky'))
        s = max(hand, key=hand.get)
        score = min(1.0, hand[s])
        scores[v.index] = score
        if score > 0.05:
            center = centers[s]
            v.co = center + (v.co - center) * (1.0 + 0.10 * score)
            enlarged += 1
    glove = material('Sol_Fire_Gloves_Deep_Brown', (0.19, 0.075, 0.035, 1), 0.0, 0.9)
    obj.data.materials.append(glove)
    idx = len(obj.data.materials) - 1
    faces = 0
    for p in obj.data.polygons:
        if sum(scores[i] for i in p.vertices) / len(p.vertices) > 0.53:
            p.material_index = idx
            faces += 1
    return enlarged, faces


def apply_outfit(unit):
    assert unit in UNITS, unit
    rig = bpy.data.objects[RIG]
    if unit != 'Hoplite':
        hide_original_props()
    if unit in ARMOR:
        color = COLORS[unit]
        cuirass = bpy.data.objects['Byzantine_Quilted_Cuirass']
        hide(cuirass)
        for side in ('L', 'R'):
            sleeve = bpy.data.objects['Byzantine_Padded_Sleeve_' + side]
            sleeve.data = sleeve.data.copy()
            guard = material('Sol_' + unit + '_Shoulder_' + side,
                             tuple(c * 0.86 for c in color[:3]) + (1,), 0.74, 0.34)
            sleeve.data.materials.append(guard)
            guard_slot = len(sleeve.data.materials) - 1
            for face in sleeve.data.polygons:
                if sum(sleeve.data.vertices[i].co.z for i in face.vertices) / len(face.vertices) > 1.32:
                    face.material_index = guard_slot
        helmet = bpy.data.objects['Byzantine_Fitted_Helmet']
        recolor(helmet, 0, material('Sol_' + unit + '_Helmet', color, 0.88, 0.26))
        lam, influences, error = lamellar(rig, color)
        note = {'lamellar_plates': len(lam.data.polygons) // 2,
                'weight_influences_max': influences, 'weight_sum_error_max': error}
        if unit == 'Varangian':
            # The base fitted helmet already has a textured mail skirt on its
            # sides and back. It reads more clearly than a plain added shell.
            note['helmet_mail_aventail'] = 'existing fitted helmet mail skirt'
        if unit == 'Fire_Siphoner':
            count, faces = big_gloves(rig)
            note['glove_vertices_scaled'] = count
            note['glove_faces_colored'] = faces
        return note
    if unit == 'Border_Rider':
        for n in ('Byzantine_Quilted_Cuirass', 'Byzantine_Fitted_Helmet',
                  'Byzantine_Mail_Gorget', 'Byzantine_Mail_Front_Slit_Liner',
                  'Byzantine_Padded_Sleeve_L', 'Byzantine_Padded_Sleeve_R'):
            hide(bpy.data.objects[n])
        make_cap(rig, 'Sol_Border_Rider_Felt_Cap', (0.35, 0.25, 0.15, 1))
        return {'armor': 0, 'shield': 0, 'cloth_cap': True}
    if unit == 'Icon_Bearer':
        hide(bpy.data.objects['Byzantine_Quilted_Cuirass'])
        hide(bpy.data.objects['Byzantine_Fitted_Helmet'])
        body = bpy.data.objects['Male_Peasant_Body']
        recolor(body, 0, material('Sol_Icon_Bearer_Tunic', (0.19, 0.26, 0.33, 1), 0, 0.92))
        make_cap(rig, 'Sol_Icon_Bearer_Cap', (0.45, 0.37, 0.24, 1))
        return {'simple_cloth': True, 'cloth_cap': True}
    return {'matches_hoplite_wearables': True}


def retarget_idle():
    """Real full-body CC0 idle, world retargeted and layered over upright rest."""
    rig = bpy.data.objects[RIG]
    src = ART / 'shared_humanoid' / 'assets' / 'UAL2_Standard.glb'
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(src))
    new = set(bpy.data.objects) - old
    donor = next(o for o in new if o.type == 'ARMATURE')
    source_action = bpy.data.actions['Idle_Shield_Loop']
    ac.play(donor, source_action)
    first, last = (int(round(f)) for f in source_action.frame_range)
    raw = ac.retarget_action(donor, rig, range(first, last + 1), 'Sol_Outfit_Idle_UAL2_Raw')
    for obj in new:
        bpy.data.objects.remove(obj, do_unlink=True)
    ac.play(rig, raw)
    frames = []
    finger_prefix = ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
    bones = [p.name for p in rig.pose.bones if not p.name.startswith(finger_prefix)]
    for f in range(first, last + 1):
        bpy.context.scene.frame_set(f)
        frames.append({n: (rig.pose.bones[n].rotation_quaternion.copy(),
                           rig.pose.bones[n].location.copy()) for n in bones})
    ref = frames[0]
    keys = {}
    previous = {}
    identity = Quaternion((1, 0, 0, 0))
    for f, pose in zip(range(first, last + 1), frames):
        for n in bones:
            if n in ('root', 'pelvis'):
                keep = 0.25
            elif n.startswith(('spine_', 'neck_', 'Head')):
                keep = 0.45
            elif n.startswith(('thigh_', 'calf_', 'foot_', 'ball_')):
                keep = 0.35
            else:
                keep = 0.55
            q = ac.layered_rotation(identity, ref[n][0], pose[n][0], keep)
            if n in previous and previous[n].dot(q) < 0:
                q.negate()
            previous[n] = q
            path = f'pose.bones["{n}"].rotation_quaternion'
            for i in range(4):
                keys.setdefault((path, i), []).extend((f, q[i]))
            if n in ('root', 'pelvis'):
                loc = ac.layered_location((0, 0, 0), ref[n][1], pose[n][1], keep)
                path = f'pose.bones["{n}"].location'
                for i in range(3):
                    keys.setdefault((path, i), []).extend((f, loc[i]))
    action = ac.write_keys('Sol_Outfit_Idle_UAL2_Upright', rig, keys)
    action.use_fake_user = True
    bpy.context.scene.frame_set(first)
    return action, first, last


def build(unit):
    note = apply_outfit(unit)
    action, first, last = retarget_idle()
    path = HERE / f'outfit_{unit.lower()}.blend'
    backup(path)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print('OUTFIT', unit, 'SAVED', str(path), 'MOTION', action.name, first, last,
          'METRICS', json.dumps(note, sort_keys=True))
    return path
