"""Render a six-cycle review movie from the isolated V2 walk candidate.

Run headlessly with Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend as input.
Only a review MP4 is written; the loaded blend is never saved or changed.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
BLEND = HERE / "Byzantine_Walk_Carry_MIXED_V2_CANDIDATE.blend"
OUTPUT = HERE / "review_v2" / "mixed_v2_walk_six_loops_30fps.mp4"
ACTION = "CANDIDATE_Byzantine_Walk_Carry_Mixed_V2"
FRAMES_PER_CYCLE = 32  # Key 32 equals key 0; omit the duplicate at the seam.
LOOPS = 6


def output_settings(scene, path):
    scene.render.resolution_x = 540
    scene.render.resolution_y = 660
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = str(path)


def main():
    assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    action = bpy.data.actions[ACTION]
    assert tuple(round(v) for v in action.frame_range) == (0, 32)
    assert not rig.animation_data or rig.animation_data.action is None
    assert scene.sequence_editor is None or not tuple(scene.sequence_editor.strips)
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.camera.location = Vector((-2.7, -5.0, 2.2))
    scene.camera.rotation_euler = (
        Vector((0, 0, 1.35)) - scene.camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 3.30
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.use_sequencer = False
    scene.frame_start = 0
    scene.frame_end = FRAMES_PER_CYCLE - 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="byzantine_walk_loop_") as temp_dir:
        single = Path(temp_dir) / "single_cycle.mp4"
        output_settings(scene, single)
        bpy.ops.render.render(animation=True)
        assert single.is_file() and single.stat().st_size > 0

        editor = scene.sequence_editor_create()
        for index in range(LOOPS):
            strip = editor.strips.new_movie(
                f"walk {index + 1}", str(single), channel=1,
                frame_start=index * FRAMES_PER_CYCLE,
            )
            assert strip.frame_duration == FRAMES_PER_CYCLE
        scene.render.use_sequencer = True
        scene.render.use_compositing = False
        scene.frame_end = FRAMES_PER_CYCLE * LOOPS - 1
        output_settings(scene, OUTPUT)
        bpy.ops.render.render(animation=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)

    assert OUTPUT.is_file() and OUTPUT.stat().st_size > 0
    movie = bpy.data.movieclips.load(str(OUTPUT))
    assert tuple(movie.size) == (540, 660)
    assert movie.frame_duration == FRAMES_PER_CYCLE * LOOPS
    print("SIX_LOOP_REVIEW", OUTPUT, "192 frames", "6.4 seconds", "30 fps")


if __name__ == "__main__":
    main()
