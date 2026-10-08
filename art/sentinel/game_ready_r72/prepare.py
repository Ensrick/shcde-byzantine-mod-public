"""Reuse immutable R70 overhead/guards and the author-approved R71 horizontal.

Pixels are referenced unchanged by absolute path; manifests receive new private slots.
Source scenes and original exports are never modified.
"""
import argparse, hashlib, json, os, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent; UNIT=HERE.parent
OLD=Path('D:/CodexArtReviews/sentinel_game_ready_r70')
NEW=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def reuse(source,dest,first):
    dest.mkdir(parents=True,exist_ok=True)
    for p in source.glob('*.json'):shutil.copy2(p,dest/p.name)
    manifest=dest/'frames.json';data=read(manifest)
    for r in data['frames']:
        r['slot']=f"body_archer-{first+(r['phase']-1)*8+r['facing']}"
        for field in ('image','mask','shadow','raw_mask'):
            if field in r:r[field]=str(source/r[field])
    write(manifest,data)
    assert all(Path(r[field]).exists() for r in data['frames']
               for field in ('image','mask') if field in r)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);args=ap.parse_args()
    contract=read(HERE/'playback_contract.json');records=[]
    for bank in range(1,8):
        for action,spec in contract['actions'].items():
            if action=='sweep' and bank!=1:continue
            source=(NEW if action=='sweep' else OLD)/f'pattern_{bank}'
            for kind in ('raw','finished'):
                src=source/kind/action;dst=args.root/f'pattern_{bank}'/kind/action
                reuse(src,dst,spec['first'])
                records.append({'pattern':bank,'action':action,'kind':kind,'source_manifest_sha256':sha(src/'frames.json'),
                    'new_manifest_sha256':sha(dst/'frames.json'),'pixels_identical':True})
    write(args.root/'reuse_receipt.json',{'reused':records,'source_scenes_modified':False})
    print('Reused approved native pixels:',len(records),'manifests')
if __name__=='__main__':main()
