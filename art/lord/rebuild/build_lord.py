"""Lord rebuild step 2 (Claude, 2026-10-05): the Lord on a clean shared Quaternius base.

Author decision 2026-10-05 (DESIGN.md, 1396b401). Run headless on the shared base that
every working unit builds from:
  blender -b art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
    --python art/lord/rebuild/build_lord.py -- <assets.blend> <out.blend>

- Keeps the shared Shared_Humanoid_CC0_Rig exactly as is: 65 standard bones, no extra
  control bones, no constraints, no height stretch. Motions from the other units apply
  bone-for-bone.
- Removes the spearman's gear and replaces the body, head and limbs with the Lord's baked
  pieces (extract_assets.py: the approved R20 look in the base rest pose).
- Skins every piece the standard way (gear_kit.transfer_weights from the matching clean
  base body part, 4 influences), except the helmet, which is rigid on the Head bone.
- The mace is kept but hidden until an attack places it in his hands.
- Height: the Lord's R5 stretch added DELTA (0.18362 m) in Z only. Here the whole figure is
  scaled uniformly on Shared_Humanoid_Height to the same overall height, so bones keep
  their rest and motions still transfer. The head and helmet grow with him.
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'tools')]
import gear_kit as gk

LIB, OUT = Path(sys.argv[-2]), Path(sys.argv[-1])
R5_DELTA = 0.18362
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
if rig.animation_data:
    rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
gk.rest_pose(rig, True)

# Clean base body parts become weight sources, then are removed.
SOURCES = {}
for n in ('Male_Peasant_Body', 'Male_Peasant_Arms', 'Male_Peasant_Legs', 'Male_Peasant_Feet', 'CC0_Head_Only'):
    ob = bpy.data.objects[n]; ob.name = 'Base_' + n; SOURCES[n] = ob
head_top = max((SOURCES['CC0_Head_Only'].matrix_world @ v.co).z for v in SOURCES['CC0_Head_Only'].data.vertices)
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and (ob.name.startswith(('Byzantine_', 'Shield_')) or ob.name in ('Shared_Humanoid_Rectangular_Buckle', 'CC0_Eyes', 'CC0_Eyebrows')):
        bpy.data.objects.remove(ob)

with bpy.data.libraries.load(str(LIB)) as (src, dst):
    dst.collections = ['Lord_Rebuild_Assets']
coll = dst.collections[0]
bpy.context.scene.collection.children.link(coll)
pieces = {ob.name[len('Rest_'):]: ob for ob in coll.objects}
for name, ob in pieces.items():
    clash = bpy.data.objects.get(name)
    if clash is not None and clash is not ob and clash.name not in bpy.context.scene.objects:
        bpy.data.objects.remove(clash)  # orphan pulled in as a material/driver dependency
    ob.name = name; ob.data.name = name
    assert ob.name == name, ('could not name piece', name, ob.name)

HEAD = ['CC0_Head_Only', 'CC0_Eyes']
HELMET = [n for n in pieces if n.startswith('Lord_Helmet_')]
# Torso armour, belt, clasp and cape follow the spine, neck and collarbones only (R14 had
# them rigid on one spine bone); arm influence is stripped so raised arms cannot drag them.
ARM_BONES = ('upperarm_', 'lowerarm_', 'hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
def strip_arm_weights(ob):
    arm = {g.index for g in ob.vertex_groups if g.name.startswith(ARM_BONES)}
    keep = {g.index: g for g in ob.vertex_groups if g.index not in arm}
    fallback = ob.vertex_groups.get('spine_03') or ob.vertex_groups.new(name='spine_03')
    for v in ob.data.vertices:
        ws = [(g.group, g.weight) for g in v.groups if g.group in keep and g.weight > 0]
        tot = sum(w for _, w in ws)
        if tot <= 1e-6:
            fallback.add([v.index], 1.0, 'REPLACE')
        else:
            for gi, w in ws:
                keep[gi].add([v.index], w / tot, 'REPLACE')
    for gi in sorted(arm, reverse=True):
        ob.vertex_groups.remove(next(g for g in ob.vertex_groups if g.index == gi))
TORSO = ['Male_Peasant_Body', 'Lord_R14_Lamellar_Torso', 'Lord_R14_Belt', 'Lord_R14_Buckle', 'Lord_R14_Waist_Cushion',
         'Lord_Cloak_Gold_Clasp', 'Lord_Cloak_Clasp_Emblem', 'Lord_R42_Cloak_Clasp_Armor_Pin', 'Lord_R43_Settled_Cape', 'Lord_R43_Gravity_Cape']
ARMS = ['Male_Peasant_Arms', 'Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R', 'Lord_Varangian_Bracer_L',
        'Lord_Varangian_Bracer_R', 'Lord_Nordwar_Glove_L', 'Lord_Nordwar_Glove_R']
LEGS = ['Male_Peasant_Legs', 'Lord_R12_Articulated_Lamellar_Skirt', 'Lord_Varangian_BootGreave_L', 'Lord_Varangian_BootGreave_R']
GROUPS = [(HEAD, ['CC0_Head_Only']), (TORSO, ['Male_Peasant_Body']),
          (ARMS, ['Male_Peasant_Arms']), (LEGS, ['Male_Peasant_Legs', 'Male_Peasant_Feet', 'Male_Peasant_Body'])]
report = {'skinned': {}, 'rigid': [], 'hidden': []}
for names, srcs in GROUPS:
    for n in names:
        ob = pieces[n]
        gk.ensure_skinned(ob, rig)
        for g in list(ob.vertex_groups):
            ob.vertex_groups.remove(g)
        maxinf, sumerr = gk.transfer_weights(ob, [SOURCES[s] for s in srcs])
        if names is TORSO and n != 'Male_Peasant_Body':
            strip_arm_weights(ob)
        report['skinned'][n] = dict(sources=srcs, max_influences=maxinf, max_weight_sum_error=round(sumerr, 6),
                                    arm_weights_stripped=names is TORSO and n != 'Male_Peasant_Body')
for n in HELMET:
    ob = pieces[n]; world = ob.matrix_world.copy()
    ob.parent, ob.parent_type, ob.parent_bone = rig, 'BONE', 'Head'
    ob.matrix_world = world
    report['rigid'].append(n)
# Helmet texture frame (object texture coordinates of the R33-R37 helmet materials). In R20 it
# rode the unstretched Head bone while the helmet was lifted by the R5 stretch, so it sits
# R5_DELTA lower relative to the now-unlifted helmet; world matrix read from R20 at REST.
frame = bpy.data.objects.get('Lord_R34_Helmet_Texture_Frame')
if frame is not None:
    if frame.name not in bpy.context.scene.objects:
        bpy.context.scene.collection.objects.link(frame)
    frame.parent = None
    frame.matrix_world = Matrix(((0.227, 0, 0, -0.09844), (0, 0.24933, 0, -0.14012), (0, 0, 0.53887, 1.47694 - R5_DELTA), (0, 0, 0, 1)))
    world = frame.matrix_world.copy(); frame.parent, frame.parent_type, frame.parent_bone = rig, 'BONE', 'Head'; frame.matrix_world = world
    report['helmet_texture_frame'] = 'R20 rest placement minus R5_DELTA, on Head'
for n in ('Lord_Drawn_Spathion', 'Lord_R43_Gravity_Cape'):
    gk.set_visible(pieces[n], False); report['hidden'].append(n)
for ob in SOURCES.values():
    bpy.data.objects.remove(ob)

# Uniform height: same overall gain as R5's Z-only stretch, applied to the whole figure.
scale = (head_top + R5_DELTA) / head_top
height = bpy.data.objects['Shared_Humanoid_Height']
height.scale = (scale, scale, scale)
gk.rest_pose(rig, False)
report.update(rig_bones=len(rig.data.bones), rig_constraints=sum(len(p.constraints) for p in rig.pose.bones),
              uniform_scale=round(scale, 5), base_head_top_m=round(head_top, 4), objects=sorted(pieces))
bpy.context.preferences.filepaths.save_version = 0
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
(OUT.parent / 'build_report.json').write_text(json.dumps(report, indent=1))
print('## built', OUT, 'bones', report['rig_bones'], 'constraints', report['rig_constraints'], 'scale', report['uniform_scale'], flush=True)
