"""Actual G45 signature regression and controlled resume-output negatives.

This does not launch Blender or certify native geometry/OS ownership.
"""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json

OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review')
DURABLE=WORK/'native_overhead_preview_v20_popen_r1/output'

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    out=WORK/'resume_regression_v21';out.mkdir(exist_ok=False)
    source=OWN.parents[1]/'skirt_restore_r29/model_signature.py'
    # Extract the existing exact digest function without importing bpy.
    node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='digest')
    scope={'json':json,'hashlib':hashlib};exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'),scope)
    digest=scope['digest'];stored=read(DURABLE/'ORIGINAL_STATIC_SIGNATURE.json');live=copy.deepcopy(stored)
    names=[]
    for name,mesh in live['meshes'].items():
        if mesh['shape_keys'] is not None:
            mesh['shape_keys']=[tuple(v) for v in mesh['shape_keys']];names.append(name)
    assert names and live!=stored and digest(live)==digest(stored)
    negatives=[]
    for category,key in (('meshes','co'),('materials',None)):
        changed=copy.deepcopy(live);name=next(iter(changed[category]))
        if key:changed[category][name][key]='actual-source-geometry-negative'
        else:changed[category][name]='actual-source-material-negative'
        assert digest(changed)!=digest(stored);negatives.append(category+' mutation refused')
    builder=(OWN/'resume_overhead_preview_v21.py').read_text()
    assert "require(digest(before)==digest(original_static)," in builder
    ast.parse(builder);ast.parse((OWN/'dispatch_overhead_resume_v21_popen.py').read_text())
    spec=importlib.util.spec_from_file_location('v21_resume_dispatch_test',OWN/'dispatch_overhead_resume_v21_popen.py')
    dispatch=importlib.util.module_from_spec(spec);spec.loader.exec_module(dispatch)
    fixture=out/'controlled_fixture';fixture.mkdir()
    # Small predicate fixtures; these are explicitly not actual native outputs.
    candidate=fixture/'fixture_not_native.blend';candidate.write_bytes(b'CONTROLLED PREDICATE FIXTURE ONLY')
    surfaces=fixture/'fixture_not_native.npz';surfaces.write_bytes(b'CONTROLLED PREDICATE FIXTURE ONLY')
    provenance=fixture/'provenance.json';write(provenance,{'status':'CONTROLLED FIXTURE ONLY'})
    matrices=fixture/'matrices.json'
    phase_rows=[dict(frame=240+i,source_phase=i*.5) for i in range(181)]
    write(matrices,dict(source_sha256=dispatch.SOURCE_SHA,plan_sha256='fixture-plan',rows=phase_rows))
    prekey=fixture/'prekey.json'
    prekey_value=dict(source_sha256=dispatch.SOURCE_SHA,plan_sha256='fixture-plan',samples=181,rows=phase_rows,
        actual_surfaces=str(surfaces),actual_surfaces_sha256=sha(surfaces),source_provenance=str(provenance),
        source_provenance_sha256=sha(provenance),actual_matrices_sha256=sha(matrices),violations=[])
    write(prekey,prekey_value)
    reference=fixture/'PREKEY_REFERENCE.json'
    reference_value=dict(prekey=str(prekey),prekey_sha256=sha(prekey),matrices=str(matrices),matrices_sha256=sha(matrices),
        surfaces=str(surfaces),surfaces_sha256=sha(surfaces),status='CONTROLLED FIXTURE ONLY')
    write(reference,reference_value)
    keyed=fixture/'KEYED_ACTUAL_READBACK.json'
    keyed_value=dict(source_sha256=dispatch.SOURCE_SHA,status='UNACCEPTED CONTROLLED FIXTURE ONLY',
        rows=[dict(**v,keyed_actual_geometry_identity='controlled fixture') for v in phase_rows],matrices=phase_rows,quality_RED=[])
    write(keyed,keyed_value)
    result=fixture/'RESULT.json'
    result_value=dict(durable_prekey_reference=str(reference),durable_prekey_reference_sha256=sha(reference),prekey_samples=181,keyed_samples=181,
        status='UNACCEPTED CONTROLLED FIXTURE ONLY',candidate=str(candidate),candidate_sha256=sha(candidate),keyed_readback=str(keyed),
        keyed_readback_sha256=sha(keyed),quality_RED=[])
    write(result,result_value);assert dispatch.validate_output(fixture,0).startswith('COMPLETE181')
    output_cases=[]
    def expect_refusal(name,change,exit_code=0):
        write(keyed,keyed_value);write(result,result_value);write(reference,reference_value)
        change()
        try:dispatch.validate_output(fixture,exit_code)
        except (RuntimeError,KeyError):output_cases.append(name)
        else:raise AssertionError('Negative accepted '+name)
    expect_refusal('nonzero child exit',lambda:None,1)
    expect_refusal('partial keyed181 domain',lambda:write(result,dict(result_value,keyed_samples=180)))
    def missing_identity():
        write(keyed,dict(keyed_value,rows=phase_rows));write(result,dict(result_value,keyed_readback_sha256=sha(keyed)))
    expect_refusal('missing keyed geometry identity',missing_identity)
    expect_refusal('changed durable prekey hash',lambda:write(reference,dict(read(reference),prekey_sha256='0'*64)))
    expect_refusal('accepted label forbidden',lambda:write(result,dict(result_value,status='ACCEPTED')))
    expect_refusal('hard hand/body contact',lambda:write(result,dict(result_value,quality_RED=[dict(kind='unclassified_arm_body_contact',object='Lord_R30_Original_Closed_Hands/torso')])))
    receipt=dict(status='PASS controlled regression only; no native geometry or ownership certification',
        actual_G45_static_snapshot=str(DURABLE/'ORIGINAL_STATIC_SIGNATURE.json'),snapshot_sha256=sha(DURABLE/'ORIGINAL_STATIC_SIGNATURE.json'),
        actual_shape_key_meshes=names,old_python_equality=False,existing_canonical_digest_equal=True,real_signature_negative_cases=negatives,
        resume_output_negative_cases=output_cases,builder_sha256=sha(OWN/'resume_overhead_preview_v21.py'),dispatcher_sha256=sha(OWN/'dispatch_overhead_resume_v21_popen.py'))
    write(out/'RESULT.json',receipt);print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
