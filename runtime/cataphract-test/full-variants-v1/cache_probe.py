"""Isolated native cache-on/off diagnostic; never resumes or edits production banks."""
from pathlib import Path
import argparse,ctypes,hashlib,json,sys,time
import bpy
H=Path(__file__).resolve().parent;R=H.parents[2];F=R/'art/cataphract/production/full_variants_20261028';sys.path.insert(0,str(F))
from tiled_capture import TiledCapture,n
class Counters(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong)]+[(name,ctypes.c_size_t) for name in ['peak_ws','ws','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private']]
def memory():
    k=ctypes.windll.kernel32;k.GetCurrentProcess.restype=ctypes.c_void_p;handle=k.GetCurrentProcess();p=ctypes.windll.psapi
    p.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),ctypes.c_ulong]
    value=Counters();value.cb=ctypes.sizeof(value);assert value.cb==80 and p.GetProcessMemoryInfo(handle,ctypes.byref(value),value.cb)
    return {name:getattr(value,name) for name in ['ws','peak_ws','private','peak_pagefile']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--persistent',choices=['on','off'],required=True);p.add_argument('--out',required=True);p.add_argument('--evidence',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=Path(a.out).resolve();assert out.parent.parent==Path('C:/CodexArtReviews') and out.parent.name.startswith('byzantine-cataphract-cache-ab-');out.mkdir(parents=True,exist_ok=False)
    evidence=Path(a.evidence).resolve();assert evidence.is_relative_to((R/'_work/cataphract-full-variants-20261028').resolve());evidence.mkdir(exist_ok=False)
    item=next(v for v in n.read(F/'inputs.json')['actions'] if v['action']=='mace_walk');stages=[];rows=[];start=time.monotonic()
    def record(stage,capture=None):
        value={'stage':stage,'seconds':time.monotonic()-start,**memory(),'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),'materials':len(bpy.data.materials),'images':len(bpy.data.images),'loaded_images':sum(bool(i.has_data) for i in bpy.data.images)}
        if capture:value.update(contexts=len(capture.cases),snapshot_meshes=len(capture.clones),temporary_tile_meshes=len(capture.tile_geometry),snapshot_numpy_bytes=sum(v.nbytes for v in getattr(capture,'points',{}).values())+sum(v.nbytes for v in getattr(capture,'triangles',{}).values()))
        stages.append(value);(evidence/'stages.json').write_text(json.dumps(stages,indent=2)+'\n',encoding='utf8');print('## CACHE PROBE',a.persistent,stage,'private_GiB',round(value['private']/2**30,3),flush=True)
    record('factory')
    extra={f'shadow_{style}_{shape}':dict(style=style,shield=shield) for style in ['lamellar','scale'] for shape,shield in [('almond_kite','almond_kite/chevrons_white'),('long_kite','long_kite/chevrons_white')]}
    capture=TiledCapture(item,evidence/'temporary',extra=extra,mask_mode='native');capture.s.render.use_persistent_data=a.persistent=='on';record('native_contexts_loaded',capture)
    keys=[key for key in capture.cases if not key.startswith('shadow_')];assert len(keys)==74
    for phase in [111,112]:
        capture.snapshot(item['frames'][phase]);record('snapshot_'+str(phase),capture)
        for face in [0,2,4,6]:
            for group in [keys[:14],keys[14:44],keys[44:]]:
                result=capture.batch(group,face)
                for key,(packet,info,_) in result.items():
                    name=f'p{phase}_f{face}_{key}.cly';(out/name).write_bytes(packet);rows.append({'file':name,'sha256':hashlib.sha256(packet).hexdigest(),'bytes':len(packet),'atlas':info['tile_wh']})
            capture.rows.clear();record(f'phase_{phase}_face_{face}',capture)
    guard=capture.verify();record('source_guard_passed',capture)
    (evidence/'receipt.json').write_text(json.dumps({'status':'ISOLATED_CACHE_DIAGNOSTIC_NOT_PRODUCTION','persistent':a.persistent,'source':item,'guard':guard,'stages':stages,'packets':rows,'packet_directory':str(out),'seconds':time.monotonic()-start,'limits':'Two native phases/four facings/74 components; no shadow export, full-action, game or author approval.'},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
