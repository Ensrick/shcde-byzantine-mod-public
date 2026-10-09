"""Verify frozen R20 export and exact protected thrust pixels, masks and pivots."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
from functools import lru_cache
@lru_cache(maxsize=12)
def pixels(p):return np.asarray(Image.open(p).convert('RGBA'))
def table(path):
 m=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
 return {int(x['slot']):x for x in csv.DictReader((path/'frames.tsv').open(encoding='utf-8'),delimiter='\t')},m
def crop(path,row,manifest,mask=False):
 p=manifest['pages'][int(row['page'])];img=pixels(path/p['mask' if mask else 'name'])
 x,y,w,h=(int(row[k]) for k in ('x','y','w','h'));top=len(img)-y-h
 return img[top:top+h,x:x+w]
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--previous-raw',required=True,type=Path);parser.add_argument('--previous-atlas',required=True,type=Path)
 args=parser.parse_args();f=json.loads((HERE/'FINAL.json').read_text());old=json.loads(args.previous_raw.read_text());out=ROOT/'runtime/preview/out/icon_bearer_attacks/raw'
 for name,digest in f['inputs'].items():assert sha(ROOT/name)==digest,name
 checked_sources={}; pngs=0; different_pixels=0; differing_pngs=0; maximum_difference=0
 for block in ('thrust','cut'):
  path=out/block;m=json.loads((path/'frames.json').read_text());assert len(m['frames'])==512
  expected_sha=f['cut_scene_sha256'] if block=='cut' else old['thrust']['source']['sha256']
  for i,x in enumerate(m['frames']):
   phase,facing=divmod(i,8);assert (x['phase'],x['facing'])==(phase,facing)
   assert x['source']['sha256']==expected_sha
   source_path=x['source']['source']
   if source_path not in checked_sources:checked_sources[source_path]=sha(ROOT/source_path)
   assert checked_sources[source_path]==expected_sha
   for field in ('image','raw_mask','shadow'):assert (path/x[field]).is_file()
   if block=='thrust':
    for field in ('image','raw_mask'):
     name=x[field]; a=pixels(path/name); b=pixels(ROOT/old['thrust']['backup']/name)
     n=int(np.any(a!=b,axis=2).sum()); err=int(np.abs(a.astype(int)-b.astype(int)).max())
     if n: differing_pngs+=1; different_pixels+=n; maximum_difference=max(maximum_difference,err)
     pngs+=1
 # R20 source rerender has precisely9 one-level beauty-pixel rounding differences;
 # preserve the approved finished/installed thrust rather than silently changing it.
 assert different_pixels==9 and differing_pngs==9 and maximum_difference==1
 atlas=ROOT/'runtime/preview/out/identity_units/IconBearerAttacks/body_bedouin_healer'
 oldrows,oldmanifest=table(args.previous_atlas);rows,manifest=table(atlas)
 for i in range(512):
  for key in ('w','h','pivot_x','pivot_y','ppu'):assert float(oldrows[i][key])==float(rows[i][key]),(i,key)
  for mask in (False,True):assert np.array_equal(crop(atlas,rows[i],manifest,mask),crop(args.previous_atlas,oldrows[i],oldmanifest,mask)),(i,mask)
 report={'state':'PASS_RENDER_AND_THRUST_PRESERVATION','final_commit':'1cb4229fbd743903876fe23f42886b49afa9831d','frozen_inputs_unchanged':True,'rendered_blocks':{'cut':512,'thrust':512},'cut_source_sha256':f['cut_scene_sha256'],'thrust_decoded_raw_pngs_checked':pngs,'fresh_thrust_rounding_differences':{'pngs':differing_pngs,'pixels':different_pixels,'max_channel_difference':maximum_difference},'previous_atlas_manifest_sha256':sha(args.previous_atlas/'manifest.json'),'thrust_installed_atlas_crops_and_masks_identical':512,'thrust_pivots_dimensions_ppu_identical':True,'atlas_manifest_sha256':sha(atlas/'manifest.json'),'raw_manifests_sha256':{b:sha(out/b/'frames.json') for b in ('thrust','cut')},'source_scene_modified':False,'physics_rebaked':False,'installed':False,'live_acceptance':'pending'}
 (HERE/'RENDER_CHECKS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print('PASS:1024 rendered tuples,1024 thrust PNGs checked,9 one-level raw-rounding differences preserved from existing finished bank,512 installed thrust crops/masks/pivots; all frozen source inputs unchanged')
if __name__=='__main__':main()
