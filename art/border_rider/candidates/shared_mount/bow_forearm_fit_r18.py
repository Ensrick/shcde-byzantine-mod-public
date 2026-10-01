"""Keep source fingers; pronate the complete forearm and fit the upright bow."""
import sys,json,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_grip_r18 as audit
r17=audit.r17;r16=audit.r16;r14=audit.r14;base=audit.base;r12=audit.r12
OUT=audit.OUT

def frame(stage,f,roll=100.,shift=(0.,0.,0.)):
    original=f['pose'];p=original.clone()
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    row=(p.head('index_01_l')-p.head('pinky_01_l')).normalized()
    projected=(row-fore*row.dot(fore)).normalized()
    target=(Vector((0,0,1))-fore*fore.z).normalized()
    angle=math.atan2(fore.dot(projected.cross(target)),projected.dot(target))
    p.rotate('lowerarm_l',Quaternion(fore,angle))
    before,after=original.basis(),p.basis()
    digits=[n for n in p.subtree('hand_l') if n!='hand_l']
    for n in digits+['hand_l']:
        assert np.allclose(np.array(before[n]),np.array(after[n]),atol=3e-5),n
    for n in original.order:
        if n not in p.subtree('lowerarm_l'):
            assert np.allclose(np.array(p.m[n]),np.array(original.m[n]),atol=2e-6),n
    assert (p.head('hand_l')-original.head('hand_l')).length<1e-6
    delta=p.m['hand_l']@original.m['hand_l'].inverted()
    m=delta@f['bow_m']@Matrix.Rotation(math.radians(roll),4,'Z')
    # This correction is tiny because the finger row and source handle now
    # stand together. Do not reuse R17's 20+ degree crosswise handle turn.
    tilt=m.to_3x3().col[2].normalized().rotation_difference(Vector((0,0,1)))
    g=m.translation.copy()
    m=Matrix.Translation(g)@tilt.to_matrix().to_4x4()@Matrix.Translation(-g)@m
    m.translation+=m.to_3x3()@Vector(shift)
    bit=stage.kit['bit'];head=f['hp']['Head']
    out={**f,'pose':p,'bow_m':m,'reins':base.br.rein_path(head@bit[1],head@bit[-1],m.translation,m)}
    return out,{'forearm_roll_deg':math.degrees(angle),'bow_final_inclination_delta_deg':math.degrees(tilt.angle),
                'wrist_position_delta_mm':(p.head('hand_l')-original.head('hand_l')).length*1000,
                'preserved_finger_local_matrices':len(digits),
                'knuckle_row_vertical_error_deg':math.degrees((p.head('index_01_l')-p.head('pinky_01_l')).normalized().angle(Vector((0,0,1))))}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=r14.prepare()
    for path in (Path(audit.__file__),Path(r17.__file__),Path(r16.__file__),Path(audit.gq.__file__),Path(__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    first,anatomy=frame(stage,frames[0]);r14.apply(stage,first)
    _,points=audit.hand_vertices(stage)
    rows=[]
    for roll in (90.,100.,110.,120.):
      for x in (-.006,-.003,0.,.003,.006):
       for y in (-.006,-.003,0.,.003,.006):
        for z in (-.003,0.,.003):
            f,rep=frame(stage,frames[0],roll,(x,y,z))
            q=audit.intrusion(stage,points,f['bow_m'])
            deep=sum(v['deep_penetration_vertices'] for v in q.values())
            depth=max(v['deepest_sampled_overlap_m'] for v in q.values())
            missing=sum(q[d]['surface_contact_vertices']<2 for d in ('palm','index','middle','ring','pinky'))
            score=deep+depth*10000+missing*150+Vector((x,y,z)).length*1000
            rows.append({'roll_deg':roll,'shift_bow_local_m':[x,y,z],'score':score,'deep_vertices':deep,
                         'max_sampled_depth_mm':depth*1000,'missing_contact_regions':missing,'grip':q})
    rows.sort(key=lambda r:r['score'])
    shortlisted=[]
    for r in rows:
        if r['missing_contact_regions'] or r['max_sampled_depth_mm']>2.1:continue
        f,_=frame(stage,frames[0],r['roll_deg'],r['shift_bow_local_m'])
        r14.apply(stage,f);a=r16.anatomy(stage,f);contacts=r16.measure(stage,f,a)
        hits=sum(v for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs')
        shortlisted.append({**r,'contacts':contacts,'non_grip_pairs':hits})
        if hits==0 and len(shortlisted)>=5:break
        if len(shortlisted)>=25:break
    result={'anatomy':anatomy,'shortlist':shortlisted,'top_sampling_scores':rows[:5],'source_sha256':frozen,
            'limits':'Sampled cylindrical grip audit, not a watertight fitting or naturalness proof.'}
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'forearm_fit.json').write_text(json.dumps(result,indent=2))
    print('## R18 complete forearm calibration',json.dumps(anatomy),flush=True)
    print('## R18 shortlist',json.dumps(shortlisted),flush=True)
    print('## R18 best sampling',json.dumps(rows[0]),flush=True)

if __name__=='__main__':main()
