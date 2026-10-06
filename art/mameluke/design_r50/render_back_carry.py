"""R50: shooting carry on the back.

Author, 2026-10-05: "if he's a lance variant, I need to see the lance on his back when he's shooting. I also need
to see his shield on his back while shooting, unlike the border rider who's small shield fits the arm fine while
shooting."

Built on R49 (the Border Rider's approved forward shot, motion unchanged, the Mameluke's R42 body and gear). New:
- Shield R28 and its handle leave the bow hand: front facing backward, eagles upright, centred on the upper back at
  spine_03 and held rigidly to spine_03 so it turns with the torso. Its inner face clears the actual deformed back
  surface (ray casts over the shield footprint at the reference frame) by MARGIN.
- Lance variant: the R42 lance follows the Border Rider's slung-spear line at the reference pose, centred on it,
  head up, pushed outward along the back normal just enough to pass outside the shield; also rigid to spine_03.
  The Border Rider's spear strap stays hidden (it fits his spear, not this lance).
- Sabre variant: shield on the back, no lance.
Args after '--': variant=lance|sabre, modes=stationary+riding, step=N. Review only; frames go to D:.
Run from the shcde-byzantine-mod root with the Border Rider reference scene open (see design_r49/README.md).
"""
import sys, json, hashlib, math
from pathlib import Path
sys.dont_write_bytecode = True
SM = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\border_rider\candidates\shared_mount')
sys.path.insert(0, str(SM))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import render_stationary_bank_r88 as r88

forward, base = r88.forward, r88.base
MAM = Path(r'D:\CodexArt\shcde-mameluke-design\design_r42\Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend')
MAM_SHA = '3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
MODES = ARGS.get('modes', 'stationary+riding').split('+')
STEP = int(ARGS.get('step', '1'))
VARIANT = ARGS.get('variant', 'lance')
OUT = Path('D:/CodexArt/shcde-mameluke-design/design_r50/frames') / VARIANT
MARGIN = .02
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(MAM) == MAM_SHA

RIDER = ['Byzantine_Mail_Front_Slit_Liner', 'CC0_Eyebrows', 'CC0_Eyes', 'CC0_Head_Only',
         'Cataphract_Varangian_Bracers_Greaves_Boots_R2', 'Cataphract_Varangian_Gloved_Hands_R2',
         'Mameluke_CC0_Black_Beard_R11', 'Mameluke_Dark_Metal_Lamellar_R8', 'Mameluke_Fitted_Tapered_Sash_R4',
         'Mameluke_Folded_Helmet_Rim_Wrap_R24', 'Mameluke_Lower_Helmet_R14',
         'Mameluke_Original_Round_VikingShieldHandle_R16', 'Mameluke_Seljuk_Eagle_Shield_R28',
         'Mameluke_R38_Bow_Case_Rolled_Lip', 'Mameluke_R38_Curved_Leather_Bow_Case',
         'Mameluke_R38_Kit_Suspension_1', 'Mameluke_R38_Kit_Suspension_2', 'Mameluke_R38_Kit_Suspension_3',
         'Mameluke_R38_Matching_Sabre_Scabbard', 'Mameluke_R38_Scabbard_Suspension_Ring_1',
         'Mameluke_R38_Scabbard_Suspension_Ring_2', 'Mameluke_Sabre_Roll_Corrected_R10']
HORSE = ['Cataphract_R10_Eye_Blinder_L', 'Cataphract_R10_Eye_Blinder_R', 'Cataphract_R10_Hind_Leather_Hem',
         'Cataphract_R10_Leather_Reins', 'Cataphract_R10_Team_Leather_Bridle',
         'Cataphract_R12_Leather_Tail_Parting_Edges', 'Cataphract_R13_Arched_Tail_Opening_Leather',
         'Cataphract_R13_Upper_Tail_Lamellar_Closure', 'Cataphract_R15_Open_Front_Seam_Leather',
         'Cataphract_R15_Split_Front_Leather_Hem', 'Cataphract_R6_Curved_Cantle', 'Cataphract_R6_Curved_Leather_Flap_L',
         'Cataphract_R6_Curved_Leather_Flap_R', 'Cataphract_R6_Curved_Pommel', 'Cataphract_R6_Curved_Saddle_Seat',
         'Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R6_Original_Straps_Stirrups',
         'Cataphract_R6_Team_Saddle_Blanket', 'Cataphract_R7_Hind_Quarter_Armor',
         'Cataphract_R8_Fitted_Throat_Neck_Armor', 'Cataphract_R9_Joined_Poll_Face_Armor']
LANCE = ['Mameluke_Arabic_Lance_R42'] if VARIANT == 'lance' else []
BR_HIDE = ['Male_Peasant_Arms', 'Shared_Humanoid_Rectangular_Buckle', 'Warrior_Part_Upper', 'Warrior_Part_Skirt_L',
           'Warrior_Part_Skirt_R', 'Warrior_Part_Leg_L', 'Warrior_Part_Leg_R', 'BR_Spear', 'BR_Spear_Strap', 'BR_Tack',
           'BR_R30_Fitted_Harness', 'BR_R30_Reins', 'BR_R31_Rear_Saddle_Connections',
           'Sentinel_Alt_Round_R8_VikingShieldHandle_Circle.003', 'Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000',
           'Sentinel_Alt_Round_R8_VikingShielRIm_Circle.009']
