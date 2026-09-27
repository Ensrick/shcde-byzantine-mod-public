"""Icon Bearer brass outfit: the Fire Siphoner's placeholder armour on the Icon Bearer, his own hands kept.

The author (2026-09-26): "Give the standard bearer gold armor like the fire siphoner."

Sol's recipe (art/outfits/outfit_common.py, apply_outfit for "Fire_Siphoner"; art/outfits/README.md: "Brass
lamellar coat and helmet, enlarged deep-brown hands"), used read only by import: the Hoplite's props and
quilted cuirass hidden, brass shoulder guards on the padded sleeves, the fitted helmet in brass and the
fitted brass lamellar coat (outfit_common.lamellar). The Fire Siphoner's enlarged deep-brown gloves are left
out (they are not armour), and so is the lineup's idle action (our builders retarget their own donors).
The icon, the sword and the scabbard are built by the state builders (ib_common), as before.

Four fixes where the recipe's coat met the body (close renders, ib_common.coat_checks):
  - The coat's upper corners are kept outside the body and on the torso. lamellar() shrink-wraps a tube
    onto the body at rest, starting from radii that lie inside the shoulders, so there the projection ran
    on through them and parked vertices up to 0.35 m deep: dents in both upper corners where the tunic
    showed through, plates twisted round them, and arm weights taken from the tunic sleeves (the base's
    rest arms). For the call the body object carries a copy of its mesh without the sleeves (the original
    is put back after it), so the coat is wrapped and weighted from the torso, and gear_kit.shell_garment
    is wrapped (wrapped()) so that every vertex left inside the body goes out to its outermost surface
    plus the coat's offset. (Weights from the whole body were tried: the coat's sides then follow the
    arms and the torso comes through them.)
  - The coat's hem follows the thighs as the tunic's skirt does. Its lowest rings had mostly the pelvis's
    weight while the skirt just below them follows the thighs about half, so in the run the skirt's front
    flaps swung up in front of the hem as each knee came up. gear_kit.transfer_weights is wrapped for the
    call (hem()) so that the coat's lowest HEM rings take that share of the skirt's weights from HEM_DROP
    below them; the plates then take their weights from the coat, as in the recipe.
  - The belt buckle is hidden: it sits under the coat and came through its front.
  - The mail slit liner's top, under the coat, is cut away; it came through the coat's lowest rows.

Run from the repository root on the uniform-scale base (read only; the result is saved here):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/icon_bearer/ib_outfit.py
"""

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True                 # read-only use of Sol's outfit module: write nothing beside it

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "outfits"))
import outfit_common as oc  # noqa: E402

OUT = HERE / "outfit_icon_bearer_brass.blend"
UNIT = "Fire_Siphoner"                         # the colour and armour of this unit's recipe
BODY = "Male_Peasant_Body"                     # the object lamellar() wraps and weights the coat from
ARM_BONES = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
LINER_CUT_Z = 0.87                             # rest height (m) above which the slit liner is under the coat
COAT = "Sol_Lamellar_Coat"
HEM = (1.0, 0.66, 0.33)                        # the coat's rings from the hem up: share of the skirt's weights
HEM_DROP = 0.04                                # m below each ring where the skirt's weights are read
REPORT = {}


