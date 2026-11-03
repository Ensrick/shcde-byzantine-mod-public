"""Finite asset-free native join roundtrip experiment; no actor/normal repair.

Use the exact retained grip frame. Strict native-frame failures remain visible;
only same-matrix owned copies are tested in a common identity join frame.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import join_probe as base

GRIP=((.23726995289325714,-.027642158791422844,.5944303274154663,.4179867208003998),
      (.4123499393463135,.46903082728385925,-.1427805870771408,-.4364639222621918),
      (-.42904478311538696,.4354934096336365,.1915065348148346,1.6752036809921265),
      (0.,0.,0.,1.))
MODES=('native_frame','identity_control','common_identity_then_restore')
SHAPES=('coarse','skinny','offset_skinny')


def points(shape):
    if shape not in SHAPES:raise ValueError('Unknown finite triangle fixture')
    result=((0.,0.,0.),(.01,0.,0.),(0.,.01,0.)) if shape=='coarse' else (
        (0.,0.,0.),(.01,.005,.003),(.011,.00551,.0033))
    return [tuple(value+(.71,-.19,.28)[axis] if shape=='offset_skinny' else value
                  for axis,value in enumerate(row)) for row in result]


def readback(objects):
    import numpy as np
    geometry=base.corners(objects);raw={}
    for obj in objects:
        mesh=obj.data
        custom=mesh.attributes.get('custom_normal')
        for tri in mesh.loop_triangles:
            face=tri.polygon_index;source=int(mesh.attributes['probe_source'].data[face].value)
            tag=int(mesh.attributes['probe_face'].data[face].value)
            for loop in tri.loops:
                key=str((source,tag,int(mesh.attributes['probe_corner'].data[loop].value)))
                co=np.array(mesh.vertices[mesh.loops[loop].vertex_index].co,dtype='<f4')
                normal=np.array(mesh.corner_normals[loop].vector,dtype='<f4')
                packed=list(custom.data[loop].value) if custom else None
                geometry['corners'][key]['packed_custom_normal']=packed
                raw[key]=dict(local_co=co.tolist(),local_co_f32_hex=co.tobytes().hex(),
                    local_decoded_normal=normal.tolist(),local_normal_f32_hex=normal.tobytes().hex(),packed=packed)
    if not 0<len(raw)<=64:raise RuntimeError('Finite tiny corner readback required')
    return dict(geometry=geometry,raw=raw)


def compare(before,after):
    proof=base.compare(before['geometry'],after['geometry'])
    proof.update(local_position_bits_exact=all(value['local_co_f32_hex']==after['raw'][key]['local_co_f32_hex']
        for key,value in before['raw'].items()),
        local_decoded_normal_bits_exact=all(value['local_normal_f32_hex']==after['raw'][key]['local_normal_f32_hex']
        for key,value in before['raw'].items()),
        packed_custom_normal_bits_exact=all(value['packed']==after['raw'][key]['packed'] for key,value in before['raw'].items()))
    return proof


def source_state(objects):return dict(native=base.original_state(objects),readback=readback(objects))


def run_case(bpy,sources,collection,before,mode):
    from mathutils import Matrix
    if mode not in MODES:raise ValueError('Unknown native join mode')
    owner=base.OwnedIDs(bpy,allowed_collections=[collection.as_pointer()]);copies=[];result={}
    try:
        for source in sources:
            obj=owner.add('objects',source.copy());obj.data=owner.add('meshes',source.data.copy())
            collection.objects.link(obj);copies.append(obj)
        if base.canonical(source_state(copies)['readback'])!=base.canonical(before['readback']):
            raise RuntimeError('Initial complete numeric copy changed source fixture')
        frame=copies[0].matrix_world.copy()
        if any(tuple(tuple(row) for row in obj.matrix_world)!=tuple(tuple(row) for row in frame) for obj in copies):
            raise RuntimeError('Exact common source matrix required; never snap another frame')
        if mode=='identity_control':
            for obj in copies:obj.matrix_world=Matrix.Identity(4)
            bpy.context.view_layer.update()
        reference=readback(copies);result['before']=reference
        result['input_world_matrices']=[[list(row) for row in obj.matrix_world] for obj in copies]
        reasons=base.join_rejections(copies)
        if reasons:raise RuntimeError('; '.join(reasons))
        if mode=='common_identity_then_restore':
            for obj in copies:obj.matrix_world=Matrix.Identity(4)
            bpy.context.view_layer.update()
        with bpy.context.temp_override(active_object=copies[0],object=copies[0],
                selected_objects=copies,selected_editable_objects=copies):
            if not bpy.ops.object.join.poll() or bpy.ops.object.join('EXEC_DEFAULT',False)!={'FINISHED'}:
                raise RuntimeError('Native join did not finish')
        result['native_operator_finished']=True
        if mode=='common_identity_then_restore':
            copies[0].matrix_world=frame;bpy.context.view_layer.update()
        result['after']=readback([copies[0]])
        result['output_world_matrix']=[list(row) for row in copies[0].matrix_world]
        result['proof']=compare(reference,result['after'])
    except BaseException as error:result['error']=repr(error)
    finally:
        try:result['cleanup']=owner.close()
        except BaseException as error:result['cleanup_error']=repr(error)
        try:result['synthetic_originals_exact']=base.canonical(source_state(sources))==base.canonical(before)
        except BaseException as error:result['source_guard_error']=repr(error)
    result['lifecycle_ok']=('error' not in result and 'cleanup_error' not in result and 'source_guard_error' not in result
        and result.get('cleanup',{}).get('complete') is True and result.get('synthetic_originals_exact') is True)
    return result


def summary(cases,bookends):
    expected={shape+'/'+normal+'/'+mode for shape in SHAPES for normal in ('auto','custom') for mode in MODES}
    complete=set(cases)==expected and bookends and all(value.get('lifecycle_ok') for value in cases.values())
    controls=complete and all(value.get('proof',{}).get('passed')
        and value['proof'].get('local_position_bits_exact') and value['proof'].get('packed_custom_normal_bits_exact')
        and value['proof'].get('local_decoded_normal_bits_exact')
        for key,value in cases.items() if not key.endswith('/native_frame'))
    causal=[]
    for shape in SHAPES:
        for normal in ('auto','custom'):
            key=shape+'/'+normal;direct=cases.get(key+'/native_frame',{}).get('proof',{})
            restored=cases.get(key+'/common_identity_then_restore',{}).get('proof',{})
            if (direct.get('maximum_abs_error',{}).get('normal',0)>2e-5
                    and direct.get('packed_custom_normal_bits_exact') and not direct.get('local_position_bits_exact',True)
                    and restored.get('passed') and restored.get('local_position_bits_exact')):causal.append(key)
    return dict(experiment_complete=complete,common_frame_controls_supported=controls,causal_reproductions=causal,
        native_frame_all_normals_preserved=complete and all(value.get('proof',{}).get('passed') for value in cases.values()),
        candidate_ready_for_actor_trial=bool(controls and causal),normal_atol=2e-5,position_atol=4e-6,
        no_assets=True,render_calls=0,pool_integrated=False,normal_repair_performed=False,pixel_fidelity_qualified=False)


def probe(bpy):
    from mathutils import Matrix
    outer=base.OwnedIDs(bpy);result={'cases':{}};sources=[]
    selection={obj.as_pointer():obj.select_get() for obj in bpy.data.objects}
    active=bpy.context.view_layer.objects.active;active_id=active.as_pointer() if active else None
    try:
        collection=outer.add('collections',bpy.data.collections.new('CAT_Join_Frame_API'))
        bpy.context.scene.collection.children.link(collection)
        material=outer.add('materials',bpy.data.materials.new('CAT_Join_Frame_Source'));material.use_nodes=True
        fixtures=[]
        for shape in SHAPES:
            for normal in ('auto','custom'):
                pair=[]
                for i in range(2):
                    mesh=outer.add('meshes',bpy.data.meshes.new('CAT_Join_Frame_Source'))
                    mesh.from_pydata(points(shape),[],[(0,1,2)]);mesh.materials.append(material)
                    mesh.polygons[0].use_smooth=True
                    uv=mesh.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[0.,0.,1.,0.,0.,1.])
                    for name,kind,domain,field,values in (
                        ('probe_source','INT','FACE','value',[i]),('probe_face','INT','FACE','value',[0]),
                        ('probe_corner','INT','CORNER','value',[0,1,2]),('piece','INT','FACE','value',[10+i]),
                        ('sprite_team','FLOAT','FACE','value',[.25]),
                        ('CAT_Native_Coord_probe','FLOAT_VECTOR','POINT','vector',[v for row in points(shape) for v in row])):
                        mesh.attributes.new(name=name,type=kind,domain=domain).data.foreach_set(field,values)
                    if normal=='custom':mesh.normals_split_custom_set([(.31,.57,.76)]*3)
                    obj=outer.add('objects',bpy.data.objects.new('CAT_Join_Frame_Source',mesh))
                    collection.objects.link(obj);obj.matrix_world=Matrix(GRIP);pair.append(obj);sources.append(obj)
                fixtures.append((shape+'/'+normal,pair))
        bpy.context.view_layer.update()
        for key,pair in fixtures:
            before=source_state(pair)
            for mode in MODES:
                value=run_case(bpy,pair,collection,before,mode);result['cases'][key+'/'+mode]=value
                if not value['lifecycle_ok']:raise RuntimeError('Case API/ownership failure; stop native mutation')
    except BaseException as error:result['error']=repr(error)
    finally:
        try:result['fixture_cleanup']=outer.close()
        except BaseException as error:result['fixture_cleanup_error']=repr(error)
        current=bpy.context.view_layer.objects.active
        result['protected_selection_exact']=selection=={obj.as_pointer():obj.select_get() for obj in bpy.data.objects}
        result['protected_active_exact']=active_id==(current.as_pointer() if current else None)
    bookends=('error' not in result and 'fixture_cleanup_error' not in result and result['protected_selection_exact']
        and result['protected_active_exact'] and result.get('fixture_cleanup',{}).get('complete'))
    result.update(summary(result['cases'],bookends));return result


def main():
    parser=argparse.ArgumentParser()
    for name in ('start-token','out'):parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--source-ref',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    import assembly_probe
    sources=assembly_probe.committed_sources(args.source_ref);raw={}
    for path in (Path(__file__).resolve(),HERE/'join_probe.py'):
        data=path.read_bytes();relative=path.relative_to(ROOT).as_posix()
        committed=subprocess.check_output(['git','-C',str(ROOT),'show',args.source_ref+':'+relative],creationflags=subprocess.CREATE_NO_WINDOW)
        if data.replace(b'\r\n',b'\n')!=committed:raise RuntimeError('Uncommitted finite API input: '+relative)
        raw[path]=data
    budget=base.validate_budget(assembly_probe.await_budget(args.start_token))
    out=args.out.resolve();work=(ROOT/'_work/cataphract-fast-export-20261102').resolve()
    if out==work or not out.is_relative_to(work):raise ValueError('Owned API output required')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('Fresh finite API output required')
    import bpy
    result=probe(bpy)
    result.update(source_ref=args.source_ref,job_limit_bytes=budget,source_files=sources,
        probe_files={str(path.relative_to(ROOT)):hashlib.sha256(data).hexdigest() for path,data in raw.items()},
        matrix_provenance='Exact R114 grip frame retained by occluder_fixed_20261103T090426Z phase96; no asset opened')
    if assembly_probe.committed_sources(args.source_ref)!=sources or any(path.read_bytes()!=data for path,data in raw.items()):
        result['source_bookend_error']='Committed API/helper source changed';result['candidate_ready_for_actor_trial']=False
    (out/'API_PROBE.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    if not result['candidate_ready_for_actor_trial']:raise RuntimeError('Causal/common-frame API gate not established; see API_PROBE.json')


if __name__=='__main__':main()
