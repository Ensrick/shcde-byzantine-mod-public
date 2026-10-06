"""R51 scene builder: a verbatim copy of design_r50/render_back_carry.py's setup code, wrapped in build().

Copied, not imported, so R50 stays untouched. Same Border Rider pipeline (riding_shot_r80 upper/lower/combine/apply,
R88 synchronized native idle 16 for the standing horse), same R42 Mameluke body and horse gear appended and re-pointed
to 'Shared_Humanoid_CC0_Rig' / 'AnimalArmature', same arm-helper fold, same shield/lance back carry.
Only additions: a name -> appended-object map (several R42 names collide with Border Rider objects and arrive as
'.001'), and the posing helper pose(t, mode, upper_t) used by the R51 capture/render.
"""
import sys, hashlib, math
from pathlib import Path
sys.dont_write_bytecode = True
SM = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\border_rider\candidates\shared_mount')
sys.path.insert(0, str(SM))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MAM = Path(r'D:\CodexArt\shcde-mameluke-design\design_r42\Mameluke_Ruddy_gold_Lance_Clear_Sheathed_Hilt_R42.blend')
MAM_SHA = '3b1bed2fff23489a4a84f8f170de594da59de4ed63fa76466a1e2cf4160a5dcc'
MARGIN = .02
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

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
BR_HIDE = ['Male_Peasant_Arms', 'Shared_Humanoid_Rectangular_Buckle', 'Warrior_Part_Upper', 'Warrior_Part_Skirt_L',
           'Warrior_Part_Skirt_R', 'Warrior_Part_Leg_L', 'Warrior_Part_Leg_R', 'BR_Spear', 'BR_Spear_Strap', 'BR_Tack',
           'BR_R30_Fitted_Harness', 'BR_R30_Reins', 'BR_R31_Rear_Saddle_Connections',
           'Sentinel_Alt_Round_R8_VikingShieldHandle_Circle.003', 'Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000',
           'Sentinel_Alt_Round_R8_VikingShielRIm_Circle.009']
MAM_HIDE = {'Cataphract_R10_Leather_Reins'}       # reins drop while shooting, as R80's do


def build(variant='lance'):
    import render_stationary_bank_r88 as r88
    forward, base = r88.forward, r88.base
    assert sha(MAM) == MAM_SHA
    LANCE = ['Mameluke_Arabic_Lance_R42'] if variant == 'lance' else []
    s = forward.setup()
    rig, horse = bpy.data.objects['Shared_Humanoid_CC0_Rig'], bpy.data.objects['AnimalArmature']
    targets = {'Horse_Turntable': bpy.data.objects['Horse_Turntable'], 'Review_Turntable': bpy.data.objects['Review_Turntable'],
               'Shared_Humanoid_Height': bpy.data.objects['Shared_Humanoid_Height']}
    before = set(bpy.data.objects)
    names = RIDER + HORSE + LANCE
    with bpy.data.libraries.load(str(MAM), link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    loaded = list(dst.objects); assert len(loaded) == len(names), len(loaded)
    by_name = dict(zip(names, loaded))                       # R42 name -> appended object (may carry a '.001' suffix)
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

    extra_hidden = set()                                     # R51: objects the physics review replaces

    def enforce():
        for n in BR_HIDE:
            ob = bpy.data.objects.get(n)
            if ob: ob.hide_render = True
        for o in loaded: o.hide_render = o.name in MAM_HIDE or o in extra_hidden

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
            except ValueError:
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
        if variant == 'lance':
            spear = bpy.data.objects['BR_Spear']; Sp = spear.matrix_world
            co = [Sp @ v.co for v in spear.data.vertices]; c = sum(co, Vector()) / len(co)
            sample = co[::max(1, len(co) // 300)]
            a0, b0 = max(((p, q) for p in sample for q in sample), key=lambda pq: (pq[0] - pq[1]).length)
            axis = (a0 - b0).normalized()
            if axis.z < 0: axis = -axis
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

    def pose(t, mode='riding', upper_t=None):
        """R50's per-frame recipe: upper(t) [or a fixed upper_t], lower(t,0) or the standing horse, combine, apply."""
        up = forward.upper(s, t if upper_t is None else upper_t)
        low = stand if mode == 'stationary' else forward.lower(s, t, 0)
        f, _ = forward.combine(s, up, low)
        forward.apply(s, f); enforce(); bpy.context.view_layer.update(); carry(); bpy.context.view_layer.update()
        return f

    def fix_bindings():
        """R51b fix of the R50 binding defect (opt-in; R50 itself is unchanged).

        R50 appends gear whose modifiers reference objects it does not append (R6/R7 SHRINKWRAP ->
        'Kenchoo_Barding_Collider'; the R15 hem/seam SURFACE_DEFORM -> 'Cataphract_R15_Unthickened_Front_Driver';
        the reins -> the R42 horse body copy). Those arrive as hidden dependencies still deformed by the R42 file's own
        armatures. Walk every modifier reference of the appended gear (recursively) and re-point each such dependency
        exactly as retarget() re-points appended objects: armature modifiers -> scene rig/horse, parent -> scene
        armature or turntable."""
        scene_objs = set(bpy.context.scene.objects)
        refs = ('object', 'target', 'auxiliary_target', 'origin', 'mirror_object', 'offset_object', 'start_cap', 'end_cap')
        seen, queue = [], list(loaded)
        while queue:
            o = queue.pop()
            for mod in o.modifiers:
                for attr in refs:
                    ref = getattr(mod, attr, None)
                    if isinstance(ref, bpy.types.Object) and ref.type == 'MESH' and ref not in scene_objs and ref not in loaded and ref not in seen:
                        seen.append(ref); queue.append(ref)
        rows = []
        for d in seen:
            row = {'object': d.name, 'armature_before': [], 'armature_after': [], 'parent_before': d.parent.name if d.parent else None}
            for mod in d.modifiers:
                if mod.type == 'ARMATURE' and mod.object is not None and mod.object not in scene_objs:
                    row['armature_before'].append(mod.object.name)
                    mod.object = rig if 'MAM_R19_ARM_L_Twist' in mod.object.data.bones else horse
                    row['armature_after'].append(mod.object.name)
            p = d.parent
            if p is not None and p not in scene_objs:
                mw = d.matrix_world.copy()
                if p.type == 'ARMATURE': d.parent = rig if 'MAM_R19_ARM_L_Twist' in p.data.bones else horse
                else:
                    key = next((k for k in targets if p.name.startswith(k)), None); assert key, (d.name, p.name); d.parent = targets[key]
                row['parent_after'] = d.parent.name
                row['parent_world_matrix_change'] = float(np.abs(np.array(mw) - np.array(d.matrix_world)).max())
            rows.append(row)
        bpy.context.view_layer.update()
        return rows

    return dict(forward=forward, base=base, s=s, rig=rig, horse=horse, loaded=loaded, by_name=by_name, stand=stand,
                enforce=enforce, carry=carry, pose=pose, extra_hidden=extra_hidden, back_carry=INFO,
                rest_matrix_error=rest_err, fold=FOLD, variant=variant, fix_bindings=fix_bindings)
