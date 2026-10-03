"""Fresh equipped surface and mechanical checks for the new R21 poses."""
import importlib.util,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r21_motion_audit',HERE/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
sp=importlib.util.spec_from_file_location('r21_geometry',HERE.parent/'border_shot_r20/geometry.py');g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g);v=g.v
def main():
    c=m.c;sen=c.setup();m.fit.calibrate(sen);m.flex_setup(sen);fs=m.frames(sen)
    selected=v.c.regions(sen);allowed=v.seam_permissions(sen);records=[]
    original=c.source_frames(sen)
    rigid_stretch=[]
    for f in fs:
        mechanical=m.show(sen,f);contact,volumes=v.check(sen,selected,allowed)
        pairs=sum(sum(x['surface_pairs'].values()) for x in contact.values());inside=sum(sum(x['contained_points'].values()) for x in contact.values())
        p=f['pose'];grip=f['bow'].translation;right=(p.m['hand_r']@sen.sock_r).translation
        props={name:{o.name:c.bs.crossings_away(obj,[o],[sen.H@grip,sen.H@right],.12) for o in sen.body+sen.review_shield+[sen.quiver]}
               for name,obj in [('bow',sen.bow),('string',sen.string)]}
        source=original[f['phase']-1];n=source['bow'].inverted()@source['nock']
        rigid=sum(sen.flex.path(side,0.,n)[1] for side in sen.flex.parts)
        rigid_stretch.append({'phase':f['phase'],'rigid_string_length_m':rigid,'relative_to_fixed':rigid/sum(sen.flex.fixed_lengths.values())-1})
        fixed=max(abs((sen.bow_mesh_frame@point.co-Vector(old)).length) for point,old in zip(sen.bow.data.vertices,sen.flex.original) if abs(old[2])<=.10)
        record={'phase':f['phase'],'surface_pairs':pairs,'contained':inside,'actual_arm_surfaces':contact,'joints':v.joint_report(sen,p),
                'bow_mechanics':mechanical,'fixed_grip_vertex_max_error_m':fixed,'body_controls':f['r21_body'],'prop_surface_pairs_outside_12cm_grips':props}
        records.append(record);print('## R21 AUDIT',f['phase'],'crossings',pairs,'inside',inside,'props',sum(sum(x.values()) for x in props.values()),flush=True)
    rotation=[]
    for aa,bb in zip(fs,fs[1:]):
        rotation.append({'from':aa['phase'],'to':bb['phase'],'bones':{n:math.degrees(m.fit.angle(aa['pose'].m[n].to_quaternion(),bb['pose'].m[n].to_quaternion())) for n in ('pelvis','thigh_l','calf_l','thigh_r','calf_r','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')}})
    assert max(abs(x['relative_to_fixed']) for x in rigid_stretch)> .10,'Control did not detect the rigid-bow stretch'
    rejected=False
    try:sen.flex.solve((0,-1.8,.05))
    except ValueError:rejected=True
    assert rejected
    c.write('audit.json',{'frames_sha256':c.shot.sha(HERE/'frames.json'),'phases':records,'contacts_pass':all(x['surface_pairs']==0 and x['contained']==0 for x in records),
                         'mechanics_pass':all(abs(q['string_length_error_m'])<1e-6 and q['centreline_length_error_m']<1e-9 for x in records for q in x['bow_mechanics'].values()),
                         'fixed_grip_pass':all(x['fixed_grip_vertex_max_error_m']<1e-6 for x in records),'adjacent_bone_rotation_deg':rotation,
                         'loop_world_max_error':max(abs(fs[0]['pose'].m[n][i][j]-fs[-1]['pose'].m[n][i][j]) for n in p.m for i in range(4) for j in range(4)),
                         'negative_controls':{'rigid_source_string_stretch':rigid_stretch,'excess_draw_rejected':rejected},
                         'coverage':'All 32 held phases, real evaluated arm/clothing surfaces and capped containment with existing seam permissions; separate actual bow/string prop crossing report. Centreline/string constraints are geometric; no structural-material force simulation.','author_review':'pending'})
    print('## R21 audit recorded',flush=True)
if __name__=='__main__':main()
