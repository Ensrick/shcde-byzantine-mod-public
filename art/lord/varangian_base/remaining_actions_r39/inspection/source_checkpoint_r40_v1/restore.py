"""Verify or restore exact frozen local bytes using external path bindings.

This script never launches anything, changes an existing target, or alters a
snapshot. Binding values are local configuration and must remain untracked.
"""
import argparse
import hashlib
import json
from pathlib import Path

OWN=Path(__file__).resolve().parent


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--bindings',type=Path,required=True)
    p.add_argument('--verify-only',action='store_true');p.add_argument('--out',type=Path)
    args=p.parse_args();manifest=json.loads((OWN/'MANIFEST.json').read_text());bindings=json.loads(args.bindings.read_text())
    assert all(key in bindings and isinstance(bindings[key],str) and '\n' not in bindings[key] and '\r' not in bindings[key]
               and '__R39_BIND_' not in bindings[key] for key in manifest['binding_markers']), 'Complete trusted external bindings required'
    if not args.verify_only:assert args.out is not None and not args.out.exists(), 'Fresh output target required'
    restored=[]
    for row in manifest['files']:
        source=(OWN/row['path']).resolve();assert source.is_relative_to(OWN.resolve())
        data=source.read_bytes();assert sha(data)==row['sanitized_sha256'], ('Sanitized snapshot changed',row['path'])
        text=data.decode('utf-8')
        for marker in row['bindings']:text=text.replace(marker,bindings[marker])
        lines=text.split('\n')
        for index in row['original_crlf_line_indices']:lines[index]+='\r'
        exact='\n'.join(lines).encode('utf-8')
        assert len(exact)==row['original_bytes'] and sha(exact)==row['original_sha256'], ('Original restore hash differs',row['path'])
        restored.append((row,exact))
    if not args.verify_only:
        args.out.mkdir()
        for row,data in restored:
            target=(args.out/row['path']).resolve();assert target.is_relative_to(args.out.resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(data)
    print(json.dumps({'status':'PASS EXACT ORIGINAL BYTE RESTORE','files':len(restored),'writes':0 if args.verify_only else len(restored),'native_launches':0}))


if __name__=='__main__':main()
