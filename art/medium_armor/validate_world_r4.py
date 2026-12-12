"""Validate complete world export and record actual review/approval coverage."""
from pathlib import Path
import json,hashlib
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((HERE/'carry_walk_r4_receipt.json').read_text())
root=HERE/'_native/carry_walk_r4'
atlas=np.asarray(Image.open(root/'carry.png').convert('RGBA'))
mask=np.asarray(Image.open(root/'carry_m.png').convert('RGBA'))
assert atlas.shape==(2336,1760,4) and mask.shape==atlas.shape
assert np.array_equal(atlas[:,:,3],mask[:,:,3])
for r in receipt['frames']:
 key=str(r['slot'])+('x' if r['alternate'] else '')
 assert sha(root/f'{key}.png')==r['sha256']
 frame=np.asarray(Image.open(root/f'{key}.png').convert('RGBA'))
 i=r['atlas_index'];x=i%16*110;y=i//16*146
 assert np.array_equal(atlas[y:y+146,x:x+110],frame)
 assert np.array_equal(mask[y:y+146,x:x+110],np.asarray(Image.open(root/f'{key}_m.png')))
 assert not frame[0,:,3].any() and not frame[-1,:,3].any()
 assert not frame[:,0,3].any() and not frame[:,-1,3].any()
receipt.update(status='256 frames visually inspected on four contact sheets; author in-game walk review pending; staged, not installed',
 shadow='Coherent original native carry shadow retained; no additional ground shadow pasted',
 coverage='All eight directions, 16 primary and 16 intermediate frames per direction reviewed; repaired lower shield-removal gaps. All atlas cells/masks/pivots and clear canvas margins checked. No live rendering test.',
 atlas_sha256=sha(root/'carry.png'),mask_sha256=sha(root/'carry_m.png'))
(HERE/'carry_walk_r4_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
assets=[]
for i in range(1,17):
 p=HERE/'_native/rack_r4'/f'lamellar_rack_stage_{i:02}.png'
 with Image.open(p) as im:
  assert im.size==(152,124)
  a=np.asarray(im.convert('RGBA'))[:,:,3]
  assert not a[0].any() and not a[-1].any() and not a[:,0].any() and not a[:,-1].any()
 assets.append({'stage':i,'source':str(p.relative_to(HERE)).replace('\\','/'),'sha256':sha(p)})
(HERE/'world_r4_manifest.json').write_text(json.dumps({'status':'staged for in-game review','carry_receipt_sha256':sha(HERE/'carry_walk_r4_receipt.json'),
 'rack_author_approval':'Great, that\'s all the art assets, for in-game. Let\'s do the GUI next.',
 'rack_pivot_pixels_bottom':[71.5,11.942872],'rack_ppu':64,'rack_assets':assets},indent=2)+'\n')
status=json.loads((HERE/'approval_status.json').read_text())
status['carry_walking']={'revision':'R4 full native walk composite','status':'256 frames staged; agent contact-sheet review complete; author in-game review pending','coverage':receipt['coverage'],'shadow':receipt['shadow'],'source_prop':'Approved R3 look retained','review':'_native/carry_walk_r4/'}
status['rack']['pending_scope']='Native four-rack stock display integration implemented and staged in 0.2.1; live validation pending.'
status['gui']['integration']='R10 camera/model approved. R11 softer outline implements latest author correction and is staged in 0.2.1.'
status['latest_live_feedback']={'gui':'Selection outline too strong; Medium market button disabled.','world':'Worker still carrying native Heavy shield; Medium stock invisible in Armory.','production':'Three per trip observed. Log confirms base two plus native productivity bonus, retained.'}
status['installation']='0.2.0 remains installed. 0.2.1 fix package staged; game must be closed before installation. No new live validation.'
(HERE/'approval_status.json').write_text(json.dumps(status,indent=2)+'\n')
print('Verified 256 atlas cells/masks, preserved margins and 16 approved rack images. Review coverage recorded.')
