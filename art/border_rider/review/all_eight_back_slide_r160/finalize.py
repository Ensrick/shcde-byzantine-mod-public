"""Freeze reviewed all-eight media, saved checks and verified private source backup."""
import json,hashlib,shutil,zipfile,re
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3];P=O.relative_to(R).as_posix()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
native=json.loads((O/'native_bank.json').read_bytes());bank=native['bank'];assert len(bank)==8
review=json.loads((O/'SELF_REVIEW.json').read_bytes());assert review['all_sixteen_complete_decoded_sheets_opened'] and review['three_overview_peak_proofs_opened'] and review['author_bank_verdict']=='pending'
backup=Path('C:/CodexArtBackups/border-rider/all_eight_back_slide_r160');backup.mkdir(parents=True,exist_ok=True);records=[];raw=[]
for row in bank:
    scene=R/row['candidate'];assert sha(scene)==row['candidate_sha256']
    assert len(row['frames'])==120 and all(sha(R/f['file'])==f['sha256'] for f in row['frames'])
    if row['approved_lance_motion']:
        records.append({k:row[k] for k in ('index','id','label','candidate','candidate_sha256','approved_lance_motion','record','native_render','native_render_sha256')})
    else:
        i=row['index'];a=json.loads((O/('audit_'+str(i)+'.json')).read_bytes());assert a['numeric_carry_pass'] and a['actor_preservation'] and a['sample_count']==477 and not a['hard_lance_hits'];assert a['candidate_sha256']==sha(scene)
        assert shutil.disk_usage(backup).free>scene.stat().st_size*2;dest=backup/scene.name
        if not dest.exists():shutil.copy2(scene,dest)
        assert sha(dest)==sha(scene);raw.append(O/('raw_'+str(i)+'.json'))
        records.append({k:row[k] for k in ('index','id','label','candidate','candidate_sha256','approved_lance_motion','reference_aim','numeric_carry_pass','audit')})
        records[-1].update(backup=str(dest),backup_sha256=sha(dest),saved_audit_sha256=sha(O/('audit_'+str(i)+'.json')),quarter_samples=477,hard_hits=0,original_meshes=a['original_meshes'],original_materials=a['original_materials'],original_actions=a['original_actions'],axis_step_deg=a['largest_quarter_axis_step_deg'])
archive=backup/'raw-material-receipts.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in raw:z.write(p,p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(p.name)).hexdigest()==sha(p) for p in raw)
(O/'PORTABLE_EVIDENCE.json').write_text(json.dumps({'raw_local_only':[p.name for p in raw],'raw_backup':str(archive),'raw_backup_sha256':sha(archive),'reason':'Original material host image paths remain in hashed private raw snapshots. Portable source/host/action/pose signatures and material names committed.'},indent=2)+'\n')
media=[]
for kind,view in (('full','front_quarter'),('close','front_quarter'),('close','rear')):
    p=O/('eight_'+kind+'_'+view+'.gif');g=Image.open(p);assert g.n_frames==40;media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frames':40,'duration_ms':4000})
    p=O/('eight_'+kind+'_'+view+'_peak.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
for i in range(8):
    for view in ('front_quarter','rear'):
        p=O/('aim_'+str(i)+'_'+view+'_decoded.jpg');media.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
manifest={'status':'PROPOSED complete all-eight standing carry review; five new saved hard-guard passes; author bank verdict pending','scope':'Eight distinct stationary relative aiming actions. Exact three approved sources/media preserved; five new carried-lance fittings preserve original actor motion.','approved_far_right_receipt':P+'/approval_R159.json','bank':records,'native_bank_manifest_sha256':sha(O/'native_bank.json'),'self_review_sha256':sha(O/'SELF_REVIEW.json'),'media':media,'active_source':False,'installed':False,'free_native_physics':False,'remaining':['Author verdict on five new carried-lance fits and combined bank','Recorded sling/cuff/cape/gear contacts','Riding, independent clocks, coats/shields/facings, layers/joins/export/runtime/install/live QA'],'general_unit_owner':'Claude; Sol narrow author-directed review'}
assert not re.search(r'Users[\\/]+[A-Za-z]+[\\/]',json.dumps(manifest))
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Frozen full all-eight review, five477-phase saved guards, three protected approved sources; no install.')
