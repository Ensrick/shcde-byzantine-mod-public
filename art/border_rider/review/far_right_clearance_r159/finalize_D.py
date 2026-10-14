"""Bind reviewed native pixels, saved-source checks and exact author verdict."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
row=json.loads((O/'build_D.json').read_bytes());audit=json.loads((O/'saved_audit_D.json').read_bytes())
scene=R/row['candidate'];assert sha(scene)==row['candidate_sha256']==audit['source_sha256']
assert audit['numeric_carry_pass'] and audit['original_preservation'] and audit['sample_count']==477
assert not audit['hard_lance_body_horse_hits'] and audit['largest_sample_axis_step_deg']<1.5
assert not any(h['name']=='BR_R89_Display_BR_Bow' for p in audit['contacts']['R159_Carried_Lance'] for h in p['hits']), 'Shooting clearance also requires the actual equipped bow; Candidate remains a failed trial.'
review=json.loads((O/'SELF_REVIEW.json').read_bytes())
assert review['variant']=='D'
assert review['complete_decoded_sheets_opened'] and review['phase_sheet_opened'] and review['author_verdict']=='pending'
native_path=O/'native_render_D.json';native=json.loads(native_path.read_bytes())
assert native['source_sha256']==sha(scene) and len(native['frames'])==240
assert all(sha(O/f['file'])==f['sha256'] for f in native['frames'])
media=[]
for kind in ('full','close'):
    p=O/('standing_aim_3_'+kind+'_D.gif');g=Image.open(p);assert g.n_frames==40
    media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frames':40,'duration_ms':sum(g.seek(i) or g.info['duration'] for i in range(g.n_frames))})
    for view in ('right','rear','front_quarter'):
        p=O/('standing_aim_3_'+view+'_'+kind+'_decoded_D.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
p=O/'standing_aim_3_close_phases_D.jpg';media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
protected={
'art/border_rider/review/back_slide_r157/_work/Border_Rider_Back_Slide_R157C.blend':'d5a1ff9af23af670923dd3ffabbcb1bd4a531d952e67e5cad815ba4f1820c50a',
'art/border_rider/review/back_slide_r157/forward_shoot_close_C.gif':'feb5e2ecba386ce41365b262909694e2d1fdbe9909c2a9a9caf3b26d73d2e392',
'art/border_rider/review/directional_back_slide_r158/_work/Border_Rider_standing_aim_4_Back_Slide_R158D.blend':'dbc58ad633e04217c95fd387b29698936ec53afa658a7834d78bf911de1c20e4',
'art/border_rider/review/directional_back_slide_r158/standing_aim_4_close_D.gif':'defe2900929daa3d550fb99b5c63671a2e6cd90a12382f8f292e73f2f6f3f6c2'}
assert all(sha(R/p)==h for p,h in protected.items())
backup=Path('C:/CodexArtBackups/border-rider/far_right_clearance_r159');backup.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage(backup).free>scene.stat().st_size*2
dest=backup/scene.name
if not dest.exists():shutil.copy2(scene,dest)
assert sha(dest)==sha(scene)
portable={k:v for k,v in row.items() if k!='original_material_fingerprints'}
portable['original_material_names']=list(row['original_material_fingerprints']);portable['raw_receipt_sha256']=sha(O/'build_D.json')
assert not re.search(r'Users[\\/]+[A-Za-z]+[\\/]',json.dumps(portable))
(O/'build_D_portable.json').write_text(json.dumps(portable,indent=2)+'\n')
archive=backup/'raw-preservation-receipt.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(O/'build_D.json','build_D.json')
    z.write(O/'build_A.json','build_A.json')
    z.write(O/'build_C.json','build_C.json')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and hashlib.sha256(z.read('build_D.json')).hexdigest()==sha(O/'build_D.json')
(O/'PORTABLE_EVIDENCE.json').write_text(json.dumps({'raw_local_only':['build_A.json','build_C.json','build_D.json'],'raw_backup':str(archive),'raw_backup_sha256':sha(archive),'reason':'Original image paths preserved in private raw material snapshot; portable source/host/action/pose fingerprints and material names committed.'},indent=2)+'\n')
rear_scene='art/border_rider/review/directional_back_slide_r158/_work/Border_Rider_standing_aim_4_Back_Slide_R158D.blend'
rear_media='art/border_rider/review/directional_back_slide_r158/standing_aim_4_close_D.gif'
approval={'date':'2026-10-13','author_verbatim':"The lance should move out of the way of his rear far-right shot more. It's looking good on the rear shot from the left",'status':'3D-APPROVED shown rear-left stationary lance motion only','scope':'Only carried-lance placement and sliding motion in shown complete standing_aim_4 rear-left shot. Far-right requires correction.','candidate':rear_scene,'candidate_sha256':protected[rear_scene],'candidate_commit':'042717e5b9','shown_media':{rear_media:protected[rear_media]},'original_actors_and_actions_preserved':True,'strict_contact_pass':False,'active_source':False,'installed':False,'remaining':['Recorded sling/cape/gear contacts','Other aims, riding, independent clocks and variants','Layers/joins/export/runtime/install/author live QA'],'unit_owner':'Claude; narrow author verdict recorded by Sol'}
(O/'rear_left_approval.json').write_text(json.dumps(approval,indent=2)+'\n')
contacts={n:sorted({h['name'] for phase in frames for h in phase['hits']}) for n,frames in audit['contacts'].items()}
manifest={'round':'R159D','status':'PROPOSED greater far-right clearance; saved hard-guard pass; author verdict pending','scope':'Complete standing_aim_3 only. Smooth whole-turn rearward slide increased from0.15 to0.34m rearward with0.38m lateral travel at upper guide reference; same right saddle-side bearing. Original actors unchanged.','candidate':row['candidate'],'candidate_sha256':sha(scene),'protected_source':row['source'],'protected_source_sha256':row['source_sha256'],'failed_baseline':'art/border_rider/review/directional_back_slide_r158/review_manifest.json','selection':P+'/selection_D.json','regression_probe':P+'/probe_D.json','audit':P+'/saved_audit_D.json','audit_sha256':sha(O/'saved_audit_D.json'),'native_render_manifest':P+'/native_render_D.json','native_render_manifest_sha256':sha(native_path),'original_meshes':audit['original_meshes'],'original_materials':audit['original_materials'],'original_actions':audit['original_action_records'],'protected_actor_poses':audit['evaluated_actor_poses'],'quarter_phase_count':audit['sample_count'],'numeric_carry_pass':audit['numeric_carry_pass'],'strict_contact_pass':audit['strict_contact_pass'],'largest_quarter_axis_step_deg':audit['largest_sample_axis_step_deg'],'largest_nearest_torso_centerline_gap_m':audit['largest_nearest_torso_back_centerline_gap_m'],'contacts':contacts,'media':media,'protected_approved_source_and_media':protected,'rear_left_approval':P+'/rear_left_approval.json','backup':str(dest),'backup_sha256':sha(dest),'self_review_sha256':sha(O/'SELF_REVIEW.json'),'active_source':False,'installed':False,'free_native_physics':False,'author_verdict':'pending','remaining':['Author far-right visual verdict','Recorded sling/cape/gear contacts','Other aims/riding/independent clocks/variants/layers/joins/export/runtime/install/live QA'],'general_unit_owner':'Claude; Sol narrow user-authorized art preview'}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'backed_up':True,'hard_hits':0,'quarter_samples':477,'strict_contacts':audit['strict_contact_pass'],'author_review':'pending','installed':False}))
