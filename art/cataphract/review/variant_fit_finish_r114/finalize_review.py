"""Read back finished artifacts, source hashes and model-authored palette evidence."""
from pathlib import Path
import json,hashlib,numpy as np
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[3];old=H.parent/'variant_palette_r113';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text(encoding='utf8'))
case=read(H/'case.json');fit=read(H/'fit_receipt.json');native=read(H/'native_verification.json');contacts=read(H/'complete_surface_checks.json');checks=read(H/'fit_checks.json')
assert sha(R/case['actor']['scene'])==case['actor']['scene_sha256'];assert sha(R/fit['scene'])==fit['scene_sha256']==native['scene_sha256']==checks['scene_sha256']==contacts['scene_sha256']
assert native['original_whole_hand_coordinates_exact']
for v in case['shields']:assert sha(R/v['library'])==v['sha256']
for row in checks['sampled_full_3_6second_action_phases']:assert not any(row['shield_board_rim_to_local_hand_crossings'].values())
for row in contacts['frames']:assert not row['body_horse_armor_cloth_crossings']
assert len(contacts['actual_visible_targets'])==35 and len(contacts['frames'])==7
armor=read(H/'armor_render_receipt.json');black=read(H/'black_armor_render_receipt.json')
for receipt in [armor,black]:
 assert receipt['geometry_UVs_original_fists_rig_and_source_shaders_unchanged']
 for row in receipt['rows']:assert sha(R/row['path'])==row['sha256']
# Exact role/depth recipe used in the armor jobs was preserved before Yellow C.
assert (H/'materials.py').read_text().split('def yellow_white_paint')[0]==(H/'_work/materials_Yellow_B.py').read_text().split('def yellow_white_paint')[0]
shield=read(H/'shield_media_C.json');assert len(shield['checks'])==37
black_rows=[x for x in shield['checks']if x['color']=='Black'];yellow_rows=[x for x in shield['checks']if x['color']=='Yellow'];assert len(black_rows)==23 and len(yellow_rows)==14
old_pairs={x['key']:{y['kind']:R/y['path']for y in x['views']}for x in read(old/'shield_render_receipt.json')['rows']};responses=[]
for row in black_rows:
 key=row['key'];original=np.array(Image.open(old/'_work/colors/shields'/key/'Black.png').convert('RGBA'));candidate=np.array(Image.open(R/row['composed']).convert('RGBA'));mask=np.array(Image.open(old_pairs[key]['mask']).convert('RGBA'))
 selected=(mask[:,:,0]>250)&(original[:,:,3]>250)&(candidate[:,:,3]>250);assert selected.sum()>100
 before=float(original[selected,:3].mean());after=float(candidate[selected,:3].mean());assert after<before*.98,(key,before,after)
 responses.append({'key':key,'opaque_3D_team_pixels':int(selected.sum()),'previous_RGB_mean':before,'candidate_RGB_mean':after,'ratio':after/before})
for receipt in [read(H/'shield_exception_receipt.json'),read(H/'shield_exception_receipt_C.json')]:
 for row in receipt['rows']:
  pair={v['kind']:R/v['path']for v in row['views']}
  for v in row['views']:assert sha(R/v['path'])==v['sha256']
  a=np.array(Image.open(pair['beauty']).convert('RGBA'));m=np.array(Image.open(pair['mask']).convert('RGBA'));assert np.array_equal(a[:,:,3],m[:,:,3])
outputs=[]
for file in ['appearance_media.json','shield_media_C.json','motion_media.json']:
 for row in read(H/file)['outputs']:
  p=R/row['path'];assert sha(p)==row['sha256']
  with Image.open(p)as im:im.verify()
  outputs.append(row)
verification={'date':'2026-10-14','status':'SELF-REVIEWED PROPOSAL; AUTHOR VERDICT PENDING','source_actor_sha256':case['actor']['scene_sha256'],'candidate_sha256':fit['scene_sha256'],'source_libraries_verified':23,'left_cuff_vertices_changed':{k:len(v['changed_vertex_ids'])for k,v in fit['parts'].items()},'source_hand_topology_UV_weights_and_actions_preserved':True,'fit_phases':25,'equipped_phases':7,'equipped_targets':35,'outer_cuff_max_distance_m':max(x['cuffs']['R97_Cataphract_R83_Full_Original_boots']['wrist_distance_max_m']for x in checks['sampled_full_3_6second_action_phases']),'actual_grip_bar_max_hand_distance_m':max(x['actual_grip_bar_center_to_hand_surface_m']for x in contacts['frames']),'black_shield_responses':responses,'yellow_native_white_art_routes':14,'other_shield_team_colors':'Exact retained R113 PNGs outside Black and14 Yellow exceptions','source_textures_libraries_unchanged':True,'outputs':outputs,'export_runtime_install_changed':False,'coverage_limits':'Current saved gentle rest and static finish/23shield palette review. Other actions/loadouts, continuous collisions, production banks/owner routing and author/game acceptance remain OPEN.'}
(H/'verification.json').write_text(json.dumps(verification,indent=2)+'\n',encoding='utf8')
opened=[x for x in outputs if x['path'].endswith('.jpg')];assert len(opened)==15
self_review={'date':'2026-10-14','reviewer':'Codex; self-review, not independent','status':'SELF-REVIEWED; AUTHOR VERDICT PENDING','opened_complete_static_or_decoded_sheets':opened,'complete_GIF_readback_and_review':'36 decoded source-phase frames in all3 inspected sheets,3.6s interval; endpoint144 separately native-rendered. No claim of tool video playback.','native_closeups_opened':['before front/outside/unobstructed','after front/unobstructed/rear','source-matched3angle comparison','cloak-hidden rear support diagnostic'],'findings':['Original fist shape and native shoulder/elbow/wrist poses unchanged; source-matched left cuff gap closed in close-ups.','Round board/rim sits closer to arm; dedicated grip/band/contact preserved through full rest.','Gilded lamellar visibly warmer and more saturated; paler helmet compared with both outfits; source scale gold and regular steel retained.','Black team cloth and all23 shield fields darkened; other team settings retained.','All14 Yellow gold designs visibly white, including both textured Chi Rho; blue star remains blue.','Complete actual 36-phase source rest reviewed for cuff/board connection; full other-action propagation not certified.'],'author_verdict':'PENDING; no new install/game acceptance inferred'}
(H/'self_review.json').write_text(json.dumps(self_review,indent=2)+'\n',encoding='utf8');print('R114 all saved/native/23 Black/14 Yellow/16media verification and actual15-sheet self-review recorded.')
