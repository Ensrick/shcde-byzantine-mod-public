"""Actual native step direction, protected upper channels and toe/knee support."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r27_scope',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
def capture(path,action,prefix):
    bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[action];rows=[]
    for frame in range(1,201):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        rows.append({'basis':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'joints':{b.name:b.head.copy() for b in rig.pose.bones},
                     'feet':{s:rig.pose.bones['foot_'+s].head.copy() for s in 'lr'},
                     'controls':{key[len(prefix):]:float(rig[key]) for key in rig.keys() if key.startswith(prefix)},
                     'shot':(rig.pose.bones['hand_r'].matrix.to_3x3()@Quaternion(tuple(float(rig[prefix+'arrow_quaternion_'+str(i)]) for i in range(4))).to_matrix()@Vector((0,0,1))).normalized()})
    return rows
def main():
    a=capture(c.SOURCE,'Sentinel_Profile_Stance_Bow_R26','R26_');b=capture(m.CANDIDATE,m.ACTION,'R27_')
    changed={'pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r'}
    error=max(abs(x['basis'][n][i][j]-y['basis'][n][i][j]) for x,y in zip(a,b) for n in x['basis'] if n not in changed for i in range(4) for j in range(4))
    assert error<2e-5,error
    controls=max(abs(x['controls'][k]-y['controls'][k]) for x,y in zip(a,b) for k in x['controls'])
    assert controls<2e-5,controls
    p=json.loads((HERE/'preservation.json').read_text());plant=round(p['phase_times_s'][5]*60);full=round(p['phase_times_s'][20]*60);measures={}
    for label,rows in [('R26',a),('R27',b)]:
        measures[label]={'foot_displacement_m':{s:list(rows[plant]['feet'][s]-rows[0]['feet'][s]) for s in 'lr'},
                         'step_travel_m':{s:(rows[plant]['feet'][s]-rows[0]['feet'][s]).length for s in 'lr'},
                         'full_draw_ankle_separation_m':(rows[full]['feet']['l']-rows[full]['feet']['r']).length,
                         'closing_foot_error_m':max((rows[-1]['feet'][s]-rows[0]['feet'][s]).length for s in 'lr')}
    for label,rows in [('R26',a),('R27',b)]:
        row=rows[full];shot=row['shot'].copy();shot.z=0;shot.normalize();feet=row['feet']['l']-row['feet']['r'];feet.z=0;feet.normalize();shoulder=row['joints']['upperarm_l']-row['joints']['upperarm_r'];shoulder.z=0;shoulder.normalize()
        measures[label]['shot_direction']=list(shot);measures[label]['feet_line_to_shot_deg']=math.degrees(math.acos(min(1,abs(feet.dot(shot)))));measures[label]['shoulder_line_to_shot_deg']=math.degrees(math.acos(min(1,abs(shoulder.dot(shot)))))
    assert measures['R27']['feet_line_to_shot_deg']<5
    extra=b[plant]['feet']['r']-a[plant]['feet']['r'];left=b[plant]['feet']['l']-a[plant]['feet']['l']
    assert extra.x>.06 and extra.y>.02 and left.length<2e-5
    measures['R27']['additional_rear_foot_placement_m']=list(extra);measures['R27']['left_foot_change_from_source_m']=left.length
    assert measures['R27']['shoulder_line_to_shot_deg']<5
    assert measures['R27']['step_travel_m']['r']>.3 and measures['R27']['foot_displacement_m']['r'][1]>.3
    assert measures['R27']['step_travel_m']['l']<.025 and measures['R27']['closing_foot_error_m']<2e-5
    # Geometric knee-plane/toe direction, not a clinical angle envelope.
    angles={s:[] for s in 'lr'}
    for row in b:
        for s in 'lr':
            j=row['joints'];hip=j['thigh_'+s];ankle=j['foot_'+s];axis=(ankle-hip).normalized()
            toe=j['ball_'+s]-ankle;toe.z=0;toe.normalize();toe-=axis*toe.dot(axis)
            bend=j['calf_'+s]-hip; bend-=axis*bend.dot(axis)
            assert toe.length>.01 and bend.length>.01
            angles[s].append(math.degrees(toe.angle(bend)))
    assert max(max(x) for x in angles.values())<1.0,angles
    m.write('scope_audit.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'source_sha256':c.shot.sha(c.SOURCE),'native_samples':200,
                             'unchanged_non_leg_non_pelvis_local_channels_max_error':error,'unchanged_all_bow_arrow_nock_loaded_phase_controls_max_error':controls,
                             'original_finger_channels_included':True,'step_comparison':measures,'knee_plane_to_projected_toe_max_deg':{s:max(x) for s,x in angles.items()},
                             'limits':'Saved native integer frames; knee bend plane aligned with visible toe projection. Not full skin-strain, clinical twist, force or dynamic balance certification. Contacts/soles/arrow checks separate. Author review pending.'})
    print('## R27 scope',error,controls,measures, {s:max(x) for s,x in angles.items()},flush=True)
if __name__=='__main__':main()
