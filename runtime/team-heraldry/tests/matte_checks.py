"""Exercise wrong-bank rejection and the actual prepared atlas pairing path."""
import hashlib,importlib.util,json,uuid
from pathlib import Path
import numpy as np
from PIL import Image

H=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('white_atlas_pair',H.parent/'pair_white_atlas.py')
pairing=importlib.util.module_from_spec(sp);sp.loader.exec_module(pairing)
checks=0
def refused(fn):
    global checks
    try:fn()
    except AssertionError:checks+=1;return
    raise RuntimeError('Invalid companion was accepted')

a=np.zeros((8,8,4),dtype=np.uint8);a[2:6,2:6]=[210,170,75,255];a[1,3]=[210,170,75,100]
b=a.copy();b[:,:,:3]=[240,240,240];b[1,3,3]=111
result,report=pairing.freeze_matte(a,b)
assert report['changed_edge_pixels']==1 and report['maximum_raw_alpha_delta']==11
assert np.array_equal(result[:,:,3],a[:,:,3]) and np.array_equal(result[:,:,:3],b[:,:,:3]);checks+=1
refused(lambda:pairing.freeze_matte(a,b[:7]))
bad=b.copy();bad[3,3,3]=0;refused(lambda:pairing.freeze_matte(a,bad))
bad=b.copy();bad[1,3,3]=200;refused(lambda:pairing.freeze_matte(a,bad))

base=Path('C:/CodexArtReviews/yellow_team_heraldry_r1/matte_fixture')/uuid.uuid4().hex
normal=base/'normal';white=base/'white'
mask=np.zeros_like(a);mask[:,:,3]=a[:,:,3]
table=b'key\tpage\tx\ty\tw\th\tpx\tpy\nfixture-0\t0\t0\t0\t8\t8\t0.5\t0.5\n'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
for folder,pixels in ((normal,a),(white,b)):
    folder.mkdir(parents=True)
    Image.fromarray(pixels).save(folder/'page0.png');Image.fromarray(mask).save(folder/'page0_m.png')
    (folder/'frames.tsv').write_bytes(table)
    manifest={'schema':'byzantine_preview_assets/1','unit':'Fixture','file':'fixture','frames':1,'normal':1,'alternate':0,'spriteScale':1,
        'framesSha256':sha(folder/'frames.tsv'),'pages':[{'name':'page0.png','mask':'page0_m.png','width':8,'height':8,
        'sha256':sha(folder/'page0.png'),'maskSha256':sha(folder/'page0_m.png')}]}
    (folder/'manifest.json').write_text(json.dumps(manifest))
out=base/'paired';pages=pairing.pair(normal,white,out)
assert np.array_equal(np.array(Image.open(out/'page0.png')),result)
assert (out/'frames.tsv').read_bytes()==table
assert (out/'page0_m.png').read_bytes()==(normal/'page0_m.png').read_bytes();checks+=1
# A changed mask cannot be concealed by freezing the alpha.
changed_mask=mask.copy();changed_mask[3,3,0]=255
Image.fromarray(changed_mask).save(white/'page0_m.png')
manifest=json.loads((white/'manifest.json').read_text());manifest['pages'][0]['maskSha256']=sha(white/'page0_m.png')
(white/'manifest.json').write_text(json.dumps(manifest))
refused(lambda:pairing.pair(normal,white,base/'bad_mask'))
print('PASS:',checks,'matte/pairing checks; only synthetic fixtures written outside game')
(base.parent.parent/'matte_checks.json').write_text(json.dumps({'checks':checks,'fixture':str(base),'status':'offline pairing guards only; no game hook test'},indent=2)+'\n')
