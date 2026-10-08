"""Label and copy exact R36 production pixels without changing native imagery."""
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
REVIEW = ROOT / 'art/hoplite/review/dig_elbow_outward_r36'
spec = importlib.util.spec_from_file_location('direction_layout', H.parent / 'dig_reset_r34/assemble_author_directions.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    check = json.loads((H / 'out/reopened.json').read_bytes())
    digest = check['candidate']['sha256']
    assert sha(ROOT / check['candidate']['path']) == digest
    assert check['guard']['passed']
    REVIEW.mkdir(parents=True, exist_ok=True)
    records = {}
    for kind in ('full_equipped', 'upper_unobstructed'):
        raw = H / 'out/review' / kind
        manifest = json.loads((raw / 'render_manifest.json').read_bytes())
        assert manifest['source_sha256'] == digest
        public = REVIEW / kind
        public.mkdir(exist_ok=True)
        for view in manifest['views']:
            src = raw / view / 'f00001.png'
            assert sha(src) == manifest['records'][0]['views'][view]['sha256']
            dst = public / view
            dst.mkdir(exist_ok=True)
            shutil.copy2(src, dst / src.name)
        (public / 'render_manifest.json').write_text(json.dumps(layout.portable(manifest), indent=2) + '\n', encoding='utf-8')
        records[kind] = {'public_manifest_sha256': sha(public / 'render_manifest.json'), 'views': manifest['views']}
    layout.sheet(REVIEW / 'full_equipped', 'Small outward left elbow correction',
                 'Fixed grips, tool, body and head. Clothing overlap remains open.', REVIEW / 'full_equipped_four_directions.png')
    layout.sheet(REVIEW / 'upper_unobstructed', 'Left arm - four direction inspection',
                 'Shield hidden for inspection. Full dig development follows separately.', REVIEW / 'arms_four_directions.png')
    board = Image.new('RGB', (1660, 966), '#eeece6')
    draw = ImageDraw.Draw(board)
    draw.text((20,12), 'Left elbow - small outward adjustment', fill='#222222', font=layout.font(35))
    for x, label, path in (
        (20, 'Previous R35', ROOT / 'art/hoplite/review/dig_left_hinge_r35/upper_unobstructed/front/f00001.png'),
        (840, 'Current R36 - hands unchanged', REVIEW / 'upper_unobstructed/front/f00001.png')):
        draw.text((x,68), label, fill='#444444', font=layout.font(28))
        with Image.open(path) as img:
            assert img.size == (800,800)
            board.paste(img.convert('RGB'), (x,126))
    board.save(REVIEW / 'left_elbow_before_after.png')
    manifest = {'status': 'STATIC_DIAGNOSTIC_GEOMETRY_REFUSED_AUTHOR_PENDING',
                'source_sha256': digest, 'scope': 'One initial hold only; full motion is a separate R36 branch.',
                'native_upper_body_passed': True, 'equipped_geometry_passed': False,
                'remaining_failure': 'Nine new LH arm/cuirass triangle identities and148 combined crossing pairs; visible left sleeve/shoulder defects.',
                'independent_check': check['candidate'], 'records': records,
                'boards': {n:sha(REVIEW/n) for n in ('full_equipped_four_directions.png','arms_four_directions.png','left_elbow_before_after.png')},
                'assembler_sha256':sha(__file__), 'author_approved':False, 'installed':False}
    (REVIEW / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    (REVIEW / 'changes.md').write_text('Small outward/downward left elbow adjustment; fixed shoulder and complete hand matrix.\nBody, head, right arm, shovel, feet and fingers retained.\nOriginal native hinge and physical caps pass; clothing overlap remains open.\nFour equipped views and four close views plus matched front comparison.\nUser also authorizes complete dig development in a separate branch; no game export.\n', encoding='utf-8')
    print(REVIEW)

if __name__ == '__main__':
    main()
