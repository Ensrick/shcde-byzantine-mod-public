"""Bounded fresh native global-phase observations; no reused failed callbacks."""
from pathlib import Path
import ast,json,sys
import bpy,numpy as np
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN.parent/'actor_staged_r43'))
from common import LEGACY,write,assignments
from contracts import sha
SPEC=None

def configure(spec):
    global SPEC
    from contracts import validate_domain
    validate_domain(spec['chunk']);assert spec['kind']=='new_r46' and spec['chunk']['index']>=3;SPEC=spec

def boundary(index):
    dg=bpy.context.evaluated_depsgraph_get();dg.update();rigs={}
    for obj in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
        evaluated=obj.evaluated_get(dg)
        rigs[obj.name]=dict(world=[list(r) for r in evaluated.matrix_world],
            pose={p.name:[list(r) for r in p.matrix] for p in evaluated.pose.bones},
            basis={p.name:[list(r) for r in p.matrix_basis] for p in obj.pose.bones})
    assert len(rigs)==4
    return dict(global_index=index,frame=index/2,rigs=rigs,active_actions=assignments(),
        mace_world=[list(r) for r in bpy.data.objects['Lord_Mace'].evaluated_get(dg).matrix_world])

def adapted_source(chunk):
    from contracts import sampled_indices
    indices=sampled_indices(chunk);first,last=indices[0],indices[-1];count=len(indices)
    text=(LEGACY/'capture_contact_v7.py').read_text()
    replacements={
        'shape=(565, len(v), 3)':'shape=('+str(count)+', len(v), 3)',
        'shape=[565, len(v), 3]':'shape=['+str(count)+', len(v), 3]',
        'actual_byte_payload=565*len(v)*24':'actual_byte_payload='+str(count)+'*len(v)*24',
        'for index in range(565):':'for index in range('+str(first)+','+str(last+1)+'):',
        'buffer[index] = v':'buffer[index-'+str(first)+'] = v',
        'observed_rows=index+1, first=0., last=frame, step=.5,':'observed_rows=index-'+str(first)+'+1, first='+str(first/2)+', last=frame, step=.5, global_index=index,',
        'keyed_action_sampling=keyed, planned_rows=565,':'keyed_action_sampling=keyed, planned_rows='+str(count)+',',
        'assert count == 565':'assert count == '+str(count),
        "input=build_info, frames=565, range=[0,282], step=.5,":"input=build_info, frames="+str(count)+", range=["+str(first/2)+','+str(last/2)+"], step=.5, global_indices=list(range("+str(first)+','+str(last+1)+')),' ,
        'action_curves_created=bool(keyed), durable_actual_rows=565,':'action_curves_created=bool(keyed), durable_actual_rows='+str(count)+',',
        "status='RED complete diagnostic capture; no accepted gesture'":"status='COMPLETE ACTUAL CHUNK CAPTURE; FULL DOMAIN PENDING'",
    }
    for old,new in replacements.items():assert text.count(old)==1,(old,text.count(old));text=text.replace(old,new)
    # Hash banks with bounded reads rather than original read_bytes allocation.
    old='from capture_contact_v3 import NAMES, RIGS, sha, matrix, joint_frames, original_source_metadata';assert text.count(old)==1
    text=text.replace(old,'from capture_contact_v3 import NAMES, RIGS, matrix, joint_frames, original_source_metadata\nfrom contracts import sha')
    ast.parse(text);return text

def capture(root,gk,build_info,original,diagnostic_poses,keyed=False,extra_names=(),expected_triangles=None,after_durable_sample=None):
    from contracts import sampled_indices
    assert SPEC is not None and keyed and after_durable_sample is not None
    chunk=SPEC['chunk'];indices=sampled_indices(chunk);boundaries={}
    def after(index,frame,surfaces,pose,contact):
        after_durable_sample(index,frame,surfaces,pose,contact)
        assert not after_durable_sample.__globals__['half_quality'],'Original keyed temporal quality failure'
        if index in (indices[0],indices[-1]):boundaries[str(index)]=boundary(index)
    namespace={'__name__':'_r46_original_chunk_capture','__file__':str(LEGACY/'capture_contact_v7.py')}
    exec(compile(adapted_source(chunk),namespace['__file__'],'exec'),namespace)
    report=namespace['capture'](root,gk,dict(build_info,chunk=chunk,global_indices=indices),original,diagnostic_poses,keyed=keyed,extra_names=extra_names,expected_triangles=expected_triangles,after_durable_sample=after)
    assert set(boundaries)=={str(indices[0]),str(indices[-1])}
    write(Path(root)/'BOUNDARIES.json',dict(schema='lord_r46_chunk_boundaries/1',chunk=chunk,rows=boundaries))
    return report
