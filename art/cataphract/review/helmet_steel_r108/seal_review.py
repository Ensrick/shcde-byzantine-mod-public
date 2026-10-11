"""Record completed manual review and validate its exact native image inputs."""
from pathlib import Path
import hashlib,json
from PIL import Image
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
scene=read(H/'scene_receipt.json');checks=read(H/'saved_checks.json');renders=read(H/'render_receipt.json')
assert not checks['faults'] and checks['native_reopened']
assert sha(R/scene['source'])==scene['source_sha256'] and sha(R/scene['scene'])==scene['scene_sha256']
rows=renders['native_render_rows'];assert len(rows)==14
counts=[]
for row in rows:
    p=R/row['path'];assert sha(p)==row['sha256'],row['path']
    if row['view']=='game_density':
        rgba=np.asarray(Image.open(p).convert('RGBA'));visible=rgba[:,:,3]>=128
        counts.append({'stage':row['stage'],'armor':row['variant'],'scope':'Whole visible native-density figure, not helmet-only',
                       'visible_pixels':int(visible.sum()),'all_rgb_at_least_250':int((visible & (rgba[:,:,:3]>=250).all(axis=2)).sum())})
# Manual observations follow actual inspection of both before/after close pairs,
# front/full/side/rear armor pairs, and each native-density pair at 1x and 4x.
review={'status':'PROPOSED','author_review':'PENDING','candidate_sha256':scene['scene_sha256'],'source_sha256':scene['source_sha256'],
 'native_images_inspected':14,'independent_reviewer':False,'complete_motion_review_claimed':False,
 'observations':['The shell and hanging scales show a further dark/midtone brightness lift, with original rivets, wear/mottle and dark recesses retained.',
  'Both original steel armor options use the same revised helmet under matched light/pose/camera.',
  'Front, side, rear and full-horse views retain helmet shape/seat and original armor, cloth, equipment and figure appearance.',
  'Native-density proofs retain a readable steel highlight; this diagnostic still is not a shipped sprite or in-game acceptance.'],
 'render_receipt_sha256':sha(H/'render_receipt.json'),'saved_checks_sha256':sha(H/'saved_checks.json'),
 'whole_figure_native_bright_pixel_counts':counts,
 'limits':'Material-only source preservation and manual still review. No new anatomical/contact/full-action approval. Exact tone remains for author review; propagation to other native actions, full export and game acceptance remain open.',
 'installed':False,'sprite_exported':False}
(H/'self_review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf8')
print('R108 manual review sealed; all 14 native image hashes verified.')