MAM_HIDE = {'Cataphract_R10_Leather_Reins'}       # reins drop while shooting, as R80's do

s = forward.setup()
rig, horse = bpy.data.objects['Shared_Humanoid_CC0_Rig'], bpy.data.objects['AnimalArmature']
targets = {'Horse_Turntable': bpy.data.objects['Horse_Turntable'], 'Review_Turntable': bpy.data.objects['Review_Turntable'],
           'Shared_Humanoid_Height': bpy.data.objects['Shared_Humanoid_Height']}
before = set(bpy.data.objects)
with bpy.data.libraries.load(str(MAM), link=False) as (src, dst):
    dst.objects = [n for n in RIDER + HORSE + LANCE if n in src.objects]
loaded = list(dst.objects); assert len(loaded) == len(RIDER) + len(HORSE) + len(LANCE), len(loaded)
mam_rig = next(o for o in set(bpy.data.objects) - before if o.type == 'ARMATURE' and 'MAM_R19_ARM_L_Twist' in o.data.bones)
common = [b.name for b in mam_rig.data.bones if b.name in rig.data.bones]
rest_err = max(float(np.abs(np.array(mam_rig.data.bones[n].matrix_local) - np.array(rig.data.bones[n].matrix_local)).max()) for n in common)
print('## rest check', len(common), 'common bones, max matrix_local difference', rest_err, flush=True)


def retarget(o):
    p = o.parent
    if p is not None and p not in loaded:
        if p.type == 'ARMATURE' and 'MAM_R19_ARM_L_Twist' in p.data.bones: o.parent = rig
        elif p.type == 'ARMATURE': o.parent = horse
        else:
            key = next((k for k in targets if p.name.startswith(k)), None); assert key, (o.name, p.name); o.parent = targets[key]
    for m in o.modifiers:
        if m.type == 'ARMATURE' and m.object is not None:
            m.object = rig if 'MAM_R19_ARM_L_Twist' in m.object.data.bones else horse


right_twist = 'ANAT_R44_R_Forearm_Twist' if rig.data.bones.get('ANAT_R44_R_Forearm_Twist') and rig.data.bones['ANAT_R44_R_Forearm_Twist'].use_deform else 'lowerarm_r'
FOLD = {'MAM_R19_ARM_L_Twist': 'lowerarm_l', 'CAT_R1_ARM_R_Twist': right_twist}
for o in loaded:
    bpy.context.scene.collection.objects.link(o)
    retarget(o)
    if o.type == 'MESH':
        for src_name, dst_name in FOLD.items():
            g = o.vertex_groups.get(src_name)
            if g is None: continue
            t = o.vertex_groups.get(dst_name) or o.vertex_groups.new(name=dst_name)
            for v in o.data.vertices:
                for e in v.groups:
                    if e.group == g.index and e.weight > 0: t.add([v.index], e.weight, 'ADD')
            o.vertex_groups.remove(g)


def enforce():
    for n in BR_HIDE:
        ob = bpy.data.objects.get(n)
        if ob: ob.hide_render = True
    for o in loaded: o.hide_render = o.name in MAM_HIDE


native_idle = s['idle'][16]
stand = forward.r28.synchronize_seat(s['stage'], {**native_idle, 'pose': native_idle['pose'].clone(), 'reins': []})


def spine_world():
    return rig.matrix_world @ rig.pose.bones['spine_03'].matrix


