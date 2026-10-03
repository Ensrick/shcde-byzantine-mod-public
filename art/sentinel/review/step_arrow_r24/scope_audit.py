"""Compare actual saved R23 and R24 controls at all native frames."""
import importlib.util,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r24_scope',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
def capture(path,action,prefix):
    bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[action];rows=[]
    for frame in range(1,201):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        rows.append({'basis':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'feet':{s:rig.pose.bones['foot_'+s].head.copy() for s in 'lr'},
                     'controls':{key[len(prefix):]:float(rig[key]) for key in rig.keys() if key.startswith(prefix)}})
    return rows
def main():
    a=capture(c.SOURCE,'Sentinel_Continuous_Bow_R23','R23_');b=capture(m.CANDIDATE,m.ACTION,'R24_')
    changed={'pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'}
    error=max(abs(x['basis'][n][i][j]-y['basis'][n][i][j]) for x,y in zip(a,b) for n in x['basis'] if n not in changed for i in range(4) for j in range(4))
    assert error<2e-5,error
    p=json.loads((HERE/'preservation.json').read_text());plant=round(p['phase_times_s'][5]*60);full=round(p['phase_times_s'][20]*60)
    measures={}
    for label,rows in [('R23',a),('R24',b)]:
        measures[label]={'left_step_travel_m':(rows[plant]['feet']['l']-rows[0]['feet']['l']).length,
                         'full_draw_ankle_separation_m':(rows[full]['feet']['l']-rows[full]['feet']['r']).length,
                         'closing_foot_error_m':max((rows[-1]['feet'][s]-rows[0]['feet'][s]).length for s in 'lr')}
    assert measures['R24']['left_step_travel_m']>measures['R23']['left_step_travel_m']+.1
    assert measures['R24']['closing_foot_error_m']<2e-5
    controls=max(abs(x['controls'][k]-y['controls'][k]) for x,y in zip(a,b) for k in x['controls'] if not k.startswith('arrow_'))
    assert controls<2e-5,controls
    m.write('scope_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'source_sha256':c.shot.sha(c.SOURCE),'native_samples':200,
                             'unchanged_non_leg_non_pelvis_local_channels_max_error':error,'unchanged_bow_nock_loaded_phase_controls_max_error':controls,
                             'original_finger_channels_included':True,'step_comparison':measures,
                             'limits':'Actual saved native channels at integer frames. Contact/sole and shaft-placement checks are separate. No author approval.'})
    print('## R24 source scope',error,controls,measures,flush=True)
if __name__=='__main__':main()
