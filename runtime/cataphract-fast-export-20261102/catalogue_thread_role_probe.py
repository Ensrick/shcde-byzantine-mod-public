"""Asset-free CPU1 archive/CLI2 reader proof; Root launches, no rendering."""
import argparse
import json
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))


def need(value,message):
    if not value:raise RuntimeError(message)


def qualify_default_refusal(error):
    diagnostic=getattr(error,'diagnostic',{})
    difference=diagnostic.get('difference',{})
    records=difference.get('records',[])
    need(diagnostic.get('stage')=='catalogue_union_roundtrip' and difference.get('difference_count')==1
        and difference.get('truncated') is False and len(records)==1,
        'Strict loader must refuse exactly one effective thread field')
    row=records[0]
    need(row.get('path')==['policy','render','threads'] and row.get('before_exists') is True
        and row.get('after_exists') is True and type(row.get('before')) is int and row['before']==1
        and type(row.get('after')) is int and row['after']==2,
        'Strict default refusal must be the recorded1/actual2 thread difference')
    return diagnostic


def run_fixture(bpy,np,cycles,manifest_path,out,stage,start_token):
    import frozen_catalogue as api
    from catalogue_thread_role import Cpu1ToGpu2Role
    from frozen_catalogue_probe import file_pin,publish,digest
    from frozen_pose_probe import native_state,cycles_registration
    native_path=manifest_path.with_name('FROZEN_CATALOGUE.blend')
    need(manifest_path.is_file() and 0<manifest_path.stat().st_size<=2*2**20,'Bounded CPU1 manifest required')
    before_manifest=file_pin(manifest_path);before_native=file_pin(native_path)
    manifest=api.validate_manifest(json.loads(manifest_path.read_text()))
    need(manifest['file']==before_native and set(manifest['cases'])==set('ABC')
        and len(manifest['fields']['materials'])==4 and len(manifest['fields']['images'])==1,
        'Exact asset-free three-case/four-material/one-image fixture required')
    need(manifest['fields']['policy']['render']['threads']==1
        and manifest['fields']['policy']['render']['threads_mode']=='FIXED','Producer must be effective CPU1/FIXED')
    before=native_state(bpy);stock=cycles_registration(bpy,cycles);began=time.monotonic()
    result=dict(schema='cat-catalogue-thread-role-api/1',complete=False,errors=[],cleanup_errors=[],
        input_manifest=before_manifest,input_native=before_native,catalogue_sha256=manifest['catalogue_sha256'],
        factory_before_sha256=digest(before),render_attempts=0,source_assets_loaded=False,
        quality_equivalence_verified=False,complete_bank=False,installed=False)
    loader=None
    def at(name):
        result['stage']=name;stage(name);publish(out/'THREAD_ROLE_API.json',result)
    def close(label):
        nonlocal loader
        proof=loader.close();need(proof['complete'] and proof['remaining_owned_ids']==0,'Qualified loader cleanup required')
        result[label]=proof;loader=None
        need(native_state(bpy)==before,'Reader cleanup did not restore exact original Main/context')
    try:
        at('before_strict_default')
        loader=api.CatalogueLoader(bpy,np,native_path,manifest)
        try:
            loader.load()
            raise RuntimeError('Strict default unexpectedly accepted CPU1 under CLI2')
        except RuntimeError as error:result['strict_default_expected_refusal']=qualify_default_refusal(error)
        close('strict_default_cleanup')
        at('before_explicit_role')
        role=Cpu1ToGpu2Role.from_start_token(start_token)
        loader=api.CatalogueLoader(bpy,np,native_path,manifest,thread_role=role)
        loader.load();result['role_verify']=loader.verify()
        proof=result['role_verify']
        need(proof['recorded_source_threads']==1 and proof['actual_source_threads']==2
            and proof['raw_union_native_fields_exact'] is False and proof['art_fields_exact_under_role'] is True,
            'Explicit effective-role interpretation must remain distinct from raw archive equality')
        need(loader._catalogue==manifest,'Original sealed catalogue changed')
        observed=[]
        reverse={value:key for key,value in manifest['object_aliases'].items()}
        for key in ('A','B','C','B','A'):
            rows=loader.bindings(key);expected=manifest['cases'][key]
            need(len(rows)==len(expected)==1,'Tiny immutable case binding count differs')
            row,wanted=rows[0],expected[0]
            need(row.prototype.name==wanted['object'] and row.source_alias==reverse[wanted['object']]
                and [m.name if m else None for m in row.materials]==wanted['materials']
                and row.visible_camera is wanted['visible_camera'],'Immutable case binding changed')
            observed.append(key)
        result['case_order']=observed
        result['role_final_verify']=loader.verify()
        close('role_cleanup')
        need(cycles_registration(bpy,cycles)==stock,'Stock Cycles/context changed')
        result['factory_main_context_stock_exact']=True
        result['complete']=True
    except BaseException as error:
        result['errors'].append(dict(stage=result.get('stage'),error=repr(error),traceback=traceback.format_exc()[-12000:]))
    finally:
        if loader is not None:
            try:close('failure_cleanup')
            except BaseException as error:result['cleanup_errors'].append(repr(error))
        try:
            need(file_pin(manifest_path)==before_manifest and file_pin(native_path)==before_native,'CPU1 input file bytes changed')
            need(api.validate_manifest(json.loads(manifest_path.read_text()))==manifest,'Sealed CPU1 manifest changed')
            result['input_bookends_exact']=True
            need(native_state(bpy)==before and cycles_registration(bpy,cycles)==stock,'Final factory/stock state differs')
        except BaseException as error:result['errors'].append('bookend: '+repr(error))
        result['seconds']=time.monotonic()-began
        result['complete']=result['complete'] and not result['errors'] and not result['cleanup_errors']
        publish(out/'THREAD_ROLE_API.json',result)
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','input'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    from hybrid_batch_probe import pin_sources,current_memory_sampler,StageLog
    from assembly_probe import await_budget
    from frozen_catalogue_probe import publish
    helpers=('catalogue_thread_role_probe.py','test_catalogue_thread_role_probe.py','catalogue_thread_role.py',
        'frozen_catalogue.py','frozen_catalogue_probe.py','frozen_pose.py','frozen_pose_probe.py',
        'frozen_shader_fields.py','cycles_callback_probe.py','cycles_readback.py','hybrid_batch_probe.py',
        'material_probe.py','assembly_probe.py')
    paths=[HERE/name for name in helpers]+[
        HERE.parent/'cataphract-export-speed-20261029/system_probe.py',
        HERE.parent/'cataphract-low-memory-pilot-20261029/supervise.py']
    pins=pin_sources(args.source_ref,paths=paths)
    budget=await_budget(args.start_token)
    need(type(budget) is int and 0<budget<=2*2**30,'Consumer fixture requires unchanged2GiB maximum hard Job')
    sample,startup=current_memory_sampler();need(sample()['job_limit_bytes']==budget,'Actual hard Job differs')
    out,args.input=args.out.resolve(),args.input.resolve()
    work=(ROOT/'_work/cataphract-fast-export-20261102').resolve()
    need(out!=work and out.is_relative_to(work) and args.input.is_relative_to(work)
        and not out.is_relative_to(args.input.parent) and args.input.name=='CATALOGUE_INPUT.json','Separate owned input/output required')
    out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),'Preserve previous consumer evidence')
    import bpy
    import numpy as np
    import cycles
    from cycles_readback import official_signature
    official=official_signature(bpy,cycles)
    stages=StageLog(out/'stages.jsonl',sample,max_rows=32)
    try:result=run_fixture(bpy,np,cycles,args.input,out,stages,args.start_token)
    except BaseException as error:
        result=dict(schema='cat-catalogue-thread-role-api/1',complete=False,errors=[dict(stage='fixture_entry_or_publication',
            error=repr(error),traceback=traceback.format_exc()[-12000:])],cleanup_errors=[],cleanup_unverified=True)
    try:
        loaded=[Path(m.__file__).resolve() for m in tuple(sys.modules.values())
            if isinstance(getattr(m,'__file__',None),str) and Path(m.__file__).resolve().is_relative_to(ROOT)
            and Path(m.__file__).suffix=='.py']
        pins.update(pin_sources(args.source_ref,paths=loaded))
        need(pin_sources(args.source_ref,paths=[ROOT/name for name in pins])==pins,'Executed reader source bookend changed')
    except BaseException as error:result['errors'].append('source_bookend: '+repr(error));result['complete']=False
    result.update(source_ref=args.source_ref,source_files=pins,hard_job_bytes=budget,memory_startup=startup,
        official_cycles=official,stage_memory=stages.summary())
    stages.close();publish(out/'THREAD_ROLE_API.json',result)
    need(result['complete'],'Thread-role fixture incomplete; inspect exact evidence')


if __name__=='__main__':main()
