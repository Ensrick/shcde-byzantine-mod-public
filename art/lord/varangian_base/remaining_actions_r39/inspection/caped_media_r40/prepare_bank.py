"""Freeze exact audited caped actor into three fresh original-camera media banks."""
import argparse
import ast
import copy
import json
import shutil
from pathlib import Path
from adapter import UNIT, OWN, OLD, ROOT, MONITOR, MONITOR_SHA, CODE, c, actor_result, source_authorities


def main():
    p=argparse.ArgumentParser()
    for name in ('build','audit','solve_freeze','material_proof'):
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
        p.add_argument('--'+name.replace('_','-')+'-sha256',required=True)
    a=p.parse_args()
    bound={}
    for name in ('build','audit','solve_freeze','material_proof'):
        path=getattr(a,name).resolve();digest=getattr(a,name+'_sha256')
        c.require(c.sha(path)==digest,'Explicit audited input changed:'+name);bound[str(path)]=digest
    build=c.read(a.build);audit=c.read(a.audit);solve=c.read(a.solve_freeze)
    for terminal,result_path in [(a.solve_freeze.resolve().parent/'COMPLETED.json',a.build),
                                 (a.audit.resolve().parent.parent/(a.audit.parent.name+'_dispatch')/'COMPLETED.json',a.audit)]:
        closed=c.read(terminal)
        c.require(closed['status']=='COMPLETED' and closed['exit_code']==closed['caller_exit_code']==0
                  and closed['completed_output']['result_sha256']==c.sha(result_path),
                  'Clean original solve/audit completion required before media freeze')
        bound[str(terminal)]=c.sha(terminal)
    c.require(build['candidate_sha256']==audit['candidate_sha256'] and c.sha(build['candidate'])==build['candidate_sha256'],
              'Actual saved audited native scene required')
    c.require(build['freeze_sha256']==c.sha(a.solve_freeze)==audit['solve_freeze_sha256']
              and build['action']==solve['action']==audit['action'],'Actual actor/solve/audit clock differs')
    c.require(solve['dependencies'].get(str(a.material_proof.resolve()))==a.material_proof_sha256,
              'Exact shader-proof argument must be the proof actually bound by the native solve')
    c.require(solve['cloth_profile']=='quiet_standing' and solve['warmup']==120
              and solve['action']['frame_start']==0 and solve['action']['frame_end']==285
              and solve['action']['fps']==60 and solve['action']['loop'] is False,
              'Exact approved complete quiet-standing inspection required')
    raw=a.build.resolve().parent/'native_samples.npz';c.require(c.sha(raw)==build['raw_sha256'],'Fresh raw samples changed')
    c.require(c.sha(MONITOR)==MONITOR_SHA,'Tested monitor changed')
    base=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/reviews/head_motion_review/media/slow_scan_front_quarter_v1')
    prior=c.read(base/'FREEZE.json');c.require(c.sha(base/'SPEC.json')==prior['spec_sha256'],'Accepted camera/settings source changed')
    spec0=c.read(base/'SPEC.json')
    c.require(len(spec0['frames'])==173 and spec0['target']==[0,-.04,1.02] and spec0['ortho_scale']==2.8,
              'Exact accepted full scan/frame/camera baseline required')
    extra=[OLD/name for name in ('common_eevee.py','render_eevee.py','run_rest.py','package_eevee.py')]
    extra += [UNIT/'inspection/head_motion_review/media/render_eevee.py',MONITOR,
              UNIT/'signature_memory/rest_render_compare_v2/compare_render.py',UNIT.parent/'skirt_restore_r29/model_signature.py']
    for filename in CODE:
        path=OWN/filename;ast.parse(path.read_text());extra.append(path)
    for path in extra:
        digest=c.sha(path)
        if str(path) in prior['recipes']:
            c.require(digest==prior['recipes'][str(path)],'Original accepted media helper changed')
        bound[str(path)]=digest
    for domain in ('dependencies','prepared_sha256'):
        for path,digest in solve[domain].items():
            c.require(c.sha(path)==digest,'Frozen native/prepared dependency changed');bound[path]=digest
    for path,digest in audit['phase_receipts_sha256'].items():
        c.require(c.sha(path)==digest,'Actual saved audit phase changed');bound[path]=digest
    for name,field in [('ACTUAL_HALF_REPLAY.json','half_replay_receipt_sha256'),('CAPTURED_STATIC.json','captured_static_receipt_sha256')]:
        path=a.audit.resolve().parent/name;c.require(c.sha(path)==audit[field],'Audit-declared half/static receipt changed')
        bound[str(path)]=audit[field]
    for name,field in [('SETUP.json','setup_sha256'),('SIMULATED_ACTOR_PHASES.json','simulated_actor_sha256')]:
        path=a.build.resolve().parent/name;c.require(c.sha(path)==build[field],'Native-declared setup/body receipt changed')
        bound[str(path)]=build[field]
    ROOT.mkdir(parents=True,exist_ok=True)
    c.require(shutil.disk_usage(ROOT).free>2_000_000_000,'At least2GB private work disk required')
    ready=[]
    for view in c.DEFAULT_VIEWS:
        spec=copy.deepcopy(spec0)
        spec.update(id='caped_inspection_eevee32',scene={'path':build['candidate'],'sha256':build['candidate_sha256']},
                    capture_view=view,expected_visible_meshes=42,cape_object='Lord_R39_Native_Cape_'+build['action']['action_id'],
                    cape_status='new_action_native_replay',cape_raw_path=str(raw),cape_build_authority=str(a.build.resolve()),
                    cape_audit_authority=str(a.audit.resolve()),cape_authorities={str(raw):build['raw_sha256'],**bound})
        spec['actor_authorities'].update(bound);spec['check_authorities'].update({str(q):c.sha(q) for q in extra})
        spec['limitations']=['Actual fresh quiet-standing Blender cloth replay on the exact author-reviewed4.75s body action; media does not simulate or save.',
            'Same original EEVEE32 cameras/lights/team tints as accepted scan review; EEVEE highlights/floor differ from Cycles. No postgrading.',
            'All42 current equipped visible surfaces including cape stay in frame. Actual144 phases,143 advancing30Hz samples and30 declared endpoint hold frames.',
            'Full571 saved raw replay and286 integer fullshell/body/self audit is separately bound. Continuous/half-body/coplanar/containment, cloth naturalness, native game cadence, sprite/export/author acceptance remain pending.',
            'Three fresh sequential single-view native jobs require root grants;600second child bound,2CPU/BelowNormal,5.5GiB15s entry/2GiB live reserve unchanged.']
        c.validate_spec(spec);actor_result(spec);source_authorities(spec)
        bank=ROOT/('caped_scan_'+view+'_v1');c.require(not bank.exists(),'Existing native/media bank immutable')
        bank.mkdir();c.write_new(bank/'SPEC.json',spec)
        recipes={str(path):c.sha(path) for path in extra}
        freeze={'schema':'lord_r39_eevee_motion_freeze/1','spec_sha256':c.sha(bank/'SPEC.json'),
                'recipes':recipes,'binaries':prior['binaries'],'input_hashes':c.input_hashes(spec),
                'unique_phases':c.unique_phases(spec),'output_frames':173,'native_capture_view':view,
                'owned_monitor':str(MONITOR),'launch_gate':prior['launch_gate'],'affinity_source':prior['affinity_source'],
                'native_saves':0,'native_solves':0,'export_allowed':False,'resource_policy':prior['resource_policy'],
                'estimated_new_media_bytes_per_view':90_000_000,'native_monitor_terminal_grace_source_sha256':MONITOR_SHA}
        c.write_new(bank/'FREEZE.json',freeze)
        # Validate every real dependency now, without importing Blender or launching a child.
        c.verify_bank(bank.name)
        ready.append({'bank':bank.name,'freeze_sha256':c.sha(bank/'FREEZE.json'),'images':144,'output_frames':173,'view':view})
    c.write_new(ROOT/'PREPARED.json',{'status':'FROZEN ACTUAL AUDITED CAPED ACTOR; ROOT NATIVE GRANT REQUIRED',
                                    'banks':ready,'source_sha256':build['candidate_sha256'],'native_launches':0})
    print(json.dumps(ready,indent=2))


if __name__=='__main__':main()
