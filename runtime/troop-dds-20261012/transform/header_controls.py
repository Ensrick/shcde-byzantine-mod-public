"""Read-only actual983-header regression; does not approve conversion quality."""
import argparse, ast, hashlib, importlib.util, json, pathlib, struct, sys, textwrap
sys.dont_write_bytecode=True
BASELINE_SHA='43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
MAP_SHA='e9482581562ffcdba6cdcec94621ea5df86809f99f272f52a96a920d5246d9f0'
ORIGINAL_SHA='8a77502c1de2dbd8b3995214b82a527070e7c6399f6a15d110f0daa06200b19a'

def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

def capture(path):
    path=path.resolve();first=path.stat();data=path.read_bytes();last=path.stat()
    if (first.st_size,first.st_mtime_ns)!=(last.st_size,last.st_mtime_ns):raise RuntimeError('Input changed during snapshot: '+str(path))
    return {'path':str(path),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'mtimeNs':last.st_mtime_ns},data

def require_pin(record,expected):
    if record['sha256']!=expected:raise RuntimeError('Declared source/input pin differs: '+record['path'])

def require_unchanged(initial,final):
    if initial!=final:raise RuntimeError('Source/input changed during controls: '+initial['path'])

RUNNER_PATH=pathlib.Path(__file__).resolve()
VALIDATOR_PATH=RUNNER_PATH.with_name('asset_gate.py')
# These snapshots precede any execution/import of the production validator.
RUNNER_INITIAL,RUNNER_BYTES=capture(RUNNER_PATH)
VALIDATOR_INITIAL,VALIDATOR_BYTES=capture(VALIDATOR_PATH)

def load_validator(path,record,source):
    require_unchanged(record,capture(path)[0])
    spec=importlib.util.spec_from_file_location('_troop_dds_exact_header_validator',path)
    module=importlib.util.module_from_spec(spec)
    exec(compile(source,str(path),'exec'),module.__dict__)
    assert pathlib.Path(module.__file__).resolve()==path.resolve()
    return module

def provenance_controls(out):
    results=[]
    for name,record in (('staleRunnerPin',RUNNER_INITIAL),('staleValidatorPin',VALIDATOR_INITIAL)):
        try:require_pin(record,'0'*64)
        except RuntimeError:results.append({'mutation':name,'rejected':True})
        else:raise AssertionError('Stale source pin accepted')
    for name,data in (('midRunRunnerSource',RUNNER_BYTES),('midRunValidatorSource',VALIDATOR_BYTES)):
        path=out/(name+'.py');path.write_bytes(data);initial,original=capture(path)
        if name=='midRunValidatorSource':load_validator(path,initial,original)
        path.write_bytes(original+b'\n# private source-mutation refusal control\n')
        try:require_unchanged(initial,capture(path)[0])
        except RuntimeError:results.append({'mutation':name,'rejected':True,'privateCopyOnly':True})
        else:raise AssertionError('Mid-run source change accepted')
    return results

