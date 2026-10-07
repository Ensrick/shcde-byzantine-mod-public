"""Dress the Varangian as the Lord (Claude, 2026-10-06).

blender -b <Lord_<action>.blend from mace_on_varangian.py> --python dress_lord.py -- <out.blend>

Author 2026-10-06 accepted the proposal: the Varangian, dressed with the Lord pieces that already
behave (helmet, cuirass, belt, boots, mace), cloth built the way the other units' cloth is built.
Pieces come from the Lord asset library (Lord_Assets_Rest.blend: the approved R20 look baked to the
shared base's rest pose, the same skeleton and scale as the Varangian).
- Helmet: the Lord's eight helmet parts and their texture frame, rigid on the Head bone, in place
  of the Varangian's helmet, coif and mail.
- Cuirass, belt, buckle and waist cushion: skinned from the Varangian's body with no arm
  influence (as the Lord rebuild did), in place of the lamellar plates of the Varangian's armour;
  the Varangian's padded red sleeves stay.
- Skirt: the Lord's armoured skirt (skinned from legs, feet and body) in place of the Varangian's
  padded skirt below the belt.
- Trousers: the Lord's purple on the Varangian's legs (same base mesh and UVs).
- The back shield and its paint are removed from view.
"""
import bpy, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'tools')]
import gear_kit as gk

OUT = Path(sys.argv[sys.argv.index('--') + 1])
LIB = 'D:/CodexArtBackups/lord-rebuild/Lord_Assets_Rest.blend'
R5_DELTA = 0.18362
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
HELMET = ['Lord_Helmet_Circle', 'Lord_Helmet_Cylinder', 'Lord_Helmet_Cylinder.001', 'Lord_Helmet_Lips_Jan_27', 'Lord_Helmet_Plane',
          'Lord_Helmet_Sphere', 'Lord_Helmet_Sphere.001', 'Lord_Helmet_Sphere.002']
TORSO = ['Lord_R14_Lamellar_Torso', 'Lord_R14_Belt', 'Lord_R14_Buckle', 'Lord_R14_Waist_Cushion']
with bpy.data.libraries.load(LIB) as (_s, _d): _d.objects = ['Rest_' + n for n in HELMET + TORSO + ['Lord_R12_Articulated_Lamellar_Skirt', 'Male_Peasant_Legs']]
lib = {ob.name[len('Rest_'):]: ob for ob in _d.objects}
legs_src = lib.pop('Male_Peasant_Legs')
for n, ob in lib.items():
    clash = bpy.data.objects.get(n)
    if clash is not None and clash is not ob: clash.name = n + '.varangian'
    sc.collection.objects.link(ob); ob.name = n; ob.data.name = n

# The pieces are posed in the rest pose; bind them there.
pose_was = rig.data.pose_position; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
for n in HELMET:
    ob = lib[n]; world = ob.matrix_world.copy()
    ob.parent, ob.parent_type, ob.parent_bone = rig, 'BONE', 'Head'; ob.matrix_world = world
frame = bpy.data.objects.get('Lord_R34_Helmet_Texture_Frame')
if frame is not None:
    if frame.name not in sc.objects: sc.collection.objects.link(frame)
    frame.parent = None
    frame.matrix_world = Matrix(((0.227, 0, 0, -0.09844), (0, 0.24933, 0, -0.14012), (0, 0, 0.53887, 1.47694 - R5_DELTA), (0, 0, 0, 1)))
    world = frame.matrix_world.copy(); frame.parent, frame.parent_type, frame.parent_bone = rig, 'BONE', 'Head'; frame.matrix_world = world
