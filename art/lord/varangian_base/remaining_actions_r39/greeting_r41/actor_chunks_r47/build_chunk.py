"""Original unchanged model/critical guards on a bounded global phase interval."""
from pathlib import Path
import ast,json,sys
OWN=Path(__file__).resolve().parent;STAGED=OWN.parent/'actor_staged_r43'
sys.path[:0]=[str(OWN),str(STAGED)]
import capture_chunk
from contracts import sha,verify,sampled_indices

def critical_evaluate_definition():
    """Original evaluate plus a strict negative proof only after unresolved zero/single points."""
    path=STAGED.parents[1]/'greeting/greeting_critical_v8.py'
    tree=ast.parse(path.read_text())
    method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='evaluate')
    additions={
        'holding_witnesses':ast.parse('disjoint_bvh_candidates=[]').body,
        'points':ast.parse('''if len(points)<2:
    separation_proof=_r47_prove_disjoint(mv[mt[p[0]]],hv[ht[p[1]]],self.intersection_points.diagnostics)
    if separation_proof is not None:
        assert isinstance(separation_proof,dict) and separation_proof
        disjoint_bvh_candidates.append(dict(object=HANDS,mace_face=p[0],hand_face=p[1],classification='strict_disjoint_not_holding',proof=separation_proof))
        continue
''').body}
    hits=dict.fromkeys(additions,0)
    for parent in list(ast.walk(method)):
        for _,value in ast.iter_fields(parent):
            if not isinstance(value,list):continue
            for index,node in list(enumerate(value)):
                if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in additions:
                    key=node.targets[0].id;value[index+1:index+1]=additions[key];hits[key]+=1
    assert hits==dict.fromkeys(additions,1)
    last=method.body[-1];assert isinstance(last,ast.Return) and isinstance(last.value,ast.Call) and isinstance(last.value.func,ast.Name) and last.value.func.id=='dict'
    result=ast.parse("result={}\nif disjoint_bvh_candidates:result['proved_disjoint_bvh_candidates']=disjoint_bvh_candidates\nreturn result").body
    result[0].value=last.value;method.body[-1:]=result
    return ast.fix_missing_locations(method)


