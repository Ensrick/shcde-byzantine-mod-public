"""Make hash-checked contact-sheet pages covering every rendered R25 frame.

python inspect_frames.py --input out/review --out out/inspection

The input render_manifest.json is authoritative for selected frames and views.
Each view gets 15 images/page, in three columns by five rows at 240 px/image.
No scene load, 3D render, source-PNG modification or file deletion occurs.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
BG = (219,217,209)
LABEL_HEIGHT = 28
PER_PAGE = 15
COLUMNS = 3
ROWS = 5


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def font(size):
    for p in [Path('C:/Windows/Fonts/arial.ttf'),Path('C:/Windows/Fonts/segoeui.ttf')]:
        if p.is_file(): return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=H/'out/review')
    p.add_argument('--out',type=Path,default=H/'out/inspection')
    p.add_argument('--width',type=int,default=240)
    a=p.parse_args()
    if a.width < 64: raise ValueError('Image width must be at least 64 px')
    inp,out=a.input.resolve(),a.out.resolve()
    source_manifest=inp/'render_manifest.json'
    m=json.loads(source_manifest.read_text())
    manifest_hash=sha(source_manifest)
    records=m.get('records',[])
    views=m.get('views',[])
    expected=m.get('frames',[])
    if not records or not views or not expected:
        raise ValueError('Rendered-frame coverage must be nonempty')
    if len(set(views)) != len(views) or any(not re.fullmatch(r'[A-Za-z0-9_]+',v) for v in views):
        raise ValueError('Duplicate or unsafe view name')
    actual=[r['frame'] for r in records]
    if len(set(actual)) != len(actual) or len(set(expected)) != len(expected):
        raise ValueError('Duplicate frame IDs in render manifest')
    if set(actual) != set(expected):
        raise ValueError('Render is incomplete: record frames differ from requested frames')
    records=sorted(records,key=lambda r:r['frame'])
    source_images=[]
    for r in records:
        if not math.isfinite(float(r['t'])): raise ValueError('Nonfinite frame time')
        for view in views:
            if view not in r.get('views',{}): raise ValueError('Missing frame/view record')
            entry=r['views'][view]
            image_path=(inp/entry['image']).resolve()
            if not image_path.is_relative_to(inp):
                raise ValueError('Image path escapes render input directory')
            if not image_path.is_file() or image_path.stat().st_size == 0:
                raise ValueError('Empty or missing PNG: '+str(image_path))
            if sha(image_path) != entry['sha256']:
                raise ValueError('Source PNG hash changed: '+str(image_path))
            with Image.open(image_path) as im:
                if im.format != 'PNG' or min(im.size) <= 0:
                    raise ValueError('Invalid PNG: '+str(image_path))
                im.load()
                if m.get('size_px') and im.size != (m['size_px'],m['size_px']):
                    raise ValueError('Rendered PNG dimensions disagree with manifest')
            source_images.append((image_path,entry['sha256']))
    out.mkdir(parents=True,exist_ok=True)
    output_manifest=out/'inspection_manifest.json'
    if output_manifest.exists():
        old=json.loads(output_manifest.read_text())
        if old.get('render_manifest_sha256') != manifest_hash:
            raise ValueError('Inspection folder belongs to a different render receipt; use a fresh folder')
    label_font=font(14)
    pages=[]
    coverage={view:[] for view in views}
    for view in views:
        for page_index in range(math.ceil(len(records)/PER_PAGE)):
            selected=records[page_index*PER_PAGE:(page_index+1)*PER_PAGE]
            page=Image.new('RGB',(a.width*COLUMNS,(a.width+LABEL_HEIGHT)*ROWS),BG)
            d=ImageDraw.Draw(page)
            for index,r in enumerate(selected):
                x=(index%COLUMNS)*a.width
                y=(index//COLUMNS)*(a.width+LABEL_HEIGHT)
                src=inp/r['views'][view]['image']
                with Image.open(src) as im:
                    image=im.convert('RGB').resize((a.width,a.width),Image.Resampling.LANCZOS)
                page.paste(image,(x,y+LABEL_HEIGHT))
                d.text((x+5,y+6),f"f{r['frame']:03d} | {r['t']:.2f}s | {r['phase']}",fill=(28,28,28),font=label_font)
                coverage[view].append(r['frame'])
            page_path=out/f'{view}_page{page_index+1:02d}.png'
            page.save(page_path)
            pages.append({
                'view':view,'page':page_index+1,'path':str(page_path),
                'frames':[r['frame'] for r in selected],
                'sha256':sha(page_path),'bytes':page_path.stat().st_size,
                'size_px':list(page.size),
            })
    for view,seen in coverage.items():
        if seen != [r['frame'] for r in records] or len(seen) != len(set(seen)):
            raise RuntimeError('Internal contact-sheet frame coverage error for '+view)
    # Confirm that reading and assembling did not modify any source PNG.
    if any(sha(path)!=digest for path,digest in source_images):
        raise RuntimeError('A source PNG changed during contact-sheet assembly')
    receipt={
        'candidate_scene_sha256':m['source_sha256'],
        'render_manifest':str(source_manifest),'render_manifest_sha256':manifest_hash,
        'inspection_script_sha256':sha(__file__),
        'requested_rendered_frames':sorted(expected),
        'coverage':{
            'nonempty':True,'complete_for_rendered_selection':True,
            'each_frame_once_per_view':True,'source_png_hashes_verified':True,
            'source_pngs_unchanged_after_assembly':True,
            'frame_count_per_view':{view:len(seen) for view,seen in coverage.items()},
            'image_count_total':len(source_images),
        },
        'layout':{'columns':COLUMNS,'rows':ROWS,'images_per_page':PER_PAGE,'image_width_px':a.width},
        'pages':pages,'author_approved':False,
        'limitations':[
            'Coverage is every image in this render receipt; frames skipped by the 3D renderer remain unviewed.',
            'PNG decoding, hashes and page coverage do not establish visual quality or anatomical correctness.',
            'Inspect every page and the complete playback before claiming motion review complete.',
        ],
    }
    output_manifest.write_text(json.dumps(receipt,indent=2))
    print(json.dumps({'manifest':str(output_manifest),'coverage':receipt['coverage'],'pages':[p['path'] for p in pages]},indent=2))


if __name__=='__main__': main()
