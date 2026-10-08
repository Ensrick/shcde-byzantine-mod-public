"""Seal exact saved candidate/media and the explicitly recorded visual inspection."""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
read=lambda name:json.loads((H/name).read_text(encoding='utf-8'))
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
build=read('build_canter.json');gate=read('gate_receipt.json');media=read('media_receipt.json');visual=read('visual_review.json')
render_path=Path(build['scene']).parent/'stills/canter/render_receipt_gif_candidate.json'
render=json.loads(render_path.read_text(encoding='utf-8'))
assert not gate['errors']
assert sha(build['scene'])==build['sha256']==gate['scene_sha256']==render['sha256']==visual['scene_sha256']
assert sha(build['source']['scene'])==build['source']['sha256']
assert set(media)==set(visual['complete_timeline_sheets_inspected'])=={'quarter','side','rear'}
for row in media.values():assert sha(row['path'])==row['sha256'] and row['frames']==64 and row['duration_ms']==3200
assert len(render['images'])==200 and all(Path(p).exists() for p in render['images'])
(H/'render_receipt.json').write_text(json.dumps(render,indent=2)+'\n',encoding='utf-8')
walk=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/rear_attachment_rollback_r63/Cataphract_Walk_R63_Preview.blend')
assert sha(walk)=='3b6fc55db8a498fcd0744fab39b66537d8b68722fcf63a1fbed7152c2bc640c3'
report={'date':'2026-10-07','state':'PROPOSED; original-sample canter preview ready for author review','author_approval':None,'candidate':build,'checks':gate,'visual_inspection':visual,'media':media,'rendered_images':200,'source_R54_preserved':True,'approved_R63_walk_preserved':True,'reproduction':'reproduce.ps1 stages exercised separately; no claim of fresh end-to-end wrapper run','next':'Author review of this canter. Lance combat is the next action after approval.','exported':False,'installed':False,'game_tested':False,'limits':'Retained native rear fractional-frame contact and original fitted-shell flags. Shown steel/mace/floral small-round/Black assembly only. No other action/variant or continuous collision-free certification.'}
(H/'review_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'state':report['state'],'scene_sha256':build['sha256'],'images':200,'gif_views':list(media)},indent=2))