def backup(path):
    """Our own earlier file renamed to .bak.v<n> before it is replaced."""
    if path.exists():
        n = 1
        while path.with_name(path.name + f".bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(path.name + f".bak.v{n}"))


def sleeveless(body):
    """A copy of the body's mesh without the tunic's sleeves (faces mostly on the arm bones)."""
    groups = {g.index: g.name.split("_")[0] for g in body.vertex_groups}
    share = [sum(g.weight for g in v.groups if groups[g.group] in ARM_BONES) / (sum(g.weight for g in v.groups) or 1.0)
             for v in body.data.vertices]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    doomed = [f for f in bm.faces if sum(share[v.index] for v in f.verts) / len(f.verts) > 0.5]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    mesh = body.data.copy()                    # a copy keeps the vertex group names (stored on the mesh)
    mesh.name = "IB_Sleeveless_Wrap_Target"
    bm.to_mesh(mesh)
    bm.free()
    REPORT["sleeve_faces_left_out_of_the_wrap"] = len(doomed)
    return mesh


def wrapped(shell_garment, tolerance=0.003, through=0.12, relax=2):
    """gear_kit.shell_garment for the coat, then no vertex left inside the wrap targets. Along each
    vertex's projection ray (the tube's normal) the targets' outermost surface is found from outside. A ray
    that finds none within `through` of the tube went through an opening (the armholes left by the
    sleeves, the neckline, the tunic's front slit) and takes the surface from the nearest good rings above
    and below it, or keeps the wrap where there is none on one side. A vertex more than `tolerance` inside
    `offset` from that surface is moved out to it, and the moved patch is relaxed (never back inside)."""
    def shell(name, targets, rig, z_range, offset=0.020, segments=40, ring_step=0.02, radii=(0.34, 0.30),
              center=(0.0, 0.02), **kw):
        obj = shell_garment(name, targets, rig, z_range, offset=offset, segments=segments, ring_step=ring_step,
                            radii=radii, center=center, **kw)
        verts, polys = [], []
        for t in targets:
            m = rig.matrix_world.inverted() @ t.matrix_world
            base = len(verts)
            verts += [m @ v.co for v in t.data.vertices]
            polys += [[base + i for i in p.vertices] for p in t.data.polygons]
        tree = BVHTree.FromPolygons(verts, polys)
        z0, z1 = z_range
        rings = int(round((z1 - z0) / ring_step)) + 1
        assert len(obj.data.vertices) == rings * segments, "wrapped() needs the full tube (no slits)"
        normal, depth, limit = {}, np.zeros((rings, segments)), np.full((rings, segments), np.inf)
        for i in range(rings):
            z = z0 + (z1 - z0) * i / (rings - 1)
            for j in range(segments):
                a = 2 * math.pi * j / segments
                p0 = Vector((center[0] + radii[0] * math.cos(a), center[1] + radii[1] * math.sin(a), z))
                n = Vector((math.cos(a) / radii[0], math.sin(a) / radii[1], 0.0)).normalized()
                normal[i, j] = n
                depth[i, j] = (p0 - obj.data.vertices[i * segments + j].co).dot(n)
                hit = tree.ray_cast(p0 + n * 0.4, -n, 0.8)[0]
                if hit is not None:
                    limit[i, j] = (p0 - hit).dot(n) - offset
        good = limit < through
        for j in range(segments):                  # openings bridged ring to ring
            rows = np.where(good[:, j])[0]
            for i in np.where(~good[:, j])[0]:
                below, above = rows[rows < i], rows[rows > i]
                if below.size and above.size:
                    lo, hi = below.max(), above.min()
                    t = (i - lo) / (hi - lo)
                    limit[i, j] = limit[lo, j] * (1.0 - t) + limit[hi, j] * t
                else:
                    limit[i, j] = np.inf
        moved = depth > limit + tolerance
        new = np.where(moved, limit, depth)
        patch = moved.copy()
        for _ in range(relax):                     # the moved vertices and their neighbours, relaxed
            patch = patch | np.roll(patch, 1, 1) | np.roll(patch, -1, 1)
            patch[1:] |= patch[:-1].copy()
            patch[:-1] |= patch[1:].copy()
            pad = np.pad(new, ((1, 1), (0, 0)), mode="edge")
            mean = sum(np.roll(pad, s, 1)[1 + r:rings + 1 + r] for r in (-1, 0, 1) for s in (-1, 0, 1)) / 9.0
            new = np.where(patch, np.minimum(mean, limit), new)
        for (i, j), n in normal.items():
            if new[i, j] != depth[i, j]:
                v = obj.data.vertices[i * segments + j]
                v.co = v.co + n * float(depth[i, j] - new[i, j])
        obj.data.update()
        REPORT["coat_wrap"] = {"openings_bridged": int((~good & np.isfinite(limit)).sum()),
                               "moved_out": int(moved.sum()), "relaxed": int((new != depth).sum()),
                               "deepest_mm": round(float((depth - limit)[moved].max()) * 1000, 1) if moved.any() else 0.0}
        return obj
    return shell


def hem(transfer_weights, segments=40, limit=4):
    """gear_kit.transfer_weights; for the coat, its lowest len(HEM) rings (lamellar() builds it ring by ring
    from the hem, `segments` a ring) then blend in HEM of the skirt's weights read HEM_DROP below each
    vertex (the nearest face of the wrap target, its vertices weighted by inverse distance), keep the
    `limit` largest and normalise. Returns what transfer_weights returns, measured again for the coat."""
    def wrapped(target, sources, *args, **kw):
        result = transfer_weights(target, sources, *args, **kw)
        if target.name != COAT:
            return result
        (source,) = sources
        names = {g.index: g.name for g in source.vertex_groups}
        to_source = source.matrix_world.inverted() @ target.matrix_world
        mesh = source.data
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices for p in mesh.polygons])
        changed = 0
        for ring, share in enumerate(HEM):
            for j in range(segments):
                v = target.data.vertices[ring * segments + j]
                loc, _n, face, _d = tree.find_nearest(to_source @ (v.co - Vector((0.0, 0.0, HEM_DROP))))
                corners = [mesh.vertices[i] for i in mesh.polygons[face].vertices]
                inv = [1.0 / max((c.co - loc).length, 1e-6) for c in corners]
                skirt = {}
                for c, k in zip(corners, inv):
                    for g in c.groups:
                        skirt[names[g.group]] = skirt.get(names[g.group], 0.0) + g.weight * k / sum(inv)
                had = {target.vertex_groups[g.group].name: g.weight for g in v.groups}
                mix = {name: w * (1.0 - share) for name, w in had.items()}
                for name, w in skirt.items():
                    mix[name] = mix.get(name, 0.0) + w * share
                keep = dict(sorted(mix.items(), key=lambda kv: -kv[1])[:limit])
                total = sum(keep.values())
                for name in set(had) - set(keep):
                    target.vertex_groups[name].remove([v.index])
                for name, w in keep.items():
                    group = target.vertex_groups.get(name) or target.vertex_groups.new(name=name)
                    group.add([v.index], w / total, "REPLACE")
                changed += 1
        influences = max(len(v.groups) for v in target.data.vertices)
        error = max(abs(sum(g.weight for g in v.groups) - 1.0) for v in target.data.vertices)
        REPORT["hem_vertices_reweighted"] = changed
        return influences, error
    return wrapped


