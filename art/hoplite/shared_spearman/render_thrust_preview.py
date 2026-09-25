"""Render the saved spearman's 30 fps spear thrust as a three-loop MP4.

Run headlessly with Blender 4.4 and ``shared_spearman.blend`` as the input file.
Only ``review/thrust_preview_30fps.mp4`` is written beside this script; the
loaded model, action, and .blend file are not saved or changed on disk.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
SOURCE_BLEND = HERE / "shared_spearman.blend"
OUTPUT = HERE / "review" / "thrust_preview_30fps.mp4"
ACTION_NAME = "Byzantine_Spear_Underarm_Thrust"
FRAME_COUNT = 37
LOOPS = 3


def set_video_output(scene, path):
    scene.render.resolution_x = 720
    scene.render.resolution_y = 880
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = str(path)


def main():
    assert Path(bpy.data.filepath).resolve() == SOURCE_BLEND.resolve(), (
        "Open shared_spearman.blend as the Blender CLI input"
    )
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    action = bpy.data.actions[ACTION_NAME]
    assert len(action.slots) == 1
    assert tuple(round(value) for value in action.frame_range) == (0, 36)
    assert not rig.animation_data or rig.animation_data.action is None
    assert scene.sequence_editor is None or not tuple(scene.sequence_editor.strips)
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]

    # Match the three-quarter stills, with enough space for the full spear at
    # both the upright guard and horizontal strike.
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 3.30
    scene.camera.location = Vector((-2.7, -5.0, 2.2))
    scene.camera.rotation_euler = (
        Vector((0, 0, 1.35)) - scene.camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.use_sequencer = False
    scene.frame_start = 0
    scene.frame_end = FRAME_COUNT - 1
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="byzantine_thrust_preview_") as temp_dir:
        single_pass = Path(temp_dir) / "thrust_single_pass.mp4"
        set_video_output(scene, single_pass)
        bpy.ops.render.render(animation=True)
        assert single_pass.is_file() and single_pass.stat().st_size > 0

        # Blender's Video Sequence Editor repeats the encoded 37-frame pass;
        # this preserves the intended 30 fps action timing without re-rendering
        # the 3D scene or relying on an external FFmpeg installation.
        editor = scene.sequence_editor_create()
        for index in range(LOOPS):
            strip = editor.strips.new_movie(
                f"Spear thrust {index + 1}",
                str(single_pass),
                channel=1,
                frame_start=index * FRAME_COUNT,
            )
            assert strip.frame_duration == FRAME_COUNT
            assert strip.frame_final_end == (index + 1) * FRAME_COUNT
        scene.render.use_sequencer = True
        scene.render.use_compositing = False
        scene.frame_end = FRAME_COUNT * LOOPS - 1
        set_video_output(scene, OUTPUT)
        bpy.ops.render.render(animation=True)

        # On Windows the sequencer keeps the intermediate movie open until its
        # scene is unloaded. Release it before TemporaryDirectory cleans up.
        bpy.ops.wm.read_factory_settings(use_empty=True)

    assert OUTPUT.is_file() and OUTPUT.stat().st_size > 0
    clip = bpy.data.movieclips.load(str(OUTPUT))
    assert tuple(clip.size) == (720, 880)
    assert clip.frame_duration == FRAME_COUNT * LOOPS
    print("THRUST_PREVIEW", OUTPUT, "H264", "720x880", "30fps", "111frames", "3.7s")


if __name__ == "__main__":
    main()
