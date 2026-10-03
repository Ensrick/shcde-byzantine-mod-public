"""Validate R48 media and preserved inputs; no automatic aesthetic verdict."""
import hashlib,json,re
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[4]
OUT=ROOT/'art/border_rider/review/all_sides_r48'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    media={};source_count=0;png_count=0
    for name in ('bows_media_receipt.json','spears_media_receipt.json'):
        receipt=json.loads((OUT/name).read_text(encoding='utf-8'))
        composer=ROOT/'art/border_rider/candidates/shared_mount/compose_all_sides_r48.py'
        assert receipt['composer_sha256']==sha(composer)
        for source,digest in receipt['source_files_sha256'].items():
            assert sha(Path(source))==digest,source
            source_count+=1
        for filename,expected in receipt['media'].items():
            path=OUT/filename;assert sha(path)==expected['sha256']
            assert path.stat().st_size==expected['size_bytes']<5_000_000
            with Image.open(path) as clip:
                duration=0
                for i in range(clip.n_frames):
                    clip.seek(i);clip.convert('RGB').load();duration+=clip.info['duration']
                assert duration==expected['duration_ms']
                if '_side' in filename and '_all_sides' not in filename:
                    assert clip.size==((432,464) if filename.startswith('bow_') else (480,512))
                media[filename]={'decoded_frames':clip.n_frames,'duration_ms':duration,
                    'size_bytes':path.stat().st_size,'resolution':list(clip.size)}
    assert len(media)==36
    for name,count in (('low_thrust_receipt.json',200),('earlier_spear_receipt.json',144)):
        receipt=json.loads((OUT/name).read_text(encoding='utf-8'))
        assert len(receipt['rendered_files_sha256'])==count
        for filename,digest in receipt['rendered_files_sha256'].items():
            path=OUT/filename;assert sha(path)==digest
            with Image.open(path) as im:
                box=im.getchannel('A').getbbox()
                assert im.size==(480,480) and box and min(box)>0 and max(box)<480,(path,box)
            png_count+=1
    low=json.loads((OUT/'low_thrust_receipt.json').read_text(encoding='utf-8'))
    assert sha(Path(low['candidate_scene']))==low['candidate_sha256']
    old=json.loads((OUT/'earlier_spear_receipt.json').read_text(encoding='utf-8'))
    for filename,digest in old['source_sha256'].items():assert sha(ROOT/filename)==digest,filename
    links=re.findall(r'\]\(([^)]+)\)',(OUT/'README.md').read_text(encoding='utf-8'))
    for link in links:assert (OUT/link).is_file(),link
    report={'scope':'R48 render/input hashes, all GIF decode/timing/size checks, original individual-view resolution, and full-figure PNG alpha bounds. No new anatomical checks.',
        'media':media,'rendered_pngs_verified':png_count,'composer_source_rechecks':source_count,
        'readme_links_verified':len(links),'r47_native_scene_preserved':True,'r40_frozen_inputs_preserved':True,
        'visual_inspection':'Four overview stills, plus seven real GIF phases for every side of each action (224 thumbnails). Full horse remains visible; no gross rider/horse separation in the inspected bow phases. Not a continuous-motion or aesthetic certification.',
        'visual_phases':{'low_thrust':[0,4,8,12,16,20,23],'earlier_spear_cycle':[0,3,6,8,11,15,17],
            'bow_standing':[0,13,26,38,52,65,77],'bow_moving':[0,13,26,38,52,65,77]},
        'known_limits':['Older upper spear cycle retains original R40 anatomy/contact limits.',
            'Bow shield is hidden in the R38 source; shield fitting, bow deformation and arrow/string contacts remain unresolved.',
            'Independent horse clock resets at the 3.9-second bow GIF boundary; not a common gait/shot loop period.'],
        'author_review':'pending','installed':False}
    (OUT/'review_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Verified',len(media),'GIFs,',png_count,'full-figure PNGs and',len(links),'review links.')

if __name__=='__main__':main()
