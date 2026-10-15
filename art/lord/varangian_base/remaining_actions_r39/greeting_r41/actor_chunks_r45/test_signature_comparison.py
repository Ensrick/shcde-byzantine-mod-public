"""Focused production-source regression; no Blender or native model simulation."""
from pathlib import Path
import argparse,ast,copy,json,types
import contracts

OWN=Path(__file__).resolve().parent
EXPECTED_SHA='4ca840134041213a1f8c735e46d5ea4c33e37f4079aab3f86afe75a2d827acbd'

def write(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--expected-signature',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert contracts.sha(a.expected_signature)==EXPECTED_SHA and not a.out.exists();a.out.mkdir(parents=True)
    expected=json.loads(a.expected_signature.read_text());native=copy.deepcopy(expected)
    signature_path=OWN.parents[2]/'skirt_restore_r29/model_signature.py'
    # Use the actual signature emitter's shape-key expression, with explicit
    # stand-ins only for native key-block storage and its pre-existing hash.
    tree=ast.parse(signature_path.read_text())
    expression=next(n.value for n in ast.walk(tree) if isinstance(n,ast.keyword) and n.arg=='shape_keys')
    expression=compile(ast.Expression(expression),str(signature_path),'eval')
    tuple_rows=0
    for name,mesh in expected['meshes'].items():
        if mesh['shape_keys'] is None:continue
        shape=types.SimpleNamespace(key_blocks=[types.SimpleNamespace(name=n,data=h) for n,h in mesh['shape_keys']])
        actual=eval(expression,dict(shape=shape,buffer_hash=lambda data,*_:data))
        assert all(type(row) is tuple for row in actual);native['meshes'][name]['shape_keys']=actual;tuple_rows+=len(actual)
    assert tuple_rows>0 and native!=expected and json.loads(json.dumps(native,allow_nan=False))==expected
    staged=OWN.parent/'actor_staged_r43'
    oldtree=ast.parse((staged/'stage2.py').read_text())
    old=next(n for n in ast.walk(oldtree) if isinstance(n,ast.Assert) and isinstance(n.msg,ast.Constant) and n.msg.value=='Saved provisional model/actions changed during565 QA')
    oldcode=compile(ast.Module(body=[old],type_ignores=[]),str(staged/'stage2.py'),'exec')
    try:exec(oldcode,dict(after=native,expected=expected))
    except AssertionError:pass
    else:raise AssertionError('Old production comparison did not reproduce tuple/list false RED')
    source=ast.parse((OWN/'build_chunk.py').read_text());fn=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='adapted_source')
    namespace=dict(STAGED=staged,ast=ast,sampled_indices=contracts.sampled_indices)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(OWN/'build_chunk.py'),'exec'),namespace)
    generated=namespace['adapted_source'](contracts.PLAN[0]);mainfn=next(n for n in ast.parse(generated).body if isinstance(n,ast.FunctionDef) and n.name=='main')
    first=next(i for i,n in enumerate(mainfn.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='native_after' for t in n.targets))
    last=next(i for i,n in enumerate(mainfn.body) if i>first and isinstance(n,ast.Assert) and isinstance(n.msg,ast.Constant) and n.msg.value=='Saved provisional model/actions changed during565 QA')
    code=compile(ast.Module(body=mainfn.body[first:last+1],type_ignores=[]),str(OWN/'build_chunk.py'),'exec')
    authority=a.out/'authority';authority.mkdir();(authority/'KEYED_STATIC_SIGNATURE.json').write_bytes(a.expected_signature.read_bytes())
    cases=[]
    def check(name,value,refuse=False):
        out=a.out/name;out.mkdir();ns=dict(signature=lambda:value,p1root=authority,out=out,json=json,write=write,sha=contracts.sha)
        try:exec(code,ns)
        except AssertionError:
            assert refuse,name
            assert (out/'ACTUAL_STATIC_SIGNATURE.json').is_file() and (out/'STATIC_SIGNATURE_COMPARISON.json').is_file()
            assert json.loads((out/'STATIC_SIGNATURE_COMPARISON.json').read_text())['canonical_equal'] is False
        else:
            assert not refuse,name
            write(out/'KEYED_STATIC_SIGNATURE.json',ns['after']);contracts.validate_signature_proof(out,authority)
        cases.append(dict(name=name,expected_refusal=refuse,actual_signature_and_diagnostics_before_assertion=True))
    check('tuple_list_only',native)
    good=a.out/'tuple_list_only';comparison=json.loads((good/'STATIC_SIGNATURE_COMPARISON.json').read_text())
    assert comparison['raw_equal'] is False and comparison['canonical_equal'] is True and comparison['raw_differing_categories']==['meshes']
    for category in ('actions','armatures','materials'):
        changed=copy.deepcopy(native);key=next(iter(changed[category]));changed[category][key]='changed-value'
        check('changed_'+category,changed,True)
    changed=copy.deepcopy(native);key=next(iter(changed['meshes']));changed['meshes'][key]['co']='changed-coordinate-hash';check('changed_mesh',changed,True)
    changed=copy.deepcopy(native);key=next(iter(changed['bindings']));changed['bindings'][key]['local'][0][0]+=1e-9;check('changed_binding_numeric',changed,True)
    changed=copy.deepcopy(native);key=next(k for k,v in changed['meshes'].items() if v['shape_keys']);row=changed['meshes'][key]['shape_keys'][0];changed['meshes'][key]['shape_keys'][0]=(row[0],'changed-shape-hash');check('changed_shape_key',changed,True)
    changed=copy.deepcopy(native);key=next(iter(changed['bindings']));changed['bindings'][key]['local'][0][0]=float('nan')
    out=a.out/'nonfinite_refused';out.mkdir()
    try:exec(code,dict(signature=lambda:changed,p1root=authority,out=out,json=json,write=write,sha=contracts.sha))
    except ValueError:cases.append(dict(name='nonfinite_refused',expected_refusal=True,strict_json=True))
    else:raise AssertionError('Nonfinite native value accepted')
    protected=('capture_chunk.py','run_chunk.py','prepare_chunks.py')
    assert all((OWN/name).read_bytes()==(OWN.parent/'actor_chunks_r44'/name).read_bytes() for name in protected)
    report=dict(schema='lord_r45_signature_regression/1',status='PASS_OFFLINE_ONLY',old_actual_source_false_red=True,actual_shape_key_tuple_rows=tuple_rows,cases=cases,expected_signature=dict(path=str(a.expected_signature.resolve()),sha256=EXPECTED_SHA),protected_files_byte_identical=list(protected),source_hashes={str(path.resolve()):contracts.sha(path) for path in [signature_path,staged/'stage2.py']+[OWN/n for n in ('build_chunk.py','contracts.py','aggregate.py','test_signature_comparison.py')]+[OWN/n for n in protected]},limitations='Production emitter/container and generated comparison only, using stored expected hashes and explicit native storage stand-ins. No native candidate/frame0 signature, physical sampling, resource pass, cloth, preview or acceptance is established.')
    write(a.out/'REGRESSION.json',report);print(json.dumps(dict(status=report['status'],cases=len(cases),tuple_rows=tuple_rows)))

if __name__=='__main__':main()
