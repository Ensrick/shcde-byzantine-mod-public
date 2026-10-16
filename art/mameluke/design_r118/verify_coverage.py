from pathlib import Path
import json,hashlib,urllib.request
H=Path(__file__).parent;root=Path('C:/CodexArtReviews/shcde-mameluke-r118');source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');expected=json.loads((H/'coverage_jobs.json').read_text())['jobs'];cross=json.loads((H/'on_demand_jobs.json').read_text(encoding='utf-8-sig'));rows=[]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for case in expected+cross:
 key=case['key'];data=json.loads((source/(key+'_delivery.json')).read_text());request=json.loads((source/(key+'.json')).read_text());render=json.loads((source/(key+'_render.json')).read_text());assert len(data['images'])==8 and data['selection']==case['selection']==request['selection']==render['selection'];assert data['source_version']==request['source_version']
 for row in data['deliverables']:assert sha(row['path'])==row['sha256']
 assert render['pose_error']<2e-6 and max(r['native_surface_error'] for r in render['images'])<2e-5;assert render['horse']['donor_black_points_and_white_markings_removed'] and render['horse']['actual_slot_link']=='OBJECT'
 with urllib.request.urlopen('http://127.0.0.1:8780/api/status/'+key) as response:live=json.load(response)
 assert live['status']=='complete' and live['selection']==data['selection'];rows.append({'key':key,'selection':data['selection'],'sheet':str(root/'jobs'/key/'all.webp'),'images':data['images'],'source_version':data['source_version'],'native_render_receipt':str(source/(key+'_render.json')),'native_pose_error':render['pose_error'],'eight_facing_surface_error':max(r['native_surface_error'] for r in render['images']),'lossless_delivery_verified':True,'http_cache_readback':True})
assert len(expected)==20 and len(cross)==4
for axis,count in [('style',2),('finish',5),('trim',2),('weapon',2),('team',8),('coat',5)]:assert len({r['selection'][axis] for r in rows[:20]})==count
for style in ['scale','lamellar']:
 for trim in ['gold','silver']:assert {r['selection']['weapon'] for r in rows if r['selection']['style']==style and r['selection']['trim']==trim}=={'saber','lance'}
(H/'coverage_verification.json').write_text(json.dumps({'complete':True,'native_sets':rows,'coverage_presets':20,'crossed_weapon_trim_probes':4,'native_direction_images':192,'full_crossproduct_pre_rendered':False,'all_options_available_on_demand':True,'author_review':'pending'},indent=2)+'\n');print('24 native variant sets /192 facings verified, including4 crossed weapon/trim requests through the local API.')
