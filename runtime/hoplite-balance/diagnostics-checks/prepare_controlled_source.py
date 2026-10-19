"""Capture one explicit native-build guard-call boundary; does not build or run."""
import argparse,hashlib,json
from pathlib import Path

def binding(path,raw):
    return {'path':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True,help='Fresh owned directory')
    args=parser.parse_args();out=args.out.absolute()
    if out.exists():raise ValueError('Fresh output required; preserve existing evidence')
    source=Path(__file__).resolve().parent.parent/'src/HopliteBalancePlugin.cs'
    raw=source.read_bytes()
    old=b'                VerifyBuild();';new=b'                DiagnosticBoundary.VerifyBuild();'
    if raw.count(old)!=1:raise ValueError('Expected exactly one native-build guard call')
    adapted=raw.replace(old,new)
    if adapted.replace(new,old)!=raw:raise ValueError('Exact guard-call inverse failed')
    if source.read_bytes()!=raw:raise ValueError('Source changed during preparation')
    out.mkdir(parents=True);target=out/'controlled-plugin.cs';target.write_bytes(adapted)
    receipt={'schema':'p12_controlled_guard_call_source/1','source':binding(source,raw),
        'adapted':binding(target,adapted),'oneCallReplacement':True,'wholeInverse':True,
        'nativeOrGameOrBuildExecuted':False}
    (out/'CONTROLLED_SOURCE.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':main()
