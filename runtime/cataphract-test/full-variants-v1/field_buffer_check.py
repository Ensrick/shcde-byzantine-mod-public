"""Offline scalar-buffer equivalence using actual verified native packets.

Coverage fixtures are explicit; this is not a new native render or output approval.
The live exporter and its frozen recipe are never edited by this diagnostic.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,zlib
import numpy as np
R=Path(__file__).resolve().parents[3];W=R/'_work/cataphract-full-variants-20261028'
src=R/'art/cataphract/production/full_variants_20261028/layer_packet.py'
s=importlib.util.spec_from_file_location('native_packet',src);codec=importlib.util.module_from_spec(s);s.loader.exec_module(codec)
def sha(data):return hashlib.sha256(data).hexdigest()
def backing_bytes(values):
    roots={}
    for value in values:
        while isinstance(value.base,np.ndarray):value=value.base
        roots[id(value)]=value.nbytes
    return sum(roots.values())
def scalar4(value):
    full=np.zeros(value.shape+(4,),np.float32);full[:,:,0]=value;return full[:,:,0]
def normalize(rgba,aid,weight,field):
    alpha=rgba[:,:,3]
    depth=np.divide(aid,weight,out=np.full_like(alpha,np.inf),where=weight>0)
    eligible=np.divide(field,weight,out=np.zeros_like(alpha),where=weight>0)
    return depth,np.clip(eligible,0,1)*alpha
def main():
    p=argparse.ArgumentParser();p.add_argument('--bank',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    bank=Path(a.bank).resolve();out=Path(a.out).resolve();assert bank.is_relative_to(W) and out.is_relative_to(W) and not out.exists()
    rows=[]
    for key in ['core_scale_steel','horse_Black','shield_10']:
        for slot in [0,8,99*8]:
            with (bank/(key+'.idx.partial')).open('rb') as table:table.seek(slot*44);row=table.read(44)
            assert len(row)==44;offset,length=struct.unpack('<qI',row[:12])
            with (bank/(key+'.bin.partial')).open('rb') as data:data.seek(offset);packet=data.read(length)
            assert hashlib.sha256(packet).digest()==row[12:]
            magic,w,h,x,y,scale,flags=struct.unpack('<4s6H',packet[:16]);assert magic==b'CLY1' and scale==2 and flags==0
            dtype=np.dtype([('fields','<f2',(5,)),('depth','<u2')]);pixels=np.frombuffer(zlib.decompress(packet[16:],-15),dtype=dtype).reshape(h,w)
            rgba=pixels['fields'][:,:,:4].astype(np.float32);team=pixels['fields'][:,:,4].astype(np.float32);alpha=rgba[:,:,3];covered=alpha>0
            depth=np.where(covered,pixels['depth'].astype(np.float32)/1000,0)
            eligible=np.divide(team,alpha,out=np.zeros_like(alpha),where=covered)
            for fixture in ['one','half','quarter','varied']:
                weights=np.ones((h,w),np.float32) if fixture=='one' else np.full((h,w),.5 if fixture=='half' else .25,np.float32)
                if fixture=='varied':weights[:,::2]=1
                weights[~covered]=0
                rawz=scalar4(depth);aid=scalar4(depth*weights);weight=scalar4(weights);field=scalar4(eligible*weights)
                before=backing_bytes([rgba,rawz,aid,weight,field]);oldz,oldt=normalize(rgba,aid,weight,field)
                lean_aid=aid.copy();lean_weight=weight.copy();lean_field=field.copy()
                after=backing_bytes([rgba,lean_aid,lean_weight,lean_field]);newz,newt=normalize(rgba,lean_aid,lean_weight,lean_field)
                assert np.array_equal(oldz,newz) and np.array_equal(oldt,newt)
                old=codec.encode(rgba,oldz,oldt,(x,y))[0];new=codec.encode(rgba,newz,newt,(x,y))[0];assert old==new
                assert before==w*h*80 and after==w*h*28
                rows.append({'part':key,'slot':slot,'coverage_fixture':fixture,'actual_input_packet_sha256':sha(packet),'equal_normalized_fields_and_encoded_packet':True,'old_retained_buffer_bytes':before,'lean_retained_buffer_bytes':after,'retained_buffer_reduction':1-after/before})
    result={'status':'OFFLINE_BUFFER_REPRESENTATION_CONTROLS_PASS_NOT_APPLIED_TO_LIVE_EXPORT','controls':len(rows),'result':'Exact normalized scalar fields and encoded packet equality;65% smaller retained decoded-pass buffers, not65% lower total process RAM.','coverage':'Nine actual checksum-verified native packets, four explicit coverage fixtures each. Does not test fresh PBR renders, native raw-AOV coverage or pass removal.','source_codec_sha256':sha(src.read_bytes()),'audited_capture_sha256':sha((src.parent/'tiled_capture.py').read_bytes()),'rows':rows}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(result['result']);print('PASS',len(rows),'finite offline controls; frozen/live exporter unchanged')
if __name__=='__main__':main()
