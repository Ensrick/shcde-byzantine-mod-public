"""Headless Blender source audit: blender -b MODEL.blend --python THIS -- --output FILE.json."""
import argparse
import json
import sys
from pathlib import Path

import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    result = {
        "blend": Path(bpy.data.filepath).name,
        "objects": [],
        "actions": [],
        "images": [],
        "materials": [],
    }
    for obj in bpy.data.objects:
        row = {"name": obj.name, "type": obj.type, "parent": obj.parent.name if obj.parent else None}
        if obj.type == "MESH":
            row.update(vertices=len(obj.data.vertices), polygons=len(obj.data.polygons),
                       dimensions=[round(float(v), 5) for v in obj.dimensions],
                       material_slots=[slot.name for slot in obj.material_slots])
        elif obj.type == "ARMATURE":
            row["bones"] = [bone.name for bone in obj.data.bones]
        result["objects"].append(row)
    for action in bpy.data.actions:
        result["actions"].append({"name": action.name,
                                  "frame_range": [round(float(v), 3) for v in action.frame_range]})
    for image in bpy.data.images:
        result["images"].append({"name": image.name, "size": list(image.size),
                                 "packed": bool(image.packed_file),
                                 "path": image.filepath.replace("\\", "/")})
    for material in bpy.data.materials:
        result["materials"].append({"name": material.name,
                                     "nodes": bool(material.use_nodes)})
    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
