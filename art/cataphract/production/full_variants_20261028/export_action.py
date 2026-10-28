"""Closed, resumable native part-bank export for one unchanged approved action.

Partial files are owned generated data. A resume verifies every retained packet
and only discards uncheckpointed tail data. No editable scene is saved or moved.
"""
from pathlib import Path
import argparse,hashlib,json,os,struct,subprocess,sys,time
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path.insert(0,str(H))
from tiled_capture import TiledCapture,n
PYTHON='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as f:
        while value:=f.read(4*1024*1024):digest.update(value)
    return digest.hexdigest()
def write(path,value):
    temp=path.with_suffix(path.suffix+'.new');temp.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8');os.replace(temp,path)
class Writer:
    def __init__(self,root,key,slots):
        self.path=root/(key+'.bin.partial');self.index=root/(key+'.idx.partial');self.count=0;self.key=key
        assert self.path.resolve().is_relative_to(root.resolve()) and self.index.resolve().is_relative_to(root.resolve())
        self.data=self.path.open('r+b' if self.path.exists() else 'w+b');self.table=self.index.open('r+b' if self.index.exists() else 'w+b')
        end=0
        for i in range(slots):
            row=self.table.read(44);assert len(row)==44,('Retained index truncated',key,i)
            offset,length=struct.unpack('<qI',row[:12]);assert offset==end and 8<=length<=64*1024*1024
            value=self.data.read(length);assert len(value)==length and hashlib.sha256(value).digest()==row[12:],('Retained packet changed',key,i)
            end+=length
        # Only uncommitted generated tail packets may be truncated after a
        # verified checkpoint. Preserve their hashes/lengths in resume evidence.
        self.tail={'key':key,'retained_slots':slots,'discarded_data_bytes':self.path.stat().st_size-end,'discarded_index_bytes':self.index.stat().st_size-slots*44}
        if self.tail['discarded_data_bytes']:
            digest=hashlib.sha256()
            while value:=self.data.read(4*1024*1024):digest.update(value)
            self.tail['discarded_tail_sha256']=digest.hexdigest()
        self.data.seek(end);self.data.truncate();self.table.seek(slots*44);self.table.truncate();self.count=slots
    def add(self,slot,packet):
        assert slot==self.count and packet[:4] in [b'CLY1',b'CSH1']
        offset=self.data.tell();self.data.write(packet);self.table.write(struct.pack('<qI',offset,len(packet))+hashlib.sha256(packet).digest());self.count+=1
    def flush(self):self.data.flush();self.table.flush()
    def close(self):self.data.close();self.table.close()
    def finish(self,expected):
        assert self.count==expected;self.flush();self.close()
        final=self.path.with_name(self.key+'.bin');index=self.index.with_name(self.key+'.bin.idx');assert not final.exists() and not index.exists()
        with index.open('xb') as f:f.write(struct.pack('<4sI',b'CIX1',expected));f.write(self.index.read_bytes())
        self.path.rename(final);self.index.unlink()
        return {'key':self.key,'file':final.name,'bytes':final.stat().st_size,'sha256':sha(final),'index_bytes':index.stat().st_size,'index_sha256':sha(index),'slots':expected}
