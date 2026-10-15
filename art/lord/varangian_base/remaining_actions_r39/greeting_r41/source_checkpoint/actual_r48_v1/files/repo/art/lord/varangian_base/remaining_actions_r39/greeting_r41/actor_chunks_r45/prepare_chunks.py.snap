"""Bind six bounded native validations of the same immutable saved actor."""
from pathlib import Path
import argparse,json
from contracts import PLAN,sha,verify
OWN=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--base-freeze',type=Path,required=True);parser.add_argument('--root',type=Path,required=True);args=parser.parse_args()
    assert not args.root.exists();base=json.loads(args.base_freeze.read_text());verify(base['sha256'])
    assert base['source_sha256']=='dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
    p1=json.loads(Path(base['stage1_receipt']['path']).read_text());assert sha(p1['candidate']['path'])==p1['candidate']['sha256']=='03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
    dependencies=dict(base['sha256']);dependencies.update({str((OWN/name).resolve()):sha(OWN/name) for name in ('build_chunk.py','capture_chunk.py','contracts.py','run_chunk.py','prepare_chunks.py')})
    args.root.mkdir(parents=True);rows=[]
    for chunk in PLAN:
        name=f"chunk_{chunk['index']:02}";folder=args.root/name;folder.mkdir()
        spec={k:v for k,v in base.items() if k not in ('resume_manifest','retry_provenance')}
        spec.update(schema='lord_r44_native_chunk_freeze/1',sha256=dependencies,chunk=chunk,out=str(folder/'output'),resource_work=str(folder/'resource'),runner=str((OWN/'run_chunk.py').resolve()),runner_sha256=sha(OWN/'run_chunk.py'),scope='Fresh original physical/source/temporal guards for declared global owned phases plus preceding actual context; no model/key changes, failed witness reuse or whole-domain acceptance.')
        freeze=folder/'FREEZE.json';freeze.write_text(json.dumps(spec,indent=2)+'\n');rows.append(dict(chunk=chunk,freeze=dict(path=str(freeze.resolve()),sha256=sha(freeze)),out=spec['out'],resource_work=spec['resource_work']))
    plan=dict(schema='lord_r44_native_chunk_plan/1',source=p1['source'],candidate=p1['candidate'],stage1_receipt=base['stage1_receipt'],stage1_resource=base['stage1_resource'],chunks=rows,unique_owned_samples=565,actual_native_samples=570,failed_witness_reuse=0,authorities=dependencies)
    path=args.root/'PLAN.json';path.write_text(json.dumps(plan,indent=2)+'\n');verify(dependencies)
    print(json.dumps(dict(plan=str(path.resolve()),sha256=sha(path),chunks=rows),indent=2))
if __name__=='__main__':main()
