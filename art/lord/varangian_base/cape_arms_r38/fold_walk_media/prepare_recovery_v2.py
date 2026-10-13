"""Prepare distinct corrected wrappers; preserve every frozen V1 byte."""
from pathlib import Path
import ast
import json

own = Path(__file__).resolve().parent

def new(name, text):
    path = own / name
    assert not path.exists(), str(path)
    ast.parse(text)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        f.write(text)

common = (own/'media_common.py').read_text()
common = common.replace("NATIVE_BINDING = BANK_ROOT / 'NATIVE_INPUTS.json'", "NATIVE_BINDING = BANK_ROOT / 'NATIVE_INPUTS_V2.json'")
common = common.replace("OUT = BANK_ROOT / 'review'", "OUT = BANK_ROOT / 'review_v2'")
common = common.replace("'FREEZE.json'", "'FREEZE_V2.json'")
common = common.replace("('media_common.py', 'cloth_preview.py', 'render.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py', 'bind_candidate.py', 'package_video.py', 'video_io.py')", "('media_common_v2.py', 'cloth_preview.py', 'render_v2.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py', 'bind_candidate_v2.py', 'package_video_v2.py', 'adopt_side_v2.py', 'video_io.py')")
common = common.replace("root == OUT.resolve()", "root == OUT.resolve()")
common = common.replace("out == OUT.resolve() and not out.is_symlink()", "out in (OUT.resolve(), (OUT/'right_side').resolve(), (OUT/'rear_quarter').resolve()) and not out.is_symlink()")
new('media_common_v2.py', common)

render = (own/'render.py').read_text().replace('from media_common import', 'from media_common_v2 import')
render = render.replace("'media_fold_walk_v1'", "'media_fold_walk_v2'").replace("'FREEZE.json'", "'FREEZE_V2.json'").replace("'NATIVE_INPUTS.json'", "'NATIVE_INPUTS_V2.json'")
render = render.replace('frame_numbers=[], dimensions=list(STILL_SIZE),\n                          playback_fps=None, duration_seconds=None', 'frame_numbers=list(FRAMES), dimensions=list(SIZE),\n                          playback_fps=FPS, duration_seconds=SECONDS')
render = render.replace("'expected_frames': 0", "'expected_frames': len(FRAMES)")
assert 'frame_numbers=[]' not in render and 'playback_fps=None' not in render
new('render_v2.py', render)

binding = (own/'bind_candidate.py').read_text().replace('import media_common as c', 'import media_common_v2 as c').replace("'FREEZE.json'", "'FREEZE_V2.json'")
binding = binding.replace('native pre-image binding v1', 'native corrected metadata binding v2')
binding = binding.replace("'pixels_before_binding': 0,", "'new_pixels_before_binding': 0, 'prior_v1_pixel_adoption': 'Separately pinned actual original PNG bytes; no regenerated pixels claimed',")
new('bind_candidate_v2.py', binding)

package = (own/'package_video.py').read_text().replace('from media_common import', 'from media_common_v2 import')
package = package.replace("'media_fold_walk_v1'", "'media_fold_walk_v2'")
package = package.replace("parser.add_argument('--resume', action='store_true')", "parser.add_argument('--resume', action='store_true')\n    parser.add_argument('--view', choices=('all', *VIEWS), default='all')")
package = package.replace("bank, out = bank_path(args.root, args.bank), owned_out(args.out)", "views = tuple(VIEWS) if args.view == 'all' else (args.view,)\n    destination = args.out if args.view == 'all' else args.out/args.view\n    bank, out = bank_path(args.root, args.bank), owned_out(destination)")
package = package.replace('for view in VIEWS:', 'for view in views:')
package = package.replace("sources['right_side'][1]", "next(iter(sources.values()))[1]")
package = package.replace("'views': list(VIEWS)", "'views': list(views)")
package = package.replace("'source_and_decoded_frames_pixel_guarded': 120", "'source_and_decoded_frames_pixel_guarded': 60*len(views)")
package = package.replace("'decoded_frames': 120", "'decoded_frames': 60*len(views)")
package = package.replace("'COMPLETE TWO-VIEW MP4 TRANSPORT; COMPLETE VISUAL REVIEW PENDING'", "'COMPLETE REQUESTED VIEW MP4 TRANSPORT; COMPLETE VISUAL REVIEW PENDING'")
package = package.replace("'Two complete native replay walks, two unchanged native-rendered stills and six full-resolution JPG sheets covering all120 decoded video frames. No GIF, ZIP, raster retouch or native saves.'", "f'{len(views)} complete native replay walks, unchanged native-rendered stills and full-resolution JPG sheets covering all{60*len(views)} decoded frames. Adoption provenance is in individual render/image receipts. No GIF, ZIP, raster retouch or native saves.'")
new('package_video_v2.py', package)
print('Prepared four distinct V2 wrappers; V1 remains untouched.', flush=True)
