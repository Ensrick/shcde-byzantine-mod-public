"""Replay frozen failed transfer and retain the actual first raw-bound witness."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import core
original=core.limits
def diagnostic(r):
    try:return original(r)
    except AssertionError:
        f=core.bpy.context.scene.frame_current+core.bpy.context.scene.frame_subframe
        cap=core.read('design_r111/capture_receipt.json')['saber_downward']
        with core.np.load(cap['cache']) as data:
            i=int(round((f-1)*2));names=list(data['names']);source={n:data['basis'][i,names.index(n)].tolist() for n in core.CTRL}
        detail={}
        for n in core.CTRL:
            b=r.pose.bones[n];q=next(q for q in b.constraints if q.type=='LIMIT_ROTATION')
            detail[n]={'actual_requested_euler_deg':[math.degrees(v) for v in b.rotation_euler],'source_matrix':source[n],'actual_basis':core.mat(b.matrix_basis),'bounds_deg':[[math.degrees(getattr(q,p+'_'+axis)) for axis in 'xyz'] for p in ['min','max']]}
        core.write('transfer_failure_witness.json',{'frame':f,'controls':detail,'failed_baseline':'run_inputs/build_scale_1/build.py','scope':'Actual failed complete production path, before any save or original change.'})
        raise
core.limits=diagnostic
path=core.O/'run_inputs/build_scale_1/build.py'
code=path.read_text();canonical=core.H/'build.py';sys.argv=[str(canonical),'--','scale']
exec(compile(code,str(path),'exec'),{'__file__':str(canonical),'__name__':'__main__'})
