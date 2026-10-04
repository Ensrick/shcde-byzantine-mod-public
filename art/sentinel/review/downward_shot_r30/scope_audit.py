"""Saved R30 versus saved R27: shared draw, local arms/digits, and actual aim."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r30_scope',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
def main():
    sen=m.setup();path=m.Path(sen);reference=[]
    for j in range(round(path.duration*m.FPS)+1):
        t=j/m.FPS;f=path.source_sample(path.source_time(t))
        reference.append({'basis':f['pose'].basis(),'feet':{s:f['pose'].head('foot_'+s) for s in 'lr'},'bow':f['bow'],'nock':f['nock'],'arrow':f['arrow']})
    # Geometry is unnecessary for the second transform capture. Do not reuse
    # cached imported meshes across a Blender main-file replacement.
    bpy.ops.wm.open_mainfile(filepath=str(m.CANDIDATE))
    sen.rig=bpy.data.objects[c.br.RIG];sen.rig.animation_data.action=bpy.data.actions[m.ACTION]
    protected=0.;shared=0.;feet=0.;draw=0.;aims=[];poses=[]
    def error(a,b):return max(abs(a[i][k]-b[i][k]) for i in range(4) for k in range(4))
    for j,r in enumerate(reference):
        t=j/m.FPS;f=pk.native(sen,t);basis=f['pose'].basis();poses.append(f['pose'])
        protected=max(protected,max(error(basis[n],r['basis'][n]) for n in basis if n not in ('spine_01','spine_02','spine_03')))
        feet=max(feet,max((f['pose'].head('foot_'+s)-r['feet'][s]).length for s in 'lr'))
        draw=max(draw,(f['bow'].inverted()@f['nock']-r['bow'].inverted()@r['nock']).length)
        if t<=path.anchor:
            shared=max(shared,max(error(basis[n],r['basis'][n]) for n in basis),error(f['bow'],r['bow']),(f['nock']-r['nock']).length)
        if path.anchor+m.AIM_SECONDS<=t<=path.times[20] and f['arrow'] is not None:
            a=f['arrow'].to_3x3().col[2].normalized();original=r['arrow'].to_3x3().col[2].normalized()
            aims.append({'time_s':t,'incline_deg':math.degrees(math.asin(a.z)),'added_incline_deg':math.degrees(math.asin(a.z))-math.degrees(math.asin(original.z))})
    assert protected<2e-5 and shared<2e-5 and feet<2e-5 and draw<2e-5,(protected,shared,feet,draw)
    assert len(aims)>=3 and all(abs(x['added_incline_deg']-m.PITCH_DEG)<.1 for x in aims),aims
    closing=max(error(poses[0].m[n],poses[-1].m[n]) for n in poses[0].m)
    assert closing<2e-5,closing
    m.write('scope_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'source_sha256':c.shot.sha(c.SOURCE),'level_source_action':m.prior.ACTION,'level_source_scene_sha256':c.shot.sha(m.prior.CANDIDATE),'bow_recipe_sha256':c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py'),'native_samples':len(reference),'unchanged_local_channels_except_three_spines_max_error':protected,'original_finger_channels_included':True,'shared_draw_max_error':shared,'source_mapped_feet_max_error_m':feet,'preserved_bow_local_nock_max_error_m':draw,'closing_pose_max_error':closing,'aim_samples':aims,'aim_seconds':m.AIM_SECONDS,'pitch_added_deg':m.PITCH_DEG,'limits':'Complete saved native integer frames against time-mapped saved approved source. Footwork, local arms/fingers, bow draw mechanics and shared level draw protected. Not clinical anatomy, dynamic balance, material force or continuous collision certification.'})
    print('## R30 SCOPE',protected,shared,feet,draw,closing,aims,flush=True)
if __name__=='__main__':main()
