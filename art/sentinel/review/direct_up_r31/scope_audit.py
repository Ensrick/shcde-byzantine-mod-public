"""Saved R31 versus saved R27: shared draw, local arms/digits, and actual aim."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r31_scope',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
def main():
    sen=m.setup();path=m.Path(sen);reference=[]
    for j in range(round(path.duration*m.FPS)+1):
        t=j/m.FPS;f=path.source_sample(path.source_time(t))
        reference.append({'basis':f['pose'].basis(),'feet':{s:f['pose'].head('foot_'+s) for s in 'lr'},'bow':f['bow'],'nock':f['nock'],'arrow':f['arrow']})
    oldpk=m.module('old_angled_package',HERE.parent/'upward_shot_r28'/ 'package.py')
    old_action='Sentinel_Recurve_Opening_R29'
    sen.rig.animation_data.action=bpy.data.actions[old_action]
    old_rows={}
    for j in range(round(path.duration*m.FPS)+1):
        t=j/m.FPS
        if t>=path.source_times[19]:old_rows[j]=oldpk.native(sen,t+.6)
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
        if path.aim_end<=t<=path.times[20] and f['arrow'] is not None:
            a=f['arrow'].to_3x3().col[2].normalized();original=r['arrow'].to_3x3().col[2].normalized()
            aims.append({'time_s':t,'incline_deg':math.degrees(math.asin(a.z)),'added_incline_deg':math.degrees(math.asin(a.z))-math.degrees(math.asin(original.z))})
    assert protected<2e-5 and shared<2e-5 and feet<2e-5 and draw<2e-5,(protected,shared,feet,draw)
    full_aims=[x for x in aims if x['time_s']>=path.source_times[19]]
    assert len(full_aims)>=3 and all(abs(x['added_incline_deg']-m.PITCH_DEG)<.1 for x in full_aims),full_aims
    weights=[path.weight(j/m.FPS,path.source_sample(j/m.FPS)['source_phase']) for j in range(round(path.aim_end*m.FPS)+2)]
    assert all(a<=b+1e-8 for a,b in zip(weights,weights[1:])) and weights[-1]==1.,weights
    closing=max(error(poses[0].m[n],poses[-1].m[n]) for n in poses[0].m)
    assert closing<2e-5,closing
    endpoint_error=0.;prop_error=0.
    for j,oldf in old_rows.items():
        f=pk.native(sen,j/m.FPS)
        endpoint_error=max(endpoint_error,max(error(f['pose'].m[n],oldf['pose'].m[n]) for n in f['pose'].m))
        prop_error=max(prop_error,error(f['bow'],oldf['bow']),(f['nock']-oldf['nock']).length)
    assert endpoint_error<2e-5 and prop_error<2e-5,(endpoint_error,prop_error)
    timing={'removed_level_to_angle_interval_s':.6,'direct_aim_start_s':path.anchor,'direct_aim_end_s':path.aim_end,'full_draw_s':path.source_times[19], 'direct_aim_reached_before_full_draw':path.aim_end<path.source_times[19], 'accepted_full_draw_release_recovery_matrix_max_error':endpoint_error,'accepted_props_max_error':prop_error, 'historical_angled_samples':len(old_rows)}
    assert timing['direct_aim_reached_before_full_draw']
    m.write('scope_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'source_sha256':c.shot.sha(c.SOURCE),'level_source_action':m.prior.ACTION,'level_source_scene_sha256':c.shot.sha(m.prior.CANDIDATE),'bow_recipe_sha256':c.shot.sha(HERE.parent/'recurve_unwind_r29/bow.py'),'native_samples':len(reference),'direct_timing':timing,'unchanged_local_channels_except_three_spines_max_error':protected,'original_finger_channels_included':True,'unchanged_retrieval_max_error':shared,'source_mapped_feet_max_error_m':feet,'preserved_bow_local_nock_max_error_m':draw,'closing_pose_max_error':closing,'aim_samples':aims,'settled_full_draw_aim_samples':full_aims,'preparation_weight_monotonic':True,'aim_seconds':m.AIM_SECONDS,'pitch_added_deg':m.PITCH_DEG,'limits':'Complete saved native integer frames against time-mapped saved approved source. Footwork, local arms/fingers and bow-local draw protected; torso preparation intentionally changes. Full angled draw/release/recovery compared separately against saved R29/R30 with0.6s time shift. Not clinical anatomy, dynamic balance, material force or continuous collision certification.'})
    print('## R31 SCOPE',protected,shared,feet,draw,closing,aims,flush=True)
if __name__=='__main__':main()
