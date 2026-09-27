"""Export the Kenchoo body's unchanged UV triangles for albedo-only variants.

Run in headless Blender. The output is ignored scratch; the proof .blend and its
normal map are never modified. The generated UV data lets Pillow mark precisely
which texels belong to the body and the four lower legs.
"""

import argparse
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DEFAULT_PROOF = REPO / "art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend"
DEFAULT_OUT = HERE / "_work/uv_triangles.npz"
DEFAULT_ALBEDO = HERE / "_work/textures/kenchoo_source_packed.png"
BODY = "Kenchoo_Body_CC0_Gaits_PROOF"
LOWER_GROUPS = {"BackLowerLeg.L", "BackLowerLeg.R", "FrontLowerLeg.L", "FrontLowerLeg.R",
                "FF.L", "FF.R", "FFB.L", "FFB.R"}
HEAD_GROUPS = {"Head", "Neck1", "Neck2", "Neck3", "Ear1.L", "Ear1.R", "Ear4.L", "Ear4.R"}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", type=Path, default=DEFAULT_PROOF)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--albedo-out", type=Path, default=DEFAULT_ALBEDO)
    args = parser.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=str(args.proof))
    body = bpy.data.objects[BODY]
    if body.type != "MESH" or body.data.uv_layers.active.name != "UVMap":
        raise RuntimeError("Kenchoo body mesh or UVMap changed")
    if len(body.data.materials) != 1 or body.data.materials[0].name != "defaultMat":
        raise RuntimeError("Kenchoo defaultMat topology changed")
    names = {group.index: group.name for group in body.vertex_groups}
    vertices = body.data.vertices
    uv = body.data.uv_layers.active.data
    tris, lower, head = [], [], []
    for face in body.data.polygons:
        loops = list(face.loop_indices)
        if len(loops) < 3:
            continue
        for i in range(1, len(loops) - 1):
            corners = (loops[0], loops[i], loops[i + 1])
            coords = [tuple(uv[j].uv) for j in corners]
            if any(not np.isfinite(c).all() for c in coords):
                raise RuntimeError(f"Non-finite UV on face {face.index}")
            tris.append(coords)
            # The lower-leg bone groups stay constant through the 32 gait poses.
            # Use the strongest skin weight at each UV triangle corner, not its
            # deformed height, so the coat mask never crawls during a stride.
            selected = 0
            head_selected = 0
            for j in corners:
                vertex = vertices[body.data.loops[j].vertex_index]
                if vertex.groups:
                    strongest = max(vertex.groups, key=lambda item: item.weight)
                    name = names[strongest.group]
                    selected += name in LOWER_GROUPS
                    head_selected += name in HEAD_GROUPS
            lower.append(selected >= 2)
            head.append(head_selected >= 2)
    tris = np.asarray(tris, dtype=np.float32)
    lower = np.asarray(lower, dtype=np.uint8)
    head = np.asarray(head, dtype=np.uint8)
    if len(tris) < 10000 or np.count_nonzero(lower) < 500:
        raise RuntimeError(f"Unexpected Kenchoo UV/leg topology: {len(tris)} triangles, {lower.sum()} lower; groups {sorted(names.values())}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, triangles=tris, lower=lower, head=head,
                        proof_sha256=hashlib.sha256(args.proof.read_bytes()).hexdigest())
    material = body.data.materials[0]
    albedo = material.node_tree.nodes.get("Image Texture")
    if albedo is None or albedo.image is None or albedo.image.packed_file is None:
        raise RuntimeError("Kenchoo proof lost its packed body albedo")
    packed = bytes(albedo.image.packed_file.data)
    if not packed.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Kenchoo packed body albedo is not a PNG")
    args.albedo_out.parent.mkdir(parents=True, exist_ok=True)
    args.albedo_out.write_bytes(packed)
    images = [(node.name, node.image.name, node.image.filepath)
              for node in material.node_tree.nodes if node.type == "TEX_IMAGE" and node.image]
    links = [(link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name)
             for link in material.node_tree.links]
    mix = material.node_tree.nodes.get("Mix")
    mix_info = {"data_type": mix.data_type, "inputs": [(socket.identifier, socket.enabled,
                 tuple(socket.default_value) if hasattr(socket.default_value, "__iter__") else socket.default_value)
                 for socket in mix.inputs if hasattr(socket, "default_value")]}
    print({"uv_triangles": len(tris), "lower_leg_triangles": int(lower.sum()),
           "head_triangles": int(head.sum()),
           "uv_range": [float(tris.min()), float(tris.max())], "material_images": images,
           "material_links": links, "mix": mix_info,
           "out": str(args.out), "packed_albedo": str(args.albedo_out),
           "packed_albedo_sha256": hashlib.sha256(packed).hexdigest()})


if __name__ == "__main__":
    main()
