"""Headless six-cycle movie and eight-facing native-size review sheet."""

from math import cos, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import anim_cookbook as ac  # noqa: E402

BLEND = HERE / "Playbook_Walk_Pilot_CANDIDATE.blend"
REVIEW = HERE / "review"
ACTION = "PILOT_Walk_Baked_Review"
MOVIE = REVIEW / "playbook_walk_six_cycles_30fps.mp4"


def camera_at(yaw_degrees, scale):
    camera = bpy.context.scene.camera
    angle = radians(yaw_degrees)
    target = Vector((0, 0, 0.88))
    horizontal = 4.5
    camera.location = target + Vector((sin(angle) * horizontal,
                                       -cos(angle) * horizontal,
                                       2.60))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale


def main():
    assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    ac.play(rig, bpy.data.actions[ACTION])
    REVIEW.mkdir(exist_ok=True)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.resolution_percentage = 100
    scene.render.use_sequencer = False
    scene.render.image_settings.color_mode = "RGBA"

    paths = []
    scene.render.resolution_x, scene.render.resolution_y = 96, 120
    scene.render.image_settings.file_format = "PNG"
    for facing in range(8):
        camera_at(facing * 45, 2.13)
        for frame in (0, 8, 16):
            scene.frame_set(frame)
            path = REVIEW / f"facing_{facing}_f{frame:02d}.png"
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            paths.append(str(path))
    ac.contact_sheet(paths, 3, str(REVIEW / "eight_facings_three_phases_sprite_scale.png"))

    camera_at(30, 2.45)
    scene.render.resolution_x, scene.render.resolution_y = 360, 450
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.frame_start, scene.frame_end = 0, 31
    with TemporaryDirectory(prefix="byzantine_playbook_walk_") as tmp:
        one_cycle = Path(tmp) / "one_cycle.mp4"
        scene.render.filepath = str(one_cycle)
        bpy.ops.render.render(animation=True)
        assert one_cycle.is_file() and one_cycle.stat().st_size > 0
        assert scene.sequence_editor is None or not tuple(scene.sequence_editor.strips)
        editor = scene.sequence_editor_create()
        for index in range(6):
            strip = editor.strips.new_movie(
                f"pilot cycle {index+1}", str(one_cycle), channel=1, frame_start=index*32)
            assert strip.frame_duration == 32
        scene.render.use_sequencer = True
        scene.render.use_compositing = False
        scene.frame_end = 191
        scene.render.filepath = str(MOVIE)
        bpy.ops.render.render(animation=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
    movie = bpy.data.movieclips.load(str(MOVIE))
    assert tuple(movie.size) == (360, 450)
    assert movie.frame_duration == 192
    print("REVIEW_MOVIE", MOVIE)
    print("REVIEW_SHEET", REVIEW / "eight_facings_three_phases_sprite_scale.png")


if __name__ == "__main__":
    main()
