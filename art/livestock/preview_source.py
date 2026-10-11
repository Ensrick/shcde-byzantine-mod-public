"""Render unaltered donor model from three angles; source audit, not game art."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-prefix", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    prefix = Path(args.output_prefix)
    if not prefix.is_absolute():
        prefix = Path(__file__).resolve().parents[2] / prefix
    prefix.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.render.film_transparent = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    mesh = next(obj for obj in bpy.data.objects if obj.type == "MESH")
    corners = [mesh.matrix_world @ Vector(p) for p in mesh.bound_box]
    center = sum(corners, Vector()) / len(corners)
    scale = max(max(v[i] for v in corners) - min(v[i] for v in corners)
                for i in range(3)) * 1.55
    camera_data = bpy.data.cameras.new("SourcePreviewCamera")
    camera = bpy.data.objects.new("SourcePreviewCamera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = scale
    scene.frame_set(0)
    for name, degrees in (("front", 0), ("side", 90), ("rear", 180)):
        angle = math.radians(degrees)
        camera.location = center + Vector((math.sin(angle) * 5, -math.cos(angle) * 5, 3.1))
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(prefix) + "_" + name + ".png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
