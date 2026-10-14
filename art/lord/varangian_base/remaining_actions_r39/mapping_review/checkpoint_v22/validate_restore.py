"""Verify checkpoint and exact historic byte restoration; never launch native tools.

Supply the original checkout and bundled Python bindings for exact recovery.
A different binding changes producer bytes and requires a new reviewed freeze.
Writes, when requested, go only into a new explicit output directory.
"""
from pathlib import Path
import argparse,ast,hashlib,json,re

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--python',type=Path,required=True);ap.add_argument('--out',type=Path);args=ap.parse_args()
    own=Path(__file__).resolve().parent;manifest=json.loads((own/'MANIFEST.json').read_text(encoding='utf-8'));bindings={}
    for path,name in ((args.repo,'REPO'),(args.python,'PYTHON')):
        forward=path.as_posix();windows=forward.replace('/','\\')
        bindings.update({'${'+name+'_FWD}':forward,'${'+name+'_WIN}':windows,'${'+name+'_JSON}':windows.replace('\\','\\\\')})
    results=[]
    for row in manifest['files']:
        path=own/row['path'];raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['checkpoint_sha256'],('Checkpoint bytes changed',row['path'])
        text=raw.decode('utf-8')
        if path.suffix=='.py':ast.parse(text)
        elif path.suffix=='.json':json.loads(text)
        for marker,value in bindings.items():text=text.replace(marker,value)
        assert not re.search(r'\$\{(?:REPO|PYTHON)_(?:FWD|WIN|JSON)\}',text),'Unbound marker remains'
        if row['original_newline']=='CRLF':text=text.replace('\n','\r\n')
        recovered=(b'\xef\xbb\xbf' if row['original_utf8_bom'] else b'')+text.encode('utf-8')
        assert hashlib.sha256(recovered).hexdigest()==row['original_sha256'],('Rebound source differs from historic bytes; original bindings required for exact restore. A different checkout needs a fresh reviewed freeze.',row['path'])
        results.append((row['path'],recovered))
    assert len(results)==manifest['file_count']
    if args.out is not None:
        assert not args.out.exists(),'Use a new output directory; never overwrite a native source or active recipe'
        args.out.mkdir(parents=True,exist_ok=False)
        for relative,raw in results:
            target=args.out/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    print(json.dumps(dict(status='PASS exact checkpoint hashes and historic original byte reconstruction',files=len(results),writes=0 if args.out is None else len(results),native_launches=0,native_actor_exists=manifest['actual_state']['native_corrected_actor_saved'])))
if __name__=='__main__':main()
