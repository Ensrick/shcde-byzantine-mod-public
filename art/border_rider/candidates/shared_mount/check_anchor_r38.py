"""Check actual projected waist attachment, with rejected R37 negative control.

Silhouette contact in a local waist patch is a limited diagnostic; it cannot
certify anatomy, complete boundary overlap or equipment occlusion.
"""
import json, math, importlib.util
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageFilter, ImageChops

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('compose_r38',HERE/'compose_anchor_r38.py')
compose=importlib.util.module_from_spec(spec)
spec.loader.exec_module(compose)
OUT=compose.OUT

def main():
    report=json.loads((OUT/'manifest.json').read_text())
    compose.REPORT=report
    assert not report['probe'] and len(report['anchors'])==768
    assert report['waist_vertices']==71 and len(report['checks'])==96
    old=json.loads((OUT/'anchor_audit.json').read_text())
    rejected_max=max(math.hypot(*r['r37_rotated_pelvis_xy'][:2]) for r in old['rotation_control'])
    assert rejected_max>.49,'Negative control failed to reproduce rejected drift'
    upper_error=max(a['anchor_error_m'] for k,a in report['anchors'].items() if k.startswith('upper/'))
    assert upper_error<1e-5
    clipped=[]
    for path in (OUT/'layers').rglob('*.png'):
        with Image.open(path) as im:
            assert im.size==(432,432)
            box=im.getchannel('A').getbbox()
            assert box,path
            if box[0]==0 or box[1]==0 or box[2]==432 or box[3]==432:clipped.append(str(path))
    @lru_cache(maxsize=800)
    def waist_patch(family,heading,index):
        center=report['anchors'][f'{family}/{heading}/{index}']['waist_pixel']
        x,y=(round(p) for p in center)
        with Image.open(OUT/'layers'/family/f'f{heading}'/f'{index:02d}.png') as im:
            patch=im.getchannel('A').crop((x-24,y-24,x+24,y+24))
            return patch.point(lambda a:255 if a>=128 else 0)
    contacts=[];max_residual=0.;max_offset=0.;checked=0
    for family in ('standing','moving'):
        for upper in range(32):
          for lower in range(32):
            for horse in range(8):
                low=waist_patch(family,horse,lower).filter(ImageFilter.MaxFilter(3))
                for aim in range(8):
                    key=(family,horse,aim,upper,lower)
                    checked+=1
                    offset,residual=compose.alignment(family,horse,aim,upper,lower,432)
                    max_residual=max(max_residual,residual)
                    max_offset=max(max_offset,math.hypot(*offset))
                    if ImageChops.multiply(low,waist_patch('upper',aim,upper)).getbbox() is None:
                        contacts.append(key)
    result={'rendered_layer_images':768,'rendered_anchor_error_max_m':upper_error,
        'rejected_r37_orbit_max_m':rejected_max,'combinations_checked':checked,
        'composed_anchor_rounding_max_px_at432':max_residual,'attachment_offset_max_px_at432':max_offset,
        'edge_touching_layers':clipped,'waist_silhouette_contact_missing':contacts,
        'fist_error_max_m':max(c['fist_error_m'] for c in report['checks']),
        'scope':'Rendered anchors, nonempty images and local waist silhouette adjacency across all 32 upper phases x 32 lower phases x 64 facing pairs in both states. Patch centers are rounded independently, so this is a coarse silhouette diagnostic; anatomy, exact boundary overlap and occlusion need visual review.',
        'author_review':'pending','installed':False}
    (OUT/'review_checks.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in ('waist_silhouette_contact_missing','scope')}))
    print('Missing waist patch contacts:',len(contacts))
    assert not clipped,'Cropped layers'

if __name__=='__main__':main()