def main():
    if not __debug__:raise RuntimeError('Optimized Python is forbidden for controls')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('before','mapping','baseline','design','out'):p.add_argument('--'+name,required=True,type=pathlib.Path)
    for name in ('runner-sha','validator-sha'):p.add_argument('--'+name,required=True)
    args=p.parse_args();before=args.before.resolve();mapping=args.mapping.resolve();baseline=args.baseline.resolve();out=args.out.resolve()
    assert pathlib.Path(sys.argv[0]).resolve()==RUNNER_PATH,'Only the declared exact runner path may execute'
    require_pin(RUNNER_INITIAL,args.runner_sha.lower());require_pin(VALIDATOR_INITIAL,args.validator_sha.lower())
    allowed=baseline.parent/'transform'
    assert out.is_relative_to(allowed) and out!=allowed and not out.exists(),'Fresh isolated transform output required'
    dependencies={name:pathlib.Path(module.__file__).resolve() for name,module in tuple(sys.modules.items())
                  if getattr(module,'__file__',None) and name.split('.')[0] in
                  ('argparse','ast','hashlib','importlib','json','pathlib','struct','textwrap','_hashlib','_json','_struct')}
    dependencies['pythonExecutable']=pathlib.Path(sys.executable).resolve()
    python_dll=pathlib.Path(sys.executable).with_name('python313.dll')
    if python_dll.is_file():dependencies['pythonRuntimeDll']=python_dll
    inputs={'runner':RUNNER_PATH,'validator':VALIDATOR_PATH,'frozenOriginal':before,'incompleteMapping':mapping,
            'baselineIndex':baseline/'index.json','assetCensus':args.design.resolve()/'ASSET_CENSUS.json',
            'registryAudit':args.design.resolve()/'MANIFEST_REGISTRY_AUDIT.json'}
    inputs.update({'dependency:'+name:path for name,path in dependencies.items()})
    snapshots={};bytes_before={}
    for name,path in inputs.items():snapshots[name],bytes_before[name]=capture(path)
    require_unchanged(RUNNER_INITIAL,snapshots['runner']);require_unchanged(VALIDATOR_INITIAL,snapshots['validator'])
    require_pin(snapshots['frozenOriginal'],ORIGINAL_SHA);require_pin(snapshots['incompleteMapping'],MAP_SHA);require_pin(snapshots['baselineIndex'],BASELINE_SHA)
    asset_gate=load_validator(VALIDATOR_PATH,VALIDATOR_INITIAL,VALIDATOR_BYTES)
    for name,key in (('ASSET_CENSUS.json','assetCensus'),('MANIFEST_REGISTRY_AUDIT.json','registryAudit')):require_pin(snapshots[key],asset_gate.DESIGN_HASHES[name])
    # Match the original read_text universal-newline extraction while binding
    # and executing only the exact captured source bytes; no file is rewritten.
    source=bytes_before['frozenOriginal'].decode('utf-8').replace('\r\n','\n')
    start=source.index("        with file.open('rb') as stream:header=stream.read(148)\n")
    end=source.index("        if row['role']!='mask':",start)
    original_code=textwrap.dedent(source[start:end])
    assert 'words[6]==0' in original_code
    code=compile(original_code,str(before),'exec')
    caller=next(n for n in ast.parse(VALIDATOR_BYTES.decode('utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='validate')
    assert sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='validate_dds_header' for n in ast.walk(caller))==1,'Production gate must call tested validator'
    plan=json.loads(bytes_before['incompleteMapping'].decode('utf-8-sig'));assert plan['schema']=='troop_dds_conversion/1' and plan['complete'] is False and len(plan['files'])==983
    records=[];red=green=0;formats={71:('BC1_UNORM',8),77:('BC3_UNORM',16),98:('BC7_UNORM',16)}
    for row in plan['files']:
        file=asset_gate.within(mapping.parent/'art',row['target']);stat=file.stat()
        with file.open('rb') as stream:header=stream.read(148)
        words=struct.unpack('<37I',header);assert words[6]==1,'Control requires actual official-writer depth1'
        try:exec(code,{'struct':struct,'formats':formats,'file':file,'row':row})
        except AssertionError:red+=1
        else:raise AssertionError('Frozen depth0-only baseline unexpectedly accepted actual header')
        assert asset_gate.validate_dds_header(header,row,stat.st_size)==(row['format'],row['payloadBytes']);green+=1
        zero=bytearray(header);struct.pack_into('<I',zero,24,0)
        assert asset_gate.validate_dds_header(zero,row,stat.st_size)==(row['format'],row['payloadBytes'])
        records.append({'target':row['target'],'mappedDDS_SHA256':row['newSHA256'],'headerSHA256':hashlib.sha256(header).hexdigest(),
                        'bytes':stat.st_size,'mtimeNs':stat.st_mtime_ns,'depth':words[6]})
    negatives=[];row=plan['files'][0];file=asset_gate.within(mapping.parent/'art',row['target'])
    with file.open('rb') as stream:header=stream.read(148)
    for name,word,value in [('depth2',6,2),('DDSD_DEPTH',2,struct.unpack_from('<I',header,8)[0]|0x800000),
                            ('DDSCAPS2_VOLUME',28,0x200000),('resourceDimension4',33,4)]:
        mutant=bytearray(header);struct.pack_into('<I',mutant,word*4,value)
        try:asset_gate.validate_dds_header(mutant,row,file.stat().st_size)
        except AssertionError:negatives.append({'mutation':name,'rejected':True})
        else:raise AssertionError('Validator accepted '+name)
    try:asset_gate.validate(mapping,baseline,args.design.resolve())
    except AssertionError:incomplete_rejected=True
    else:raise AssertionError('Actual asset gate accepted incomplete failed production map')
    for record in records:
        file=asset_gate.within(mapping.parent/'art',record['target']);stat=file.stat()
        with file.open('rb') as stream:header=stream.read(148)
        assert stat.st_size==record['bytes'] and stat.st_mtime_ns==record['mtimeNs'] and hashlib.sha256(header).hexdigest()==record['headerSHA256'],'Actual candidate header changed'
    assert red==green==983
    out.mkdir(parents=True)
    provenance_negatives=provenance_controls(out)
    final_snapshots={name:capture(path)[0] for name,path in inputs.items()}
    for name,initial in snapshots.items():require_unchanged(initial,final_snapshots[name])
    result={'schema':'troop_dds_header_depth_controls/1','result':'PASS','scope':'Header regression only; full conversion remains incomplete/failed',
            'originalSourceSHA256':ORIGINAL_SHA,'originalStatementsSHA256':hashlib.sha256(original_code.encode()).hexdigest(),
            'validatorSHA256':snapshots['validator']['sha256'],'controlSourceSHA256':snapshots['runner']['sha256'],
            'declaredRunnerPath':str(RUNNER_PATH),'declaredValidatorPath':str(VALIDATOR_PATH),
            'sourceAndInputSnapshotsBefore':snapshots,'sourceAndInputSnapshotsAfter':final_snapshots,
            'capturedValidatorBytesExecuted':True,'sourceAndInputsUnchanged':True,'provenanceNegativeControls':provenance_negatives,
            'baselineIndexSHA256':BASELINE_SHA,'incompleteMappingSHA256':MAP_SHA,'actualOfficialDepth1Headers':983,
            'originalRED':red,'correctedGREEN':green,'depth0PositiveControls':983,'negativeControls':negatives,
            'productionGateCallsTestedValidator':True,'incompleteFailedMapRejected':incomplete_rejected,
            'headerNormalization':False,'candidateHeaderBindingsUnchanged':True,'fullDDSPayloadHashesRecomputed':False,
            'records':records,'releaseApproved':False,'installed':False,'liveAcceptance':'PENDING'}
    write(out/'receipt.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2));print('receiptSHA256',asset_gate.sha(out/'receipt.json'))

if __name__=='__main__':main()