class Shadow:
    def __init__(self,directory):
        self.error=(directory/'shadow_worker.err').open('ab')
        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
        self.child=subprocess.Popen([PYTHON,'-X','utf8',str(H/'shadow_worker.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.error,env=env,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    def read(self,count):
        parts=[]
        while count:
            value=self.child.stdout.read(count)
            if not value:raise RuntimeError('Owned shadow child ended unexpectedly; log preserved')
            parts.append(value);count-=len(value)
        return b''.join(parts)
    def packet(self,capture,key,face):
        case=capture.cases[key];rot=np.array(Matrix.Rotation(np.deg2rad((3-face)*45),4,'Z'))[:3,:3]
        points=[];triangles=[];offset=0;cfg=capture.native_cfg
        for name in sorted(case['objects']):
            if 'Cataphract_Lance' in name or 'Blood' in name:continue
            q=capture.points[name]@rot.T;z=np.maximum(q[:,2]-cfg['ground_z'],0);shear=cfg['shadow']['shear']
            projected=np.column_stack([q[:,0]+shear[0]*z,q[:,1]+shear[1]*z,np.full(len(q),cfg['ground_z'])])
            points.append(capture.cam.to_px(projected)/2);triangles.append(capture.triangles[name]+offset);offset+=len(q)
        points=np.vstack(points);triangles=np.vstack(triangles).astype('<i4');w,h=cfg['canvas']['width'],cfg['canvas']['height']
        assert points[:,0].min()>1 and points[:,1].min()>1 and points[:,0].max()<w-1 and points[:,1].max()<h-1,('Shadow canvas',key,capture.phase,face)
        pipe=self.child.stdin;pipe.write(struct.pack('<4s4I',b'SHR1',w,h,len(points),len(triangles)));pipe.write(np.rint(points*32).astype('<i4').tobytes());pipe.write(triangles.tobytes());pipe.flush()
        length=struct.unpack('<I',self.read(4))[0];assert 8<=length<=8*1024*1024;return self.read(length)
    def close(self):
        if self.child.stdin:self.child.stdin.close()
        try:code=self.child.wait(timeout=10)
        except subprocess.TimeoutExpired:self.child.terminate();code=self.child.wait(timeout=10)
        self.error.close();assert code==0,('Owned shadow worker failed',code)

def main():
    p=argparse.ArgumentParser();p.add_argument('--action',required=True);p.add_argument('--out',required=True);p.add_argument('--producer',required=True);p.add_argument('--limit',type=int);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=Path(a.out).resolve();assert out.is_relative_to((R/'_work/cataphract-full-variants-20261028').resolve())
    item=next(v for v in n.read(H/'inputs.json')['actions'] if v['action']==a.action);O=out/a.action;O.mkdir(parents=True,exist_ok=True)
    assert not (O/'receipt.json').exists(),'Reuse the verified closed action; do not overwrite it'
    recipe={p.name:sha(p) for p in H.glob('*.py')};frozen={'producer_commit':a.producer,'recipe_sha256':recipe,'input_catalog_sha256':sha(H/'inputs.json'),'action':item}
    if (O/'recipe.json').exists():assert n.read(O/'recipe.json')==frozen,'Changed producer cannot resume old packets'
    else:write(O/'recipe.json',frozen)
    done=n.read(O/'progress.json')['phases_done'] if (O/'progress.json').exists() else 0
    extra={}
    shadow_cases={}
    for style in ['lamellar','scale']:
        for shape,shield in [('almond_kite','almond_kite/chevrons_white'),('sentinel_round',None),('long_kite','long_kite/chevrons_white')]:
            key='shadow_'+style+'_'+shape
            if shield:extra[key]=dict(style=style,shield=shield)
            shadow_cases[key]=key if shield else 'core_'+style+'_steel'
    capture=TiledCapture(item,O/'temporary',extra=extra,mask_mode='native')
    keys=[k for k in capture.cases if not k.startswith('shadow_')];assert len(keys)==74
    groups=[keys[:14],keys[14:44],keys[44:]]
    writers={key:Writer(O,key,done*8) for key in keys+list(shadow_cases)};assert len(writers)==80
    write(O/f'resume_{done:03d}.json',{'recipe':frozen,'tails':[v.tail for v in writers.values()]})
    shadow=Shadow(O);started=time.monotonic();timings=[]
    frames=item['frames'][:a.limit] if a.limit else item['frames']
    try:
        for phase in range(done,len(frames)):
            step=time.monotonic();capture.snapshot(frames[phase])
            for face in range(8):
                slot=phase*8+face
                for group in groups:
                    result=capture.batch(group,face)
                    for key,(packet,_,_) in result.items():writers[key].add(slot,packet)
                    result.clear()
                for key,reference in shadow_cases.items():writers[key].add(slot,shadow.packet(capture,reference,face))
            for writer in writers.values():writer.flush()
            timings.append(time.monotonic()-step);capture.rows.clear()
            write(O/'progress.json',{'complete':False,'action':a.action,'phases_done':phase+1,'phases_total':len(item['frames']),'bytes':sum(v.path.stat().st_size+v.index.stat().st_size for v in writers.values()),'elapsed_seconds':time.monotonic()-started,'last_phase_seconds':timings[-1],'producer_commit':a.producer})
            print('## CAT native bank',a.action,phase+1,'/',len(item['frames']),'phase_seconds',round(timings[-1],2),flush=True)
        check=capture.verify()
        if a.limit:
            write(O/'pilot_receipt.json',dict(check,partial=True,phases=len(frames),phase_seconds=timings));return
        banks=[v.finish(len(item['frames'])*8) for v in writers.values()]
        write(O/'receipt.json',dict(check,status='CLOSED_NATIVE_PART_BANK_AUTHOR_GAME_REVIEW_PENDING',partial=False,producer=frozen,banks=banks,slots=len(item['frames'])*8,phases=len(item['frames']),phase_seconds=timings,team_source='Native PBR shader-authored team AOV / native constant coverage; PBR opacity',shadow_source='Native posed triangles, exact first-test1/32px quantization/Pillow union/3x/Lanczos/149alpha; finish/coat independent style/shape silhouettes'))
        write(O/'progress.json',{'complete':True,'action':a.action,'phases_done':len(item['frames']),'producer_commit':a.producer})
    finally:
        for writer in writers.values():
            if not writer.data.closed:writer.close()
        shadow.close()
if __name__=='__main__':main()
