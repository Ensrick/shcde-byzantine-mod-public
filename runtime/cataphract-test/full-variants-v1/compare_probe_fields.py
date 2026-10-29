"""Verify saved native packets and compare decoded values; never changes render data."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib
import numpy as np
R=Path(__file__).resolve().parents[3];W=R/'_work/cataphract-full-variants-20261028/ram_investigation_20261029'
DT=np.dtype([('fields','<f2',(5,)),('depth','<u2')])
def read(p):return json.loads(p.read_text(encoding='utf8'))
def layer(directory,row):
    path=Path(directory)/row['file'];raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'] and len(raw)==row['bytes']
    magic,w,h,x,y,scale,flags=struct.unpack('<4s6H',raw[:16]);assert magic==b'CLY1' and scale==2 and flags==0
    data=np.frombuffer(zlib.decompress(raw[16:],-15),dtype=DT).reshape(h,w)
    return x,y,w,h,data
def main():
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--left',required=True);p.add_argument('--right',required=True);a=p.parse_args();assert a.attempt.isdigit()
    root=W/('cache_ab_'+a.attempt);left=read(root/a.left/'receipt.json');right=read(root/a.right/'receipt.json');out=root/'decoded_comparison.json';assert not out.exists()
    first={v['file']:v for v in left['packets']};second={v['file']:v for v in right['packets']};assert first.keys()==second.keys()
    rows=[];rgb_total=team_total=depth_changed=alpha_changed=opaque_pixels=0;rgb_count=0
    for key in first:
        a0=layer(left['packet_directory'],first[key]);b0=layer(right['packet_directory'],second[key]);x0=min(a0[0],b0[0]);y0=min(a0[1],b0[1]);x1=max(a0[0]+a0[2],b0[0]+b0[2]);y1=max(a0[1]+a0[3],b0[1]+b0[3])
        arrays=[];depths=[]
        for x,y,w,h,data in [a0,b0]:
            values=np.zeros((y1-y0,x1-x0,5),np.float32);values[y-y0:y-y0+h,x-x0:x-x0+w]=data['fields'].astype(np.float32);arrays.append(values)
            z=np.full(values.shape[:2],65535,np.uint16);z[y-y0:y-y0+h,x-x0:x-x0+w]=data['depth'];depths.append(z)
        one,two=arrays;opaque=(one[:,:,3]>.99)&(two[:,:,3]>.99);n=int(opaque.sum());delta=np.abs(one-two);changes=int(np.count_nonzero(depths[0][opaque]!=depths[1][opaque]));alpha=int(np.count_nonzero(one[:,:,3]!=two[:,:,3]))
        rgb=float(delta[:,:,:3][opaque].sum());team=float(delta[:,:,4][opaque].sum());rgb_total+=rgb;team_total+=team;rgb_count+=n*3;opaque_pixels+=n;depth_changed+=changes;alpha_changed+=alpha
        rows.append({'packet':key,'identical_hash':first[key]['sha256']==second[key]['sha256'],'opaque_pixels':n,'opaque_rgb_mean_linear':rgb/(3*n) if n else 0,'opaque_team_mean':team/n if n else 0,'changed_opaque_depth_pixels':changes,'changed_alpha_pixels':alpha,'origin_and_extent_equal':a0[:4]==b0[:4]})
    result={'status':'DECODED_NATIVE_PACKET_COMPARISON_NOT_PRODUCTION_ACCEPTANCE','pairs':len(rows),'verified_packet_files':len(rows)*2,'identical_packet_hashes':sum(v['identical_hash'] for v in rows),'opaque_rgb_mean_linear':rgb_total/rgb_count if rgb_count else None,'opaque_team_mean':team_total/opaque_pixels if opaque_pixels else None,'changed_opaque_depth_pixels':depth_changed,'changed_alpha_pixels':alpha_changed,'worst_rgb_packets':sorted(rows,key=lambda v:v['opaque_rgb_mean_linear'],reverse=True)[:12],'limits':'Independent render processes can vary; this finite comparison alone does not isolate cache effects, establish full composited pixels or authorize a changed production recipe.','rows':rows}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({key:result[key] for key in ['pairs','identical_packet_hashes','opaque_rgb_mean_linear','opaque_team_mean','changed_opaque_depth_pixels','changed_alpha_pixels']},indent=2))
if __name__=='__main__':main()
