"""Native-frame review transport, generic native clock, no saved art changes."""
import bpy,sys,json
from pathlib import Path
folder=Path(sys.argv[-2]);out=Path(sys.argv[-1]);assert not out.exists()
receipt=json.loads((folder.parent/'receipt.json').read_text());frames=sorted(folder.glob('frame_*.png'));assert len(frames)==181
assert [p.name for p in frames]==[f'frame_{i:03d}.png' for i in range(1,182)]
sc=bpy.data.scenes.new('Exact native action review video');sc.sequence_editor_create();strips=sc.sequence_editor.strips
strip=strips.new_image('181 native samples',str(frames[0]),channel=1,frame_start=1)
for p in frames[1:]:strip.elements.append(p.name)
sc.frame_start=1;sc.frame_end=181;sc.render.fps=receipt['fps'];sc.render.fps_base=1
size=bpy.data.images.load(str(frames[0])).size[:];sc.render.resolution_x,sc.render.resolution_y=size;sc.render.resolution_percentage=100
sc.render.use_sequencer=True;sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD';sc.render.filepath=str(out)
bpy.context.window.scene=sc;assert bpy.context.scene==sc
bpy.ops.render.render(animation=True,scene=sc.name);assert out.exists() and out.stat().st_size>10000
out.with_suffix('.json').write_text(json.dumps(dict(fps=sc.render.fps,frames=181,source_frames=receipt['native_frames'],native_clock=receipt['native_frames'],dimensions=size,source_directory=str(folder),candidate_sha256=receipt['candidate_sha256'],duration_seconds=181/sc.render.fps,source_scope=receipt.get('scope'),scope='Complete rendered action transport; no interpolated or generated video frames. Derived 3D loop closure, where declared by the source receipt, is retained.'),indent=2))
print('## Native action video',out,flush=True)
