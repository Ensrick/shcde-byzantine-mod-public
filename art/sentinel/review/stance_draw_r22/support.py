"""Actual equipped sole selection, support trajectory and complaint comparison."""
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r22_support_motion',HERE/'motion.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
c=m.c
def main():
    sen=c.setup();fs=m.frames(sen);sen.apply(fs[0]['pose']);selection={}
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,tr,w=m.fit.c.evaluated(sen,obj.name)
        for side in 'lr':
            ids=[i for i,row in enumerate(w) if sum(v for n,v in row.items() if n in ('foot_'+side,'ball_'+side))>.85]
            if not ids:continue
            low=min(co[i].z for i in ids)
            sole=[i for i in ids if co[i].z<low+.012]
            selection[(obj.name,side)]=sole
    assert all(sum(len(ids) for (name,s),ids in selection.items() if s==side)>10 for side in 'lr'),selection
    records=[]
    for f in fs:
        p=f['pose'];sen.apply(p);soles={s:[] for s in 'lr'}
        for (name,side),ids in selection.items():
            co,_,_=m.fit.c.evaluated(sen,name);soles[side].extend((sen.H@co[i]).z for i in ids)
        feet={s:p.head('foot_'+s) for s in 'lr'}
        width=(feet['l']-feet['r']).xy.length
        supportmid=(feet['l']+feet['r'])/2;hip=p.head('pelvis')
        connections={n:(p.head(n)-(p.m[p.parent[n]]@p.rel[n]).translation).length for n in ('spine_01','spine_02','spine_03','calf_l','calf_r','foot_l','foot_r','lowerarm_l','lowerarm_r','hand_l','hand_r')}
        records.append({'phase':f['phase'],'ankles_m':{s:list(t) for s,t in feet.items()},'separation_m':width,'firing_line_stagger_m':abs(feet['l'].y-feet['r'].y),'sole_min_m':{s:min(vals) for s,vals in soles.items()},'sole_vertex_counts':{s:len(vals) for s,vals in soles.items()},'pelvis_minus_support_mid_xy_m':list((hip-supportmid).xy),'connection_errors_m':connections})
    checkpoint=json.loads((HERE.parent/'body_bow_r21/frames.json').read_text())['frames']
    old=c.br.Pose(sen.rig).fk({n:Matrix(mat) for n,mat in checkpoint[20]['basis'].items()})
    newer=fs[20];oldn=Matrix(checkpoint[20]['bow']).inverted()@Vector(checkpoint[20]['nock']);newn=newer['bow'].inverted()@newer['nock']
    a0=fs[0]['pose'].head('foot_l');a1=fs[5]['pose'].head('foot_l')
    fixed={s:max((f['pose'].head('foot_'+s)-fs[5]['pose'].head('foot_'+s)).length for f in fs[5:26]) for s in 'lr'}
    report={'source_sha256':c.shot.sha(c.SOURCE),'frames_sha256':c.shot.sha(HERE/'frames.json'),'sole_selections':{name+'_'+side:len(ids) for (name,side),ids in selection.items()},'phases':records,'full_draw_before_after':{'ankle_separation_m':[float((old.head('foot_l')-old.head('foot_r')).xy.length),records[20]['separation_m']],'nock_distance_from_grip_m':[oldn.length,newn.length],'nock_draw_depth_m':[-oldn.y,-newn.y]},'left_step_travel_m':(a1-a0).length,'left_sole_lift_max_m':max(r['sole_min_m']['l'] for r in records[:6]),'planted_ankle_max_drift_m':fixed,'sole_min_all_m':min(min(r['sole_min_m'].values()) for r in records),'loop_connected_max_m':max(max(r['connection_errors_m'].values()) for r in records),'status':'Measured support and actual nonempty sole vertices; not a dynamic balance or skin-strain certificate.'}
    c.write('support_audit.json',report);print('## R22 SUPPORT',json.dumps({k:v for k,v in report.items() if k not in ('phases',)}),flush=True)
if __name__=='__main__':main()
