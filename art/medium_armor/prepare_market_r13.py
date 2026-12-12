"""Separate trade-view artwork from the approved padded inventory icon.
Lossless alpha crop only: no rerender, changed armor pixels, or button edits.
"""
from pathlib import Path
import json,hashlib,copy
from PIL import Image
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=HERE/'gui/r12/manifest.json';manifest=json.loads(base.read_text())
for a in manifest['assets']: assert sha(HERE/a['source'])==a['sha256']
source=HERE/'gui/r10/medium_armor_normal.png';im=Image.open(source).convert('RGBA')
box=im.getbbox();assert box==(11,10,92,94)
market=im.crop(box);assert market.size==(81,84)
# Reconstruct the source byte-for-byte to prove no nontransparent pixel was removed.
roundtrip=Image.new('RGBA',im.size);roundtrip.paste(market,box[:2])
assert all(a==b or (a[3]==0 and b[3]==0) for a,b in zip(im.get_flattened_data(),roundtrip.get_flattened_data()))
out=HERE/'gui/r13';out.mkdir(exist_ok=True);market.save(out/'medium_armor_market.png')
manifest.update(revision='GUI R13',date='2026-10-03',status='author-requested native market sizing correction; pending in-game verdict',
 author_direction='The placement and size of the medium armor icon in the market is a bit off, likely fix the size, and the position will be fine',
 scope='Add losslessly cropped trade-view image; fit to native Heavy trade dimensions preserving aspect ratio. All nine R12 inventory/production assets remain unchanged.',
 baseline_manifest_sha256=sha(base))
manifest['assets'].append({'path':'assets/medium_armor_market.png','source':'gui/r13/medium_armor_market.png','sha256':sha(out/'medium_armor_market.png'),'dimensions':[81,84]})
manifest['market_sizing']={'source':'gui/r10/medium_armor_normal.png','source_sha256':sha(source),'lossless_alpha_crop':list(box),'source_dimensions':[100,100],'crop_dimensions':[81,84],
 'native_reference':'GameSpriteDims[SPRITE_GOODS_LARGE_ARMOUR] / UISprites A021','native_reference_dimensions':[75,73],
 'trade_display':[70,73],'navigation_display':[35,36],'position':'Existing native margins unchanged; inventory padding removed only for trade/neighbor images.'}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('R13 lossless market crop 81x84; native-fitted display 70x73; all nine R12 assets unchanged.')
