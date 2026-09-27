"""Print each material's shader graph (nodes, key settings, links) and each image's mean colour, read only.

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend <source.blend> -Script art/varangian/gear/inspect_nodes.py -Tag nodes
"""

import bpy
import numpy as np


def mean_rgb(img, step=8):
    """Mean of an image's RGB (as stored: sRGB images give display values), sampling every `step` pixel."""
    w, h = img.size
    if not w or not h:
        return None
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[::step, ::step]
    return [round(float(v), 4) for v in px[..., :3].reshape(-1, 3).mean(axis=0)]


def main():
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree):
            continue
        print(f"## material {m.name!r}")
        for n in m.node_tree.nodes:
            extra = ""
            if n.type == "TEX_IMAGE" and n.image:
                extra = f" image={n.image.name!r} interp={n.interpolation} proj={n.projection}"
            if n.type == "MAPPING":
                loc, rot, sca = (n.inputs[k].default_value for k in ("Location", "Rotation", "Scale"))
                extra = f" loc={tuple(round(v, 3) for v in loc)} rot={tuple(round(v, 3) for v in rot)} " \
                        f"scale={tuple(round(v, 3) for v in sca)}"
            if n.type == "UVMAP":
                extra = f" uv={n.uv_map!r}"
            if n.type in ("MATH", "MIX"):
                extra = f" op={getattr(n, 'operation', getattr(n, 'blend_type', ''))} " \
                        f"inputs={[round(i.default_value, 3) if isinstance(i.default_value, float) else '-' for i in n.inputs if hasattr(i, 'default_value')]}"
            print(f"##   node {n.name!r} {n.type}{extra}")
        for link in m.node_tree.links:
            print(f"##   link {link.from_node.name}.{link.from_socket.name} -> {link.to_node.name}.{link.to_socket.name}")
        active = m.node_tree.nodes.active
        print(f"##   active node {active.name if active else None!r}")
    for img in bpy.data.images:
        if img.source == "FILE" and img.size[0]:
            print(f"## image {img.name!r} mean_rgb={mean_rgb(img, step=16 if img.size[0] > 2048 else 4)}")


main()
