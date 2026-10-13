"""Bind completed selected fold002 plus new full-motion recipes before any pixels."""
from pathlib import Path
import sys,json,datetime,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
import media_common as c

expected='e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53'
inputs=c.candidate_inputs(c.CANDIDATE,require_binding=False)
c.require(inputs['source_sha256']==expected and inputs['native_steps']==481
          and inputs['native_review_frames']==[360,480],'Root-selected exact native differs')
c.check_dependencies();runtime=c.check_package_runtime();c.check_executables(blender=True);c.check_executables()
old=c.OWN.parent/'fold002_media';prior=c.read_json(old/'FREEZE.json')
for name,digest in prior['production_recipes'].items():c.require(c.sha(old/name)==digest,'Frozen diagnostic module changed')
prior_binding=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_media/NATIVE_INPUTS.json')
bound=c.read_json(prior_binding)
c.require(bound['expected_candidate_sha256']==expected and bound['native_inputs']==inputs,'Prior actual native binding differs')
for row in c.read_json(c.OWN/'PORT_PROVENANCE.json').values():
    c.require(c.sha(c.REPO/row['source'])==row['source_sha256'],'Upstream module drift')
c.require(shutil.disk_usage(c.BANK_ROOT.parent).free>400_000_000,'Insufficient D: media space')
record={'schema':'R38 fold002 COMPLETE TWO-VIEW media recipe freeze v1',
        'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status':'Frozen before pixels; complete motion review only, author acceptance pending',
        'production_recipes':c.recipe_hashes(),'dependencies':c.check_dependencies(),'package_runtime':runtime,
        'native_inputs':inputs,'prior_diagnostic_freeze_sha256':c.sha(old/'FREEZE.json'),
        'prior_native_binding':str(prior_binding),'prior_native_binding_sha256':c.sha(prior_binding),
        'readme_sha256':c.sha(c.OWN/'README.md'),'freeze_script_sha256':c.sha(__file__),
        'views':list(c.VIEWS),'frames_each':60,'fps':30,'seconds':2,'dimensions':[480,576],'cycles_samples':8,
        'estimated_bank_bytes_upper_bound':350_000_000,'D_free_bytes':shutil.disk_usage(c.BANK_ROOT.parent).free,
        'native_saves':0,'native_solves':0,'scope':'Exact original-speed two-view source/replay/protected appearance, not accepted cape or full unit.'}
c.write_new_json(c.OWN/'FREEZE.json',record)
print('Full two-view recipe frozen',c.sha(c.OWN/'FREEZE.json'),flush=True)