def place_on_back():
    """Reference frame: stationary t=0. Returns ({object: matrix relative to spine_03}, info)."""
    up0 = forward.upper(s, 0.0); f0, _ = forward.combine(s, up0, stand); forward.apply(s, f0); enforce()
    bpy.context.view_layer.update()
    S = spine_world(); head = S.translation.copy()
    u = S.to_3x3().col[1].normalized()                                 # along the spine, upward
    n = Vector((0, 1, 0)); n = (n - n.dot(u) * u).normalized()        # backward, off his back (he faces -Y)
    x = u.cross(n).normalized()
    shield = bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28']
    handle = bpy.data.objects['Mameluke_Original_Round_VikingShieldHandle_R16']
    W0, H0 = shield.matrix_world.copy(), handle.matrix_world.copy(); sc = W0.to_scale()[0]
    # Shield mesh: local -Y is its front, local +Z its up (Codex's 2026-10-05 shield review renders it that way).
    R = Matrix((tuple(-x), tuple(-n), tuple(u))).transposed()
    centre = head + u * .02
    M = Matrix.Translation(centre) @ R.to_4x4() @ Matrix.Diagonal((sc, sc, sc, 1))
    d_in = min((M @ v.co - centre).dot(n) for v in shield.data.vertices)
    dg = bpy.context.evaluated_depsgraph_get()
    body = [bpy.data.objects[nm] for nm in ('Mameluke_Dark_Metal_Lamellar_R8', 'Byzantine_Mail_Front_Slit_Liner',
                                            'Mameluke_Fitted_Tapered_Sash_R4', 'Mameluke_Folded_Helmet_Rim_Wrap_R24',
                                            'Mameluke_Lower_Helmet_R14', 'CC0_Head_Only')]
    out, radius = -1.0, .26
    for o in body:
        try:
            t = BVHTree.FromObject(o, dg)
        except ValueError:                                            # no evaluable surface (e.g. an empty liner)
            continue
        mi = o.matrix_world.inverted()
        for a in range(-6, 7):
            for b in range(-6, 7):
                p = centre + x * (radius * a / 6) + u * (radius * b / 6)
                if (p - centre).length > radius: continue
                hit = t.ray_cast(mi @ (p + n * 1.0), (mi.to_3x3() @ -n).normalized())
                if hit[0] is not None:
                    out = max(out, ((o.matrix_world @ hit[0]) - centre).dot(n))
    shift = out - d_in + MARGIN
    M = Matrix.Translation(n * shift) @ M
    rel = {shield: S.inverted() @ M, handle: S.inverted() @ (M @ W0.inverted() @ H0)}
    info = {'back_surface_out_m': out, 'shield_inner_m': d_in, 'shield_shift_m': shift, 'shield_scale': sc}
    if VARIANT == 'lance':
        spear = bpy.data.objects['BR_Spear']; Sp = spear.matrix_world
        co = [Sp @ v.co for v in spear.data.vertices]; c = sum(co, Vector()) / len(co)
        sample = co[::max(1, len(co) // 300)]
        a0, b0 = max(((p, q) for p in sample for q in sample), key=lambda pq: (pq[0] - pq[1]).length)
        axis = (a0 - b0).normalized()
        if axis.z < 0: axis = -axis                                    # lance head up
        lat = axis.cross(n).normalized(); nn = lat.cross(axis).normalized()
        Rl = Matrix((tuple(lat), tuple(nn), tuple(axis))).transposed()
        sv = [M @ v.co for v in shield.data.vertices]
        near = [v for v in sv if ((v - c) - (v - c).dot(axis) * axis - (v - c).dot(nn) * nn).length < .05]
        push = max(0.0, max([(v - c).dot(nn) for v in near], default=-1) + .015 + .03)
        lance = bpy.data.objects['Mameluke_Arabic_Lance_R42']
        L = Matrix.Translation(c + nn * push) @ Rl.to_4x4() @ Matrix.Translation((0, 0, -1.6))
        rel[lance] = S.inverted() @ L
        info.update({'br_spear_length_m': (a0 - b0).length, 'lance_push_m': push,
                     'lance_tilt_from_vertical_deg': math.degrees(axis.angle(Vector((0, 0, 1))))})
    for o in rel:
        o.parent = None
    return rel, info


REL, INFO = place_on_back()
print('## back carry', {k: round(v, 4) for k, v in INFO.items()}, flush=True)


def carry():
    S = spine_world()
    for o, r in REL.items():
        o.matrix_world = S @ r


base.rs.setup_render(base.CFG, 8); base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for dev in prefs.devices: dev.use = dev.type == 'OPTIX'
bpy.context.scene.cycles.device = 'GPU'
cam = base.hc.gk.ensure_camera('Mameluke_R50_Back_Carry')
VIEWS = {'game': (0, .866, -.5), 'side': (-1, 0, -.12), 'back': (-.55, -.83, -.2)}
receipt = {'variant': VARIANT, 'back_carry': INFO, 'mameluke_scene': str(MAM), 'mameluke_sha256': MAM_SHA,
           'rest_matrix_error': rest_err, 'fold': FOLD, 'fps': forward.FPS, 'count': forward.COUNT, 'frames': {}}
for mode in MODES:
    for i in range(0, forward.COUNT, STEP):
        t = i / forward.FPS
        up = forward.upper(s, t)
        low = stand if mode == 'stationary' else forward.lower(s, t, 0)
        f, _ = forward.combine(s, up, low)
        forward.apply(s, f); enforce(); bpy.context.view_layer.update(); carry(); bpy.context.view_layer.update()
        for view, d in VIEWS.items():
            path = OUT / mode / view / f'{i + 1:03d}.png'; path.parent.mkdir(parents=True, exist_ok=True)
            base.hc.gk.aim_camera(cam, Vector((0, 0, 1.55)), Vector(d), 4.25)
            base.hc.gk.render_png(cam, path, (512, 512))
            receipt['frames'][f'{mode}/{view}/{i + 1:03d}'] = sha(path)
        if i % 12 == 0: print('## rendered', VARIANT, mode, i + 1, flush=True)
assert sha(MAM) == MAM_SHA
Path(OUT.parent / f'render_receipt_{VARIANT}.json').write_text(json.dumps(receipt, indent=2))
print('## done', OUT, flush=True)