def adapted_critical_class(provenance):
    from common import critical_class as source_factory
    import contact_separation as separation
    assert Path(separation.__file__).resolve()==(OWN/'contact_separation.py').resolve()
    base=source_factory(provenance)
    namespace=dict(base.evaluate.__globals__,_r47_prove_disjoint=separation.prove_disjoint)
    exec(compile(ast.Module(body=[critical_evaluate_definition()],type_ignores=[]),str(OWN/'build_chunk.py'),'exec'),namespace)
    class CurrentCritical(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.intersection_points=separation.bind_shared_budget(self.intersection_points)
    CurrentCritical.evaluate=namespace['evaluate']
    return CurrentCritical


def adapted_source(chunk):
    indices=sampled_indices(chunk);text=(STAGED/'stage2.py').read_text()
    old='from common import *';assert text.count(old)==1;text=text.replace(old,old+'\nfrom contracts import sha,verify\ncritical_class=_r47_critical_class')
    old='from capture_contact_v7 import capture';assert text.count(old)==1;text=text.replace(old,'from capture_chunk import capture')
    old="sha(OWN/'run_stage1.py')";assert text.count(old)==1;text=text.replace(old,"sha(STAGED/'run_stage1.py')")
    old="native_pose_keys='Actual saved native owned LINEAR greeting channels; fresh full565 verification; no reused failed prefix'";assert text.count(old)==1;text=text.replace(old,"native_pose_keys='Actual saved native owned LINEAR greeting channels; bounded fresh global-index chunk; preceding context included'")
    old="report['frames']==report['durable_actual_rows']==565";assert text.count(old)==1;text=text.replace(old,"report['frames']==report['durable_actual_rows']=="+str(len(indices)))
    old="[f'phase_{i:03}.json' for i in range(565)]";assert text.count(old)==1;text=text.replace(old,"[f'phase_{i:03}.json' for i in "+repr(indices)+']')
    old='for i,path in enumerate(paths):';assert text.count(old)==1;text=text.replace(old,'for i,path in zip('+repr(indices)+',paths):')
    old="    scene.frame_set(0);bpy.context.view_layer.update();after=signature();expected=json.loads((p1root/'KEYED_STATIC_SIGNATURE.json').read_text());assert after==expected,'Saved provisional model/actions changed during565 QA'"
    new="""    scene.frame_set(0);bpy.context.view_layer.update();native_after=signature()
    expected_path=p1root/'KEYED_STATIC_SIGNATURE.json';expected=json.loads(expected_path.read_text())
    after=json.loads(json.dumps(native_after,allow_nan=False))
    write(out/'ACTUAL_STATIC_SIGNATURE.json',after)
    comparison=dict(schema='lord_r45_static_signature_comparison/1',normalization='json.loads(json.dumps(native_signature, allow_nan=False)); no value or category exclusions',expected_signature=dict(path=str(expected_path.resolve()),sha256=sha(expected_path)),actual_signature=dict(path=str((out/'ACTUAL_STATIC_SIGNATURE.json').resolve()),sha256=sha(out/'ACTUAL_STATIC_SIGNATURE.json')),raw_equal=native_after==expected,canonical_equal=after==expected,raw_differing_categories=[k for k in sorted(set(native_after)|set(expected)) if k not in native_after or k not in expected or native_after[k]!=expected[k]],canonical_differing_categories=[k for k in sorted(set(after)|set(expected)) if k not in after or k not in expected or after[k]!=expected[k]])
    write(out/'STATIC_SIGNATURE_COMPARISON.json',comparison)
    assert after==expected,'Saved provisional model/actions changed during565 QA'"""
    assert text.count(old)==1;text=text.replace(old,new)
    old="'geometry/CAPTURE.json')";assert text.count(old)==1;text=text.replace(old,"'geometry/CAPTURE.json','geometry/BOUNDARIES.json','ACTUAL_STATIC_SIGNATURE.json','STATIC_SIGNATURE_COMPARISON.json')")
    # Everything through final complete model/source/action equality is retained.
    start=text.index('    action=dict(action_id=');text=text[:start]+'''    checks=dict(actual_keyed_half_samples=len(_indices),global_indices=_indices,source_fidelity_failures=0,dense_temporal_failures=0,keyed_temporal_failures=0,critical_violations=0,saved_reopen_authority=stage1_ref)
    final=dict(schema='lord_r47_greeting_chunk/1',status='COMPLETE_NATIVE_CHUNK; FULL_DOMAIN_PENDING',source=p1['source'],candidate=p1['candidate'],clock=p1['clock'],active_actions=p1['active_actions'],chunk=_chunk,checks=checks,native_freeze=dict(path=str(freeze.resolve()),sha256=freeze_sha),stage1_receipt=stage1_ref,stage1_resource=resource_ref,authorities=authorities,full_static_signature_equal=True,source_candidate_unchanged=True,limitations='One actual native chunk only; closed original-handle resource0 and complete565 aggregate required. No model save, cloth, author approval or game export.')
    write(out/'CHUNK.json',final);print('R47 complete bounded native chunk',_chunk,flush=True)
if __name__=='__main__':main()
'''
    ast.parse(text);return text

def main():
    freeze=Path(sys.argv[-1]);spec=json.loads(freeze.read_text());verify(spec['sha256']);capture_chunk.configure(spec)
    indices=sampled_indices(spec['chunk']);text=adapted_source(spec['chunk'])
    exec(compile(text,str(Path(__file__)),'exec'),dict(__file__=str(Path(__file__)),__name__='__main__',STAGED=STAGED,_chunk=spec['chunk'],_indices=indices,_r47_critical_class=adapted_critical_class))
if __name__=='__main__':main()