def cut_liner(liner):
    """The slit liner's faces wholly above LINER_CUT_Z (rest) removed from its own copy of the mesh."""
    liner.data = liner.data.copy()
    bm = bmesh.new()
    bm.from_mesh(liner.data)
    doomed = [f for f in bm.faces if min(v.co.z for v in f.verts) > LINER_CUT_Z]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bm.to_mesh(liner.data)
    bm.free()
    return len(doomed)


def main():
    rig = bpy.data.objects[oc.RIG]
    color = oc.COLORS[UNIT]
    oc.hide_original_props()
    oc.hide(bpy.data.objects["Byzantine_Quilted_Cuirass"])
    for side in ("L", "R"):                    # brass shoulder guards on the padded sleeves (Sol's rule)
        sleeve = bpy.data.objects["Byzantine_Padded_Sleeve_" + side]
        sleeve.data = sleeve.data.copy()
        guard = oc.material("IB_Brass_Shoulder_" + side, tuple(c * 0.86 for c in color[:3]) + (1,), 0.74, 0.34)
        sleeve.data.materials.append(guard)
        slot = len(sleeve.data.materials) - 1
        for face in sleeve.data.polygons:
            if sum(sleeve.data.vertices[i].co.z for i in face.vertices) / len(face.vertices) > 1.32:
                face.material_index = slot
    oc.recolor(bpy.data.objects["Byzantine_Fitted_Helmet"], 0, oc.material("IB_Brass_Helmet", color, 0.88, 0.26))
    body = bpy.data.objects[BODY]
    own, bare = body.data, sleeveless(body)
    shell, transfer = oc.gk.shell_garment, oc.gk.transfer_weights
    body.data, oc.gk.shell_garment, oc.gk.transfer_weights = bare, wrapped(shell), hem(transfer)   # this call only
    try:
        plates, influences, error = oc.lamellar(rig, color)
    finally:
        body.data, oc.gk.shell_garment, oc.gk.transfer_weights = own, shell, transfer
        bpy.data.meshes.remove(bare)
    oc.hide(bpy.data.objects["Shared_Humanoid_Rectangular_Buckle"])
    REPORT["liner_faces_cut"] = cut_liner(bpy.data.objects["Byzantine_Mail_Front_Slit_Liner"])
    backup(OUT)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    print("## saved", OUT, json.dumps({"recipe": "outfit_common Fire_Siphoner armour without the gloves",
                                       "lamellar_plates": len(plates.data.polygons) // 2,
                                       "weight_influences_max": influences, "weight_sum_error_max": error,
                                       **REPORT}))


if __name__ == "__main__":
    main()
