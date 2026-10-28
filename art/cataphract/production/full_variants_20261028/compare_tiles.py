"""Compare native tile packets to independent same-pose single-context renders."""
from pathlib import Path
import argparse,json,struct,zlib
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--input',required=True);a=p.parse_args();D=Path(a.input);rows=[]
dtype=np.dtype([('v','<f2',(5,)),('z','<u2')])
def read(path):
    data=path.read_bytes();magic,w,h,x,y,scale,flags=struct.unpack('<4s6H',data[:16]);assert magic==b'CLY1' and scale==2 and flags==0
    raw=np.frombuffer(zlib.decompress(data[16:],-15),dtype=dtype).reshape(h,w);v=np.zeros((768,768,5),np.float32);z=np.full((768,768),np.inf,np.float32)
    v[y:y+h,x:x+w]=raw['v'];z[y:y+h,x:x+w]=np.where(raw['z']==65535,np.inf,raw['z']*.001);return v,z
for face in range(8):
    for key in ['core_lamellar_fire_gilded','horse_White','shield_04','shield_17_yellow']:
        tile,tz=read(D/(key+f'_f{face}.cly'));single,sz=read(D/(key+f'_single_f{face}.cly'))
        active=single[:,:,3]>.05;opaque=(single[:,:,3]>.99)&(tile[:,:,3]>.99);delta=np.abs(tile-single)
        common=np.isfinite(tz)&np.isfinite(sz)&opaque
        rows.append({'case':key,'face':face,'opaque_RGB_mean_linear':float(delta[:,:,:3][opaque].mean()),'opaque_RGB_max_linear':float(delta[:,:,:3][opaque].max()),'alpha_max':float(delta[:,:,3].max()),'opaque_team_mean':float(delta[:,:,4][opaque].mean()),'depth_difference_m_p99':float(np.quantile(np.abs(tz[common]-sz[common]),.99))})
result={'status':'NUMERIC_TILE_COMPARISON_NOT_AUTHOR_OR_RUNTIME_ACCEPTANCE','rows':rows};(D/'tile_pixel_comparison.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'max_case_opaque_RGB_mean_linear':max(v['opaque_RGB_mean_linear'] for v in rows),'max_case_opaque_team_mean':max(v['opaque_team_mean'] for v in rows),'max_case_depth_p99_m':max(v['depth_difference_m_p99'] for v in rows)},indent=2))
