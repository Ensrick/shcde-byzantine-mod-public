"""Separate review recipes for exact recovered native cycle provenance."""
from pathlib import Path
import ast
OWN=Path(__file__).resolve().parent/'media_review'
text=(OWN/'render.py').read_text()
text=text.replace("assert build['native_steps'] == 361 and build['warmup_frames'] == 240", "assert build['native_steps'] == 301 and build['warmup_frames'] == 120\nassert build['native_review_frames'] == [120, 240]")
text=text.replace("assert sha(source.parent / 'native_samples.npz') == build['native_samples_sha256']", "assert sha(source.parent / 'native_samples.npz') == build['native_samples_sha256']\nimport numpy as np\nraw = np.load(source.parent / 'native_samples.npz')\nassert raw['positions'].shape == (301, 1073, 3)\nassert np.array_equal(raw['review_positions'], raw['positions'][120:241])")
text=text.replace("own / 'render.py'", "own / 'render_recovered.py'")
text=text.replace("'native_saves': 0,", "'native_saves': 0, 'cloth_simulation_frames': list(range(120, 240, 2)),\n    'simulation_to_display_offset': 120, 'loop_seam_unfinished_m': build['review_wrap_gap_m'],")
text=text.replace('Complete R35 raw native-cloth replay under production lighting.', 'Complete recovered R35 raw native120..240 cloth cycle mapped to original actor240..360;28.3cm loop seam unfinished, no synthetic closure. Production lighting.')
path=OWN/'render_recovered.py';assert not path.exists();ast.parse(text);path.write_text(text)
text=(OWN/'package_video.py').read_text().replace("OWN / 'render.py'", "OWN / 'render_recovered.py'").replace("OWN / 'package_video.py'", "OWN / 'package_video_recovered.py'")
text=text.replace("'decoded_frames': len(VIEWS) * FRAME_COUNT,", "'decoded_frames': len(VIEWS) * FRAME_COUNT, 'cloth_simulation_frames': list(range(120, 240, 2)),\n    'simulation_to_display_offset': 120, 'loop_seam_unfinished_m': inputs['quarter'][1]['loop_seam_unfinished_m'],")
text=text.replace('Four complete cloth walks, all 240 frames decoded/contact-sheeted,', 'Four complete recovered native120..240 cloth walks mapped to original actor240..360;28.3cm loop seam unfinished. All240 frames decoded/contact-sheeted,')
path=OWN/'package_video_recovered.py';assert not path.exists();ast.parse(text);path.write_text(text)
print('Separate recovered media recipes frozen; original recipes unchanged')
