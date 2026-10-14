"""Freeze three explicit single-view metadata banks only, without native launch."""
import argparse
import ast
import copy
import json
import shutil
from pathlib import Path
from adapter import UNIT,OWN,OLD,ROOT,c,actor_result

def main():
    p=argparse.ArgumentParser();p.add_argument('--result',type=Path,required=True);args=p.parse_args()
    result=c.read(args.result)
    c.require(c.sha(args.result)=='955cbddb796ddc0bd046a7174b42231e0d9c2b8c3ff0de417bb6a65881d5bb40','Exact completed G57 result required')
    c.require(result['candidate_sha256']=='38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef' and
              c.sha(result['candidate'])==result['candidate_sha256'] and result['motion_samples']==571,'Actual saved scan required')
    base=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/media/inspection_body_v6_source_v4')
    old_freeze=c.read(base/'FREEZE.json')
    c.require(c.sha(base/'SPEC.json')==old_freeze['spec_sha256'],'Original inspection framing changed')
    original=c.read(base/'SPEC.json')
    monitor=UNIT/'signature_memory/owned_exit_v1/owned_process.py'
    gate=UNIT/'media/guarded_dispatch_r1/launch_gate_media_v3.py'
    affinity=UNIT/'signature_memory/lean_actor/run_authority.py'
    extra=[OLD/name for name in ['common_eevee.py','render_eevee.py','run_rest.py','package_eevee.py']]
    extra += [UNIT/'signature_memory/rest_render_compare_v2/compare_render.py',UNIT.parent/'skirt_restore_r29/model_signature.py',
              monitor,gate,affinity,OWN.parent/'build_scan.py']
    frames=[dict(scene_frame=float(f),elapsed_seconds=i/30,note='Unchanged saved scan source-time sample') for i,f in enumerate(range(0,285,2))]
    frames += [dict(scene_frame=285.,elapsed_seconds=(143+i)/30,is_final_hold=True,note='Explicit complete endpoint hold') for i in range(30)]
    c.require(len(frames)==173 and len(set(row['scene_frame'] for row in frames))==144,'Complete action and endpoint count differs')
    c.require(shutil.disk_usage(ROOT.parent).free>2_000_000_000,'At least2GB private work disk required')
    ROOT.mkdir(parents=True,exist_ok=True)
    ready=[]
    for view in c.DEFAULT_VIEWS:
        spec=copy.deepcopy(original)
        spec.update(schema='lord_r39_eevee_motion_spec/1',id='slow_inspection_eevee32',purpose='complete_source_action',
                    source_action_range=[0,285],source_scene_fps=60,looping=False,frames=frames,fps=30,
                    duration_seconds=173/30,dimensions=[480,576],samples=32,render_engine='BLENDER_EEVEE_NEXT',raytracing=False,
                    scene={'path':result['candidate'],'sha256':result['candidate_sha256']},capture_view=view,
                    actor_result_authority=str(args.result),expected_action=result['action'],
                    cape_object=None,cape_status='body_only_diagnostic',cape_authorities={},native_saves=0,native_solves=0)
        spec['actor_authorities'][str(args.result)]=c.sha(args.result)
        spec['timing_authorities'][str(args.result)]=c.sha(args.result)
        spec['check_authorities'].update({str(path):c.sha(path) for path in extra})
        spec['limitations']=['Cape absent; production-material EEVEE32 motion review only, different highlights/floor shadows than Cycles.',
          'Exact saved4.75second scan,143 advancing samples plus30 declared final-endpoint hold frames;144 unique phases. Endpoint quantized to30Hz.',
          'Current two-hand carry/fists/materials preserved. New inspection motion and native game cadence, cape/contacts/export/author acceptance pending.',
          'Only the explicitly named single camera is captured in each owned600second native job; publish complete3angle set only after all three finish.']
        c.validate_spec(spec);actor_result(spec)
        bank=ROOT/('slow_scan_'+view+'_v1')
        c.require(not bank.exists(),'Prior bank immutable')
        bank.mkdir();c.write_new(bank/'SPEC.json',spec)
        recipes={str(path):c.sha(path) for path in extra}
        for path in OWN.glob('*.py'):ast.parse(path.read_text());recipes[str(path)]=c.sha(path)
        inputs=c.input_hashes(spec)
        for path,digest in inputs.items():c.require(c.sha(path)==digest,'Exact input drift: '+path)
        freeze={'schema':'lord_r39_eevee_motion_freeze/1','spec_sha256':c.sha(bank/'SPEC.json'),'recipes':recipes,
                'binaries':old_freeze['binaries'],'input_hashes':inputs,'unique_phases':c.unique_phases(spec),
                'output_frames':173,'native_capture_view':view,'owned_monitor':str(monitor),'launch_gate':str(gate),
                'affinity_source':str(affinity),'native_saves':0,'native_solves':0,'export_allowed':False,
                'resource_policy':{'launch_GiB':5.5,'sustained_seconds':15,'live_GiB':2,'wall_seconds':600,'threads':2,'priority':'BelowNormal'},
                'actual_actor_result_sha256':c.sha(args.result),'estimated_new_media_bytes_per_view':90_000_000}
        c.write_new(bank/'FREEZE.json',freeze)
        ready.append({'bank':bank.name,'freeze_sha256':c.sha(bank/'FREEZE.json'),'images':144,'output_frames':173,'view':view})
    c.write_new(ROOT/'PREPARED.json',{'status':'FROZEN ACTUAL ACTOR BANKS; ROOT NATIVE GRANT REQUIRED','banks':ready,'source_actor_sha256':result['candidate_sha256'],'native_launches':0})
    print(json.dumps(ready,indent=2))

if __name__=='__main__':main()
