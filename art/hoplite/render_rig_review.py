"""Headless front/side bend checks for the deforming Hoplite body and armor.

  blender --background -t 2 --factory-startup art/hoplite/hoplite_rig.blend --python art/hoplite/render_rig_review.py

The saved rig action supplies neutral (1), right-elbow (8), left-knee (16),
left-shoulder (32), left-hip stride (48), and right-wrist (64) poses. Use
``-- --other`` for the shoulder/hip/wrist sheet. These are joint diagnostics,
not game animations.
"""

import os
from pathlib import Path
import sys
import math

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_review as review


def render_sheet(body_only=False, other_joints=False):
    review.ensure_dirs()
    cam, _turn, _catcher = review.setup_scene()
    scene = bpy.context.scene
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True

    layers = bpy.context.view_layer.layer_collection.children
    layers["Hoplite"].exclude = False
    layers["Hoplite_HoldPose_Preview"].exclude = True
    layers["Hoplite_Props"].exclude = True

    hidden = {}
    if body_only:
        for ob in bpy.data.collections["Hoplite"].objects:
            hidden[ob.name] = ob.hide_render
            ob.hide_render = ob.name != "Body"

    w, h = 420, 640
    views = (("front", 0), ("side", 90)) if other_joints else (
        ("front", 0), ("side", 90), ("back", 180))
    poses = (("shoulder", 32), ("hip_stride", 48), ("wrist", 64)) if other_joints else (
        ("neutral", 1), ("elbow", 8), ("knee", 16))
    sheet = review.canvas(len(views) * w, len(poses) * h, (0.55, 0.57, 0.60))
    for row, (pose_name, frame) in enumerate(poses):
        scene.frame_set(frame)
        for col, (view_name, azimuth) in enumerate(views):
            review.aim_ortho(cam, (0, 0, 0.98), h / 300, w, h,
                              elev=math.radians(5), azim=math.radians(azimuth))
            path = os.path.join(review.TMP, f"rig_{'body_' if body_only else ''}{pose_name}_{view_name}.png")
            review.render(path)
            review.paste(sheet, review.load_rgba(path), col * w, row * h)
    stem = "rig_other_joints" if other_joints else (
        "rig_body_bends" if body_only else "rig_armor_bends")
    review.save_rgba(sheet, os.path.join(review.OUT, stem + ".png"))
    for name, old in hidden.items():
        bpy.data.objects[name].hide_render = old
    print("saved", os.path.join(review.OUT, stem + ".png"))


if __name__ == "__main__":
    if "--body" in sys.argv:
        render_sheet(body_only=True)
    else:
        render_sheet(body_only=False, other_joints="--other" in sys.argv)
