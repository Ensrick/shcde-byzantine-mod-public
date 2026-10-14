"""Freeze only a completely inspected directional preview, with open fitting gates."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
review=json.loads((O/'SELF_REVIEW.json').read_bytes())
assert review['complete_decoded_sheets_opened'] and review['phase_sheets_opened']
assert review['variant']=='J-right/D-rear' and review['author_verdict']=='pending'
backup=Path('C:/CodexArtBackups/border-rider/directional_back_slide_r158');backup.mkdir(parents=True,exist_ok=True)
manifest={'round':'R158 J-right/D-rear','status':'Complete motion previews; rear numeric pass, far-right FIT-FAILED; author verdict pending','scope':'Two complete standing shot motion previews only. Far-right is a failed-fit diagnostic, not an approved or promotable equipment source. Preserve original directional assemblies.','active_source':False,'installed':False,'free_native_physics':False,'actions':[],'remaining':['Far-right sleeve crossings and excessive back separation during turn','Author verdict on shown motion','Recorded sling/cape/gear contacts','Other aims/riding/independent clocks/coats/shields/facings/layers/joins/export/runtime/install/live QA'],'general_unit_owner':'Claude; Sol narrow author-directed preview only'}
raw_receipts=[]
for ident in ('standing_aim_3','standing_aim_4'):
    variant='J' if ident=='standing_aim_3' else 'D'
    raw_path=O/('build_'+ident+'_'+variant+'.json');row=json.loads(raw_path.read_bytes());a_path=O/('saved_audit_'+ident+'_'+variant+'.json');a=json.loads(a_path.read_bytes());scene=R/row['candidate']
    assert sha(scene)==row['candidate_sha256']==a['source_sha256']
    assert a['sample_count']==477 and a['original_preservation']
    if ident=='standing_aim_4':
        assert a['numeric_carry_pass'] and not a['hard_lance_body_horse_hits']
        assert a['largest_nearest_torso_back_centerline_gap_m']<.08
    else:
        # Freeze failed-fit pixels and exact evidence for review. This is not a
        # waiver of the source/export gate; the failed result remains explicit.
        assert not a['numeric_carry_pass'] and len(a['hard_lance_body_horse_hits'])==25
    assert a['largest_sample_axis_step_deg']<1.5, 'Saved shaft path requires continuity review'
    dest=backup/scene.name
    if not dest.exists():shutil.copy2(scene,dest)
    assert sha(dest)==sha(scene)
    media=[]
    for kind in ('full','close'):
        p=O/(ident+'_'+kind+'_'+variant+'.gif');g=Image.open(p);assert g.n_frames==40
        media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frames':40})
        for view in ('right','rear','front_quarter'):
            p=O/(ident+'_'+view+'_'+kind+'_decoded_'+variant+'.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
    p=O/(ident+'_close_phases_'+variant+'.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
    native_path=O/('native_render_'+ident+'_'+variant+'.json');native=json.loads(native_path.read_bytes());assert native['source_sha256']==sha(scene) and len(native['frames'])==240
    assert all(sha(O/f['file'])==f['sha256'] for f in native['frames'])
    contacts={n:sorted({h['name'] for phase in frames for h in phase['hits']}) for n,frames in a['contacts'].items()}
    manifest['actions'].append({'id':ident,'candidate':row['candidate'],'candidate_sha256':sha(scene),'protected_source':row['source'],'protected_source_sha256':row['source_sha256'],'backup':str(dest),'backup_sha256':sha(dest),'valid_frame_range':[691,810],'pose_count':120,'quarter_phase_count':477,'original_meshes':a['original_meshes'],'original_materials':a['original_materials'],'original_actions':a['original_action_records'],'protected_actor_poses':a['evaluated_actor_poses'],'numeric_carry_pass':a['numeric_carry_pass'],'strict_contact_pass':a['strict_contact_pass'],'contacts':contacts,'largest_quarter_axis_step_deg':a['largest_sample_axis_step_deg'],'largest_nearest_torso_centerline_gap_m':a['largest_nearest_torso_back_centerline_gap_m'],'audit':a_path.relative_to(R).as_posix(),'audit_sha256':sha(a_path),'native_render_manifest':native_path.relative_to(R).as_posix(),'native_render_manifest_sha256':sha(native_path),'media':media})
private=re.compile(r'Users[\\/]+[A-Za-z]+[\\/]')
for variant in ('B','C','D','J'):
    for ident in ('standing_aim_3','standing_aim_4'):
        p=O/('build_'+ident+'_'+variant+'.json')
        if not p.exists():continue
        data=json.loads(p.read_bytes());summary={k:v for k,v in data.items() if k!='original_material_fingerprints'}
        summary['original_material_names']=list(data['original_material_fingerprints']);summary['raw_receipt_sha256']=sha(p);summary['raw_receipt_local_only']=p.name
        assert not private.search(json.dumps(summary))
        p.with_name(p.stem+'_portable.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8');raw_receipts.append(p)
archive=backup/'raw-preservation-receipts.zip'
assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in raw_receipts:z.write(p,p.name)
(O/'PORTABLE_EVIDENCE.json').write_text(json.dumps({'raw_local_only':[p.name for p in raw_receipts],'raw_backup':str(archive),'raw_backup_sha256':sha(archive),'reason':'Keep original host image paths in hashed local raw snapshots; portable source/material identity and saved-source audits remain committed.'},indent=2)+'\n',encoding='utf-8')
manifest['self_review_sha256']=sha(O/'SELF_REVIEW.json')
manifest['dependencies']={p.relative_to(R).as_posix():sha(p) for p in O.glob('*.py') if p.name not in ('record_commit.py','mirror.py')}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'saved_and_backed_up':True,'actions':[{'id':x['id'],'axis_step_deg':x['largest_quarter_axis_step_deg'],'back_gap_m':x['largest_nearest_torso_centerline_gap_m'],'strict_contact_pass':x['strict_contact_pass']} for x in manifest['actions']],'installed':False}))