body = bpy.data.objects['Male_Peasant_Body']
ARM_BONES = ('upperarm_', 'lowerarm_', 'hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
for n in TORSO:
    ob = lib[n]; gk.ensure_skinned(ob, rig)
    gk.transfer_weights(ob, [body])
    arm = {g.index for g in ob.vertex_groups if g.name.startswith(ARM_BONES)}
    keep = {g.index: g for g in ob.vertex_groups if g.index not in arm}
    chest = ob.vertex_groups.get('spine_03') or ob.vertex_groups.new(name='spine_03')
    for v in ob.data.vertices:
        ws = [(g.group, g.weight) for g in v.groups if g.group in keep and g.weight > 0]; tot = sum(w for _, w in ws)
        if tot <= 1e-6: chest.add([v.index], 1.0, 'REPLACE')
        else:
            for gi, w in ws: keep[gi].add([v.index], w / tot, 'REPLACE')
    for gi in sorted(arm, reverse=True): ob.vertex_groups.remove(next(g for g in ob.vertex_groups if g.index == gi))
rig.data.pose_position = pose_was

# Hide what the Lord pieces replace.
for ob in bpy.data.objects:
    if ob.name.startswith('Varangian_Helmet_') or ob.name in ('Varangian_Core_danish_axe_Shield', 'Composite_Only_Petal_Paint_danish_axe'):
        ob.hide_render = True; ob.hide_set(True)
# The Varangian armour's lamellar plates go, and so does its padded skirt below the belt, which the
# Lord's armoured skirt replaces (author 2026-10-06: "We'll also need the armored skirt from the
# previous model"); the padded sleeves stay. Faces are flagged in the rest pose (face attribute
# lord_hidden) and removed by a reversible modifier.
SKIRT_Z = .95
armour = bpy.data.objects['Varangian_Armour_Torso']
plates = {i for i, m in enumerate(armour.data.materials) if m and m.name.startswith('varangian_armour_torso')}
hidden = [p.material_index in plates or (armour.matrix_world @ p.center).z < SKIRT_Z for p in armour.data.polygons]
if 'lord_hidden' in armour.data.attributes: armour.data.attributes.remove(armour.data.attributes['lord_hidden'])
armour.data.attributes.new('lord_hidden', 'BOOLEAN', 'FACE').data.foreach_set('value', hidden)
ng = bpy.data.node_groups.new('Lord_Hide_Flagged_Faces', 'GeometryNodeTree')
ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi, go = ng.nodes.new('NodeGroupInput'), ng.nodes.new('NodeGroupOutput')
na = ng.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'BOOLEAN'; na.inputs['Name'].default_value = 'lord_hidden'
dl = ng.nodes.new('GeometryNodeDeleteGeometry'); dl.domain = 'FACE'
ng.links.new(gi.outputs[0], dl.inputs['Geometry']); ng.links.new(next(s for s in na.outputs if s.name == 'Attribute' and s.enabled), dl.inputs['Selection'])
ng.links.new(dl.outputs['Geometry'], go.inputs[0])
armour.modifiers.new('Lord: hide Varangian plates and padded skirt', 'NODES').node_group = ng
# The Lord's armoured skirt, skinned from the legs and body as on the Lord.
skirt = lib['Lord_R12_Articulated_Lamellar_Skirt']
rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
gk.ensure_skinned(skirt, rig)
gk.transfer_weights(skirt, [bpy.data.objects[n] for n in ('Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Body')])
rig.data.pose_position = pose_was; bpy.context.view_layer.update()
# The Varangian's body was masked away under his plates; with the plates gone, a dark hole showed
# through the cuirass arm hole on raised arms. Show the body above the belt again (the cuirass
# covers it); below the belt it stays masked, or his tunic would cover the red skirt.
BELT_Z = .98
for m in body.modifiers:
    if m.type == 'MASK' and m.vertex_group and not m.invert_vertex_group:
        src = body.vertex_groups[m.vertex_group]; shown = body.vertex_groups.new(name='Lord_Body_Shown')
        rest_z = [(body.matrix_world @ v.co).z for v in body.data.vertices]  # stored coordinates = rest pose
        for v in body.data.vertices:
            if rest_z[v.index] > BELT_Z or any(g.group == src.index and g.weight > 0 for g in v.groups): shown.add([v.index], 1.0, 'REPLACE')
        m.vertex_group = shown.name
# Purple trousers: the Varangian's trousers share the plates' material and went with them, so his
# base legs (masked under those trousers) are shown whole, in the Lord's purple, as on the Lord.
legs = bpy.data.objects['Male_Peasant_Legs']; purple = legs_src.data.materials[0]
for m in legs.modifiers:
    if m.type == 'MASK': m.show_viewport = m.show_render = False
# Darker than the library purple (author 2026-10-06: "Darken the purple pants"): a copy with its
# base colour value scaled by PURPLE_VALUE.
PURPLE_VALUE = .55
purple = purple.copy(); purple.name = 'Lord_Deep_Purple_Darker'
bsdf = next(n for n in purple.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); base = bsdf.inputs['Base Color']
if base.is_linked:
    src_sock = base.links[0].from_socket; hsv = purple.node_tree.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Value'].default_value = PURPLE_VALUE
    purple.node_tree.links.new(src_sock, hsv.inputs['Color']); purple.node_tree.links.new(hsv.outputs['Color'], base)
else:
    c = base.default_value; base.default_value = (c[0] * PURPLE_VALUE, c[1] * PURPLE_VALUE, c[2] * PURPLE_VALUE, c[3])
for sl in legs.material_slots: sl.link = 'OBJECT'; sl.material = purple
bpy.data.objects.remove(legs_src)
# Bracers and boot greaves: the Varangian's are the same donor meshes the Lord wore; give them the
# Lord's gold.
with bpy.data.libraries.load(LIB) as (_s, _d): _d.materials = ['Lord_R38_Gold_07']
bg = bpy.data.objects['Varangian_Armour_BG']
for sl in bg.material_slots: sl.link = 'OBJECT'; sl.material = _d.materials[0]
# Toes turned out. The Varangian's foot bones point straight ahead, but the boots' long toes curve
# inward, so he read as pigeon-toed (author 2026-10-06: "the toes of the boots are pointed oddly",
# "inward too much"). Each foot turns out by TOE_OUT about its own shin at the ankle, on every
# frame: the guard-driven foot pose is baked with the turn added, so steps and contacts keep their
# timing and the sole stays on its plane.
TOE_OUT = 12.0                                   # degrees
import math
pbs = rig.pose.bones; baked = {}
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for s, sign in (('l', 1), ('r', -1)):
        foot, calf = pbs['foot_' + s], pbs['calf_' + s]
        up = (calf.head - calf.tail).normalized(); p = foot.head.copy()
        turn = Matrix.Translation(p) @ Matrix.Rotation(math.radians(sign * TOE_OUT), 4, up) @ Matrix.Translation(-p)
        baked[(s, f)] = turn @ foot.matrix
act = rig.animation_data.action; cb = __import__('anim_cookbook').channelbag(act)
for s in 'lr':
    foot = pbs['foot_' + s]
    for c in foot.constraints:
        if c.name.startswith('VG '): c.mute = True
    for fc in list(cb.fcurves):
        if fc.data_path.startswith(f'pose.bones["foot_{s}"]'): cb.fcurves.remove(fc)
    foot.rotation_mode = 'QUATERNION'
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for s in 'lr':
        foot = pbs['foot_' + s]; foot.matrix = baked[(s, f)]
        for prop in ('location', 'rotation_quaternion', 'scale'): foot.keyframe_insert(prop, frame=f)
# Posture (author 2026-10-06: "Straighten his posture", "His knees are bent too much"). The
# Varangian stands in a ready crouch. Except in the deaths: the hips rise by one amount for the
# whole action, chosen so the first frame's knees bend KNEE_REST (capped per frame so no leg
# straightens past MIN_BEND); each leg is re-solved to the same ankle, knee in the same plane; the
# feet keep their baked pose; the neck lifts the head NECK_UP. Basis values are computed directly
# from the bone rest matrices, so nothing depends on re-evaluating the rig mid-bake.
KNEE_REST, MIN_BEND, NECK_UP = 5.0, 2.0, 8.0     # degrees
posture = None
if 'Death' not in OUT.stem:
    from mathutils import Vector
    B = rig.data.bones; ez = Vector((0, 0, 1))
    L1 = {s: (B['calf_' + s].head_local - B['thigh_' + s].head_local).length for s in 'lr'}
    L2 = {s: (B['foot_' + s].head_local - B['calf_' + s].head_local).length for s in 'lr'}
    frames = list(range(sc.frame_start, sc.frame_end + 1)); orig = {}
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        orig[f] = {pb.name: pb.matrix.copy() for pb in pbs}
    def leg_len(s, bend): return math.sqrt(L1[s] ** 2 + L2[s] ** 2 + 2 * L1[s] * L2[s] * math.cos(math.radians(bend)))
    def raise_for(f, bend):                       # hip raise that makes both legs reach `bend`, smallest of the two
        out = []
        for s in 'lr':
            v = orig[f]['foot_' + s].translation - orig[f]['thigh_' + s].translation; D = leg_len(s, bend)
            disc = v.z ** 2 - v.length_squared + D ** 2
            out.append(v.z + math.sqrt(disc) if disc >= 0 else 0.0)
        return max(0.0, min(out))
    want = raise_for(frames[0], KNEE_REST)
    dz = np.minimum(want, [raise_for(f, MIN_BEND) for f in frames])
    for _ in range(3): dz = np.minimum(np.convolve(np.pad(dz, 2, mode='edge'), np.ones(5) / 5, mode='valid'), [raise_for(f, MIN_BEND) for f in frames])
    def basis(name, M, Mparent):
        b = B[name]; return (Mparent @ (b.parent.matrix_local.inverted() @ b.matrix_local)).inverted() @ M
    def aim(M, old_dir, new_dir, at):            # same bone twist, axis re-aimed, placed at `at`
        R = old_dir.rotation_difference(new_dir).to_matrix() @ M.to_3x3(); out = R.to_4x4(); out.translation = at; return out
    keyed = ('pelvis', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r', 'neck_01')
    for n in keyed:
        for c in pbs[n].constraints:
            if c.name.startswith('VG '): c.mute = True
        for fc in list(cb.fcurves):
            if fc.data_path.startswith(f'pose.bones["{n}"]'): cb.fcurves.remove(fc)
        pbs[n].rotation_mode = 'QUATERNION'
    for f, h in zip(frames, dz):
        o = orig[f]; new = {}
        new['pelvis'] = Matrix.Translation(ez * float(h)) @ o['pelvis']
        for s in 'lr':
            hip0, knee0, ank = o['thigh_' + s].translation, o['calf_' + s].translation, o['foot_' + s].translation
            hip = hip0 + ez * float(h); d = min((ank - hip).length, L1[s] + L2[s] - 1e-5); u = (ank - hip).normalized()
            pole = (knee0 - hip0) - u * (knee0 - hip0).dot(u); pole.normalize()
            a = (L1[s] ** 2 - L2[s] ** 2 + d ** 2) / (2 * d); knee = hip + u * a + pole * math.sqrt(max(L1[s] ** 2 - a * a, 0))
            new['thigh_' + s] = aim(o['thigh_' + s], (knee0 - hip0).normalized(), (knee - hip).normalized(), hip)
            new['calf_' + s] = aim(o['calf_' + s], (ank - knee0).normalized(), (ank - knee).normalized(), knee)
            new['foot_' + s] = o['foot_' + s]
        # Head up: the neck turns back about the chest's side-to-side axis (the sign that brings the head nearer upright).
        p = o['neck_01'].translation; side = o['spine_03'].to_3x3().col[0].normalized()
        best = None
        for sgn in (1, -1):
            R = Matrix.Translation(p) @ Matrix.Rotation(math.radians(sgn * NECK_UP), 4, side) @ Matrix.Translation(-p)
            hd = (R @ o['Head']).to_3x3().col[1]; tilt = hd.angle(ez)
            if best is None or tilt < best[0]: best = (tilt, R)
        new['neck_01'] = best[1] @ o['neck_01']
        # This rig routes each limb through helper bones (pelvis > LEG_Proximal > thigh > LEG_Hinge >
        # calf > foot); a helper keeps its pose relative to its own parent.
        def posed(name):
            if name in new: return new[name]
            if B[name].parent is None: return o[name]
            par = B[name].parent.name; return posed(par) @ o[par].inverted() @ o[name]
        for n in keyed:
            pbs[n].matrix_basis = basis(n, new[n], posed(B[n].parent.name))
            for prop in ('location', 'rotation_quaternion', 'scale'): pbs[n].keyframe_insert(prop, frame=f)
    sc.frame_set(frames[0]); bpy.context.view_layer.update()
    def bend(s): return round(math.degrees((pbs['thigh_' + s].tail - pbs['thigh_' + s].head).angle(pbs['calf_' + s].tail - pbs['calf_' + s].head)), 1)
    posture = dict(hips_raised_m=round(float(dz[0]), 4), max_raise_m=round(float(dz.max()), 4), first_frame_knee_bend=(bend('l'), bend('r')), neck_up_deg=NECK_UP)
sc.frame_set(sc.frame_start)
bpy.context.preferences.filepaths.save_version = 0
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print('## dressed', OUT.name, 'posture', posture, flush=True)
