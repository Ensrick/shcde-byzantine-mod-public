"""Dump a downloaded model's contents (objects, meshes, sizes, materials, images) to the log, read only.

Run through run_blender.ps1 with the source .blend (art/varangian/gear/_source/, never committed):
  pwsh -File art/varangian/gear/run_blender.ps1 -Blend "art/varangian/gear/_source/Viking+Axe.blend" \
       -Script art/varangian/gear/inspect_source.py -Tag inspect_axe
"""

import bpy
from mathutils import Vector


def world_box(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def fmt(v):
    return "(" + ", ".join(f"{x:.4f}" for x in v) + ")"


def main():
    print("## file", bpy.data.filepath, "version", bpy.data.version)
    us = bpy.context.scene.unit_settings
    print("## units", us.system, us.scale_length, us.length_unit)
    for o in bpy.data.objects:
        line = f"## obj {o.name!r} type={o.type} parent={o.parent.name if o.parent else None} " \
               f"loc={fmt(o.location)} rot={fmt(o.rotation_euler)} scale={fmt(o.scale)} dims={fmt(o.dimensions)} " \
               f"hide_render={o.hide_render} collections={[c.name for c in o.users_collection]}"
        if o.type == "MESH":
            me = o.data
            line += f" mesh={me.name!r} v={len(me.vertices)} f={len(me.polygons)} " \
                    f"mats={[m.name if m else None for m in me.materials]} uv={[u.name for u in me.uv_layers]} " \
                    f"mods={[(m.type, m.name) for m in o.modifiers]}"
        print(line)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    box = world_box(meshes)
    if box:
        print("## world box", fmt(box[0]), fmt(box[1]), "size", fmt(box[1] - box[0]))
    for m in bpy.data.materials:
        desc = []
        if m.use_nodes and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    img = n.image
                    desc.append(f"TEX({img.name if img else None})")
                elif n.type == "BSDF_PRINCIPLED":
                    bc = n.inputs["Base Color"]
                    desc.append(f"BSDF(base={fmt(bc.default_value)} linked={bc.is_linked} "
                                f"metal={n.inputs['Metallic'].default_value:.2f} "
                                f"rough={n.inputs['Roughness'].default_value:.2f})")
                else:
                    desc.append(n.type)
        print(f"## mat {m.name!r} users={m.users} diffuse={fmt(m.diffuse_color)} nodes={desc}")
    for img in bpy.data.images:
        print(f"## img {img.name!r} path={img.filepath!r} packed={img.packed_file is not None} size={tuple(img.size)} "
              f"source={img.source} colorspace={img.colorspace_settings.name}")
    for c in bpy.data.collections:
        print(f"## coll {c.name!r} objs={[o.name for o in c.objects]} hide_render={c.hide_render}")


main()
