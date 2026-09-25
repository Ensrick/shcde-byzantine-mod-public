"""Render saved spearman actions as three-loop, 30 fps MP4 previews.

Run headlessly with Blender 4.4 and ``shared_spearman.blend`` as the input file.
The default remains the spear thrust. Pass ``-- --action idle`` or
``-- --action walk`` to render those actions. Output goes in ``review/``;
the loaded model, actions, and .blend file are not saved or changed on disk.
"""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
SOURCE_BLEND = HERE / "shared_spearman.blend"
LOOPS = 3
ACTION_SPECS = {
    "thrust": ("Byzantine_Spear_Underarm_Thrust", 37, "thrust_preview_30fps.mp4"),
    "idle": ("Byzantine_Spear_Guard_Idle", 61, "guard_idle_preview_30fps.mp4"),
    "walk": ("Byzantine_Walk_Carry", 33, "walk_carry_preview_30fps.mp4"),
}


def selected_action():
    # Blender consumes its arguments before --; everything after it belongs
    # to this script. With no extra arguments, preserve the original thrust
    # command and output name.
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", choices=ACTION_SPECS, default="thrust")
    return parser.parse_args(args).action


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
    action_key = selected_action()
    action_name, frame_count, output_name = ACTION_SPECS[action_key]
    output = HERE / "review" / output_name
    assert Path(bpy.data.filepath).resolve() == SOURCE_BLEND.resolve(), (
        "Open shared_spearman.blend as the Blender CLI input"
    )
    scene = bpy.context.scene
    rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
    action = bpy.data.actions[action_name]
    assert len(action.slots) == 1
    assert tuple(round(value) for value in action.frame_range) == (0, frame_count - 1)
    assert not rig.animation_data or rig.animation_data.action is None
    assert scene.sequence_editor is None or not tuple(scene.sequence_editor.strips)
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = action.slots[0]

    # Match the three-quarter stills, with enough space for the full spear in
    # upright guard, walking, and horizontal strike frames.
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 3.30
    scene.camera.location = Vector((-2.7, -5.0, 2.2))
    scene.camera.rotation_euler = (
        Vector((0, 0, 1.35)) - scene.camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.use_sequencer = False
    scene.frame_start = 0
    scene.frame_end = frame_count - 1
    output.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix=f"byzantine_{action_key}_preview_") as temp_dir:
        single_pass = Path(temp_dir) / "single_pass.mp4"
        set_video_output(scene, single_pass)
        bpy.ops.render.render(animation=True)
        assert single_pass.is_file() and single_pass.stat().st_size > 0

        # Blender's Video Sequence Editor repeats the encoded action pass;
        # this preserves the intended 30 fps action timing without re-rendering
        # the 3D scene or relying on an external FFmpeg installation.
        editor = scene.sequence_editor_create()
        for index in range(LOOPS):
            strip = editor.strips.new_movie(
                f"{action_key} {index + 1}",
                str(single_pass),
                channel=1,
                frame_start=index * frame_count,
            )
            assert strip.frame_duration == frame_count
            assert strip.frame_final_end == (index + 1) * frame_count
        scene.render.use_sequencer = True
        scene.render.use_compositing = False
        scene.frame_end = frame_count * LOOPS - 1
        set_video_output(scene, output)
        bpy.ops.render.render(animation=True)

        # On Windows the sequencer keeps the intermediate movie open until its
        # scene is unloaded. Release it before TemporaryDirectory cleans up.
        bpy.ops.wm.read_factory_settings(use_empty=True)

    assert output.is_file() and output.stat().st_size > 0
    clip = bpy.data.movieclips.load(str(output))
    assert tuple(clip.size) == (720, 880)
    assert clip.frame_duration == frame_count * LOOPS
    duration_seconds = frame_count * LOOPS / 30
    print(
        "ACTION_PREVIEW", action_key, output, "H264", "720x880", "30fps",
        f"{frame_count * LOOPS}frames", f"{duration_seconds:.2f}s",
    )


if __name__ == "__main__":
    main()
