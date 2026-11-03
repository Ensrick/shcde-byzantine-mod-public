"""Finite actual-source occluder construction gate; no render or pool change.

One full170-source/78-case constructor and exact staged phase96. The adapter
owns only derived joined geometry/materials; its cleanup precedes original
snapshot cleanup and source/image bookends. Root owns the native execution.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FROZEN=ROOT/'art/cataphract/production/full_variants_20261028'
MAX_JOB_BYTES=7*2**29
SOURCE_OK='original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'


def native_render_settings(scene):
    """Bounded scalar readback only; missing properties are unknown, not defaults."""
    fields={
        'cycles':('device feature_set shading_system samples sample_offset time_limit use_layer_samples '
            'max_bounces diffuse_bounces glossy_bounces transmission_bounces transparent_max_bounces volume_bounces '
            'min_bounces min_light_bounces min_transparent_bounces seed use_animated_seed sampling_pattern '
            'use_adaptive_sampling adaptive_threshold adaptive_min_samples use_denoising denoiser '
            'denoising_prefilter denoising_input_passes denoising_quality denoising_use_gpu '
            'integrator direct_light_sampling_type use_light_tree light_sampling_threshold use_guiding '
            'caustics_reflective caustics_refractive blur_glossy sample_clamp_direct sample_clamp_indirect '
            'use_fast_gi fast_gi_method ao_bounces ao_bounces_render pixel_filter_type filter_width').split(),
        'render':('engine use_persistent_data film_transparent filter_width threads_mode threads '
            'resolution_x resolution_y resolution_percentage use_motion_blur motion_blur_shutter').split()}
    result=dict(cycles={},render={},missing=[],scene_name=scene.name,frame_current_final=scene.frame_current_final,
        scope='Actual source snapshot scene before occluder build; no settings edits/render or pool-film inference')
    for namespace,names in fields.items():
        owner=getattr(scene,namespace,None)
        for name in names:
            try:value=getattr(owner,name)
            except AttributeError:result['missing'].append(namespace+'.'+name);continue
            if (type(value) not in (bool,int,float,str) or (type(value) is float and not math.isfinite(value))
                    or (type(value) is str and len(value)>128)):
                raise RuntimeError('Unexpected render setting scalar: '+namespace+'.'+name)
            result[namespace][name]=value
    if type(result['frame_current_final']) not in (int,float) or not math.isfinite(result['frame_current_final']):
        raise RuntimeError('Finite actual source frame readback required')
    return result


def validate_budget(value):
    if type(value) is not int or not 0<value<=MAX_JOB_BYTES:
        raise RuntimeError('Occluder API probe requires a hard whole-Job cap at most3.5GiB')
    return value


def publish(out,result,*,name='API_PROBE.json'):
    path=Path(out)/name;pending=path.with_suffix('.pending')
    pending.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    pending.replace(path)


class GroupDiagnostics:
    MAX_EVENTS=240
    MAX_BYTES=2*1024**2
    def __init__(self,out):self.out,self.events=out,[]
    def __call__(self,event):
        if type(event) is not dict:raise ValueError('Plain bounded group diagnostic required')
        record=dict(schema='cat-occluder-group-diagnostics/1',events=self.events+[event])
        encoded=json.dumps(record,indent=2,allow_nan=False)+'\n'
        if len(record['events'])>self.MAX_EVENTS or len(encoded.encode())>self.MAX_BYTES:
            raise RuntimeError('Bounded group diagnostic budget exceeded')
        record=json.loads(encoded)
        publish(self.out,record,name='GROUP_DIAGNOSTICS.json')
        self.events=record['events']


def require_build(value):
    if (type(value) is not dict or value.get('complete') is not True
            or value.get('native_geometry_verified') is not True
            or value.get('geometry_not_duplicated') is not True
            or value.get('source_hidden_sets')!=3 or value.get('source_material_assignments')!=5
            or type(value.get('render_calls')) is not int or value['render_calls']!=0
            or value.get('pool_integrated') is not False):
        raise RuntimeError('Complete verified3-set/5-assignment no-render adapter proof required')
    before,after=value.get('geometry_before'),value.get('geometry_after')
    if (type(value.get('joined_cohort_count')) is not int or value['joined_cohort_count']<1
            or type(before) is not dict or type(after) is not dict
            or type(before.get('meshes')) is not int or type(after.get('meshes')) is not int
            or not 0<after['meshes']<before['meshes']):
        raise RuntimeError('Positive native joined-cohort and actual resident mesh reduction required')
    return value


def run_no_render(*,adapter_factory,source_guard,state,images,clear_snapshot,stage,out):
    """Injected finite control flow; every cleanup/bookend is attempted separately."""
    result=dict(complete=False,errors=[],cleanup_errors=[],render_calls=0,pool_integrated=False)
    owner=None;image_begun=False;before=None;started=time.monotonic()
    def cleanup(label,operation):
        try:stage('before_'+label)
        except Exception as error:result['cleanup_errors'].append(label+' telemetry: '+repr(error))
        try:result[label]=operation()
        except BaseException as error:result['cleanup_errors'].append(label+': '+repr(error))
        try:stage('after_'+label)
        except Exception as error:result['cleanup_errors'].append(label+' telemetry: '+repr(error))
    try:
        stage('before_image_bookend');result['image_before']=images.begin_bookend();image_begun=True
        stage('after_image_bookend');result['source_guard_before']=source_guard()
        before=state();result['state_before']=before
        owner=adapter_factory();stage('before_occluder_build')
        began=time.monotonic();result['build']=owner.build();require_build(result['build'])
        result['build_seconds']=time.monotonic()-began;stage('after_occluder_build')
    except BaseException as error:
        result['errors'].append(repr(error))
        result['traceback']=traceback.format_exc()
    finally:
        if owner is not None:
            cleanup('adapter_cleanup',owner.close)
            closed=result.get('adapter_cleanup')
            if type(closed) is not dict or closed.get('complete') is not True:
                result['cleanup_errors'].append('Adapter owned cleanup did not establish completion')
        def restored():
            after=state()
            if before is None or after!=before:raise RuntimeError('Source/Main/session or derived-ID inventory changed')
            return dict(unchanged=True,state=after)
        cleanup('restored_state_before_snapshot_clear',restored)
        cleanup('snapshot_cleanup',clear_snapshot)
        cleanup('source_guard_after',source_guard)
        if image_begun:
            cleanup('image_after',images.finish_bookend)
            after=result.get('image_after')
            if type(after) is not dict or after.get('preserved') is not True:
                result['cleanup_errors'].append('Packed image bytes/node references were not preserved')
        else:result['cleanup_errors'].append('Initial image bookend unverified')
        result.update(complete=not result['errors'] and not result['cleanup_errors'],
            elapsed_seconds=time.monotonic()-started,native_pixels_verified=False,
            hardware_blas_observed=False,quality_equivalence_verified=False)
        publish(out,result,name='EXPERIMENT.json')
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out','scratch','cache'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import (validate_paths,pin_sources,source_paths,StageLog,current_memory_sampler)
    from assembly_probe import await_budget
    from execution_inputs import ExecutionInputs
    out,scratch,cache=validate_paths(args.out,args.scratch,args.cache)
    out.mkdir(parents=True,exist_ok=True)
    result=dict(schema='cat-actual-occluder-api-probe/1',complete=False,errors=[],cleanup_errors=[],
        source_ref=args.source_ref,rgb_rendered=False,render_calls=0,pool_integrated=False,
        source_saved=False,bank_written=False,installed=False,quality_equivalence_verified=False)
    cap=boundary=stages=execution=None;source_files={};snapshot_cleanup_attempted=False
    started=time.monotonic()
    try:
        source_files=pin_sources(args.source_ref,paths=source_paths()+[HERE/name for name in
            ('occluder_join.py','occluder_join_probe.py','join_probe.py','native_group_probe.py','execution_inputs.py')])
        result['hard_job_limit_bytes']=validate_budget(await_budget(args.start_token))
        execution=ExecutionInputs(ROOT,args.source_ref,'lance_walk')
        sample,startup=current_memory_sampler();result['memory_startup']=startup
        stages=StageLog(out/'stages.jsonl',sample);stages('before_native_imports')
        import bpy
        from assembly_probe import (full_capture_class,freeze_snapshot_boundary,clear_owned_snapshot,inventory_identity)
        from guard_cache import ReadOnlyImageHashScope
        from hybrid_batch import inventory_cases
        from image_residency import ImageResidency
        from occluder_join import OccluderJoin
        from selective import staged
        from source_refs import load_prepared
        from view_probe import verified_preparation
        def loaded_paths():
            return [Path(module.__file__) for module in list(sys.modules.values())
                if isinstance(getattr(module,'__file__',None),str)
                and Path(module.__file__).is_relative_to(ROOT) and Path(module.__file__).suffix=='.py']
        source_files.update(pin_sources(args.source_ref,paths=loaded_paths()))
        loadout=sys.modules['loadout']
        if Path(loadout.__file__).resolve()!=(FROZEN/'loadout.py').resolve():
            raise RuntimeError('Original registered native loadout required')
        identity=lambda:(bpy.data.filepath,tuple((scene.name,scene.as_pointer()) for scene in bpy.data.scenes))
        def hit_only(path,root,native_loadout,**kwargs):
            def refuse():raise RuntimeError('No native discovery allowed; existing prepared cache HIT required')
            return load_prepared(path,root,native_loadout,discovery_context_factory=refuse)
        prepared,preparation=verified_preparation(hit_only,cache,ROOT,loadout,identity)
        if preparation['first']['hit'] is not True:raise RuntimeError('Existing prepared HIT required')
        result['preparation']=preparation
        item=next(row for row in json.loads((FROZEN/'inputs.json').read_text())['actions'] if row['action']=='lance_walk')
        def guard():
            with ReadOnlyImageHashScope(loadout.n,scene_identity=identity) as scope:value=cap.verify()
            if value.get(SOURCE_OK) is not True:raise RuntimeError('Original native source guard did not establish preservation')
            return dict(result=value,memo=scope.report())
        def clear():
            nonlocal snapshot_cleanup_attempted
            snapshot_cleanup_attempted=True
            return clear_owned_snapshot(cap,boundary,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
        stages('before_full_constructor');began=time.monotonic()
        cap=full_capture_class(staged)(item,scratch,prepared=prepared)
        result['constructor_seconds']=time.monotonic()-began;stages('after_full_constructor')
        if len(cap.sources)!=170 or len(cap.cases)!=78 or cap.clones or cap.tiles:
            raise RuntimeError('Exact untiled full170-source/78-case constructor required')
        execution.verify('after-construction');source_files.update(pin_sources(args.source_ref,paths=loaded_paths()))
        boundary=freeze_snapshot_boundary(cap,objects=bpy.data.objects,meshes=bpy.data.meshes,main_identity=identity)
        result['source_guard_before_snapshot']=guard()
        stages('before_staged_snapshot');began=time.monotonic()
        staged.StagedNativeCapture.snapshot(cap,96)
        result['snapshot_seconds']=time.monotonic()-began;stages('after_staged_snapshot')
        if cap.phase!=96 or len(cap.clones)!=170 or cap.tiles or cap.tile_geometry:
            raise RuntimeError('One complete untiled source96 snapshot required')
        def state():
            ids={}
            for name in ('objects','meshes','materials','node_groups','collections','images'):
                values=getattr(bpy.data,name)
                if len(values)>50000:raise RuntimeError('Bounded derived-ID inventory required')
                ids[name]=tuple(sorted(value.as_pointer() for value in values))
            return dict(main=identity(),session=id(cap.session),scene=cap.s.as_pointer(),
                protected_inventory=inventory_identity(cap),ids=ids)
        images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:cap.s,
            materials_getter=lambda:bpy.data.materials,main_identity=identity)
        result['native_render_settings_before_build']=native_render_settings(cap.s)
        groups=GroupDiagnostics(out)
        result['experiment']=run_no_render(adapter_factory=lambda:OccluderJoin(cap,render_keys=tuple(inventory_cases()),bpy=bpy,allow_hue=True,diagnostic=groups),
            source_guard=guard,state=state,images=images,clear_snapshot=clear,stage=stages,out=out)
        if not result['experiment']['complete']:raise RuntimeError('Occluder construction/ownership/bookend gate failed')
        result['complete']=True
    except BaseException as error:
        result['errors'].append(repr(error));result['traceback']=traceback.format_exc()
    finally:
        if cap is not None:
            if boundary is not None and not snapshot_cleanup_attempted:
                try:result['fallback_snapshot_cleanup']=clear()
                except BaseException as error:result['cleanup_errors'].append('snapshot: '+repr(error))
            try:result['source_guard_final']=guard()
            except BaseException as error:result['cleanup_errors'].append('source: '+repr(error))
        if execution is not None:
            try:execution.verify('final-close')
            except BaseException as error:result['cleanup_errors'].append('execution_inputs: '+repr(error))
            result['execution_inputs']=execution.receipt()
        if source_files:
            try:
                if pin_sources(args.source_ref,paths=[ROOT/path for path in source_files])!=source_files:
                    raise RuntimeError('Executed source/helper bytes changed')
                result['committed_sources_unchanged']=True
            except BaseException as error:result['cleanup_errors'].append('sources: '+repr(error))
        result.update(source_files=source_files,total_seconds=time.monotonic()-started,
            limits='Native construction/geometry/owned cleanup only. No GPU render, pixels, lighting, pool integration, bank, installation or45-minute throughput qualification.')
        if stages is not None:
            try:result['stage_memory']=stages.summary();stages.close()
            except BaseException as error:result['cleanup_errors'].append('stage_log: '+repr(error))
        if result['cleanup_errors']:result['complete']=False
        publish(out,result)
    if not result['complete']:raise RuntimeError('Occluder API probe failed; inspect API_PROBE.json')
    print(json.dumps(dict(complete=True,api_probe=str(out/'API_PROBE.json'),rgb_rendered=False)))


if __name__=='__main__':main()
