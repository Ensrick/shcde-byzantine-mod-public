"""R18: inspect actual hand preservation and refit upright bow, no finger edits."""
import sys,json,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_upright_r17 as r17
r16=r17.r16;r14=r16.r14;base=r16.base;r12=r16.r12
sys.path.insert(0,str(base.ART/'tools'))
import grip_quality as gq
OUT=base.ART/'border_rider'/'review'/'bow_grip_r18'

def hand_vertices(stage):
    obj=bpy.data.objects[base.warrior.ARMS];names={g.index:g.name for g in obj.vertex_groups}
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        points={d:[] for d in ('palm','index','middle','ring','pinky','thumb')}
        full=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
        for v in me.vertices:
            for d in points:
                weight=sum(g.weight for g in v.groups if (names[g.group]=='hand_l' if d=='palm' else names[g.group].startswith(d+'_') and names[g.group].endswith('_l')))
                if weight>.35:points[d].append(ev.matrix_world@v.co)
        assert all(len(p)>0 for p in points.values()),{d:len(p) for d,p in points.items()}
        return full,points
    finally:ev.to_mesh_clear()

def intrusion(stage,points,m):
    center=stage.sc.rig.matrix_world@m.translation
    axis=(stage.sc.rig.matrix_world.to_3x3()@m.to_3x3().col[2]).normalized()
    result={d:gq._sample_region(ps,center,axis,.0155,.045,.002,.003) for d,ps in points.items()}
    return result

def offset(stage,f,xyz):
    upright=r17.straighten(stage,f,clearance_roll=10.)
    m=upright['bow_m'].copy();m.translation+=Vector(xyz)
    out={**upright,'bow_m':m}
    bit=stage.kit['bit'];head=f['hp']['Head']
    out['reins']=base.br.rein_path(head@bit[1],head@bit[-1],m.translation,m)
    assert out['pose'] is f['pose']
    return out

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'audit'
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=r14.prepare()
    for path in (Path(r16.__file__),Path(r17.__file__),Path(gq.__file__),Path(__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    f=frames[0];records={}
    source=None
    for name,frame in [('r16',r17.accepted(stage,f)),('r17',r17.straighten(stage,f,clearance_roll=10.))]:
        r14.apply(stage,frame);full,points=hand_vertices(stage)
        if source is None:source=full
        assert np.max(np.abs(full-source))<1e-7
        records[name]={'visible_hand_max_coordinate_delta_m':float(np.max(np.abs(full-source))),
                       'grip':intrusion(stage,points,frame['bow_m'])}
    print('## R18 original hand audit',json.dumps(records),flush=True)
    if mode=='fit':
        # Test a small rigid grip shift in character space, never sculpt fingers.
        # Rank sampled penetration/contact with the fixed upright axis.
        rows=[]
        for x in (-.012,-.008,-.004,0.,.004,.008,.012):
          for y in (-.012,-.008,-.004,0.,.004,.008,.012):
            for z in (-.004,0.,.004):
                moved=offset(stage,f,(x,y,z));q=intrusion(stage,points,moved['bow_m'])
                deep=sum(v['deep_penetration_vertices'] for v in q.values())
                depth=max(v['deepest_sampled_overlap_m'] for v in q.values())
                touch=sum(v['surface_contact_vertices'] for v in q.values())
                # Positive contact must remain on each finger; not a universal
                # grip approval metric. Real close render remains mandatory.
                missing=sum(q[d]['surface_contact_vertices']<3 for d in ('index','middle','ring','pinky','thumb'))
                score=deep+missing*150+depth*10000+Vector((x,y,z)).length*1000
                rows.append({'offset_actor_m':[x,y,z],'score':score,'deep_vertices':deep,'max_sampled_depth_mm':depth*1000,'contact_vertices':touch,'missing_contact_regions':missing,'grip':q})
        rows.sort(key=lambda r:r['score'])
        (OUT/'fit.json').write_text(json.dumps({'hand_audit':records,'ranked_candidates':rows[:30],'source_sha256':frozen},indent=2))
        print('## R18 fit top',json.dumps(rows[:3]),flush=True);return
    base.rs.setup_render(base.CFG,24);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R18_Grip_Diagnostic')
    target=stage.sc.rig.matrix_world@f['bow_m'].translation
    for name,frame in [('r16',r17.accepted(stage,f)),('r17',r17.straighten(stage,f,clearance_roll=10.))]:
        r14.apply(stage,frame)
        for view,d in {'front':(0,1,-.12),'left':(-1,0,-.1),'palm':(1,1,-.1)}.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),.30)
            base.hc.gk.render_png(cam,OUT/f'{name}_{view}.png',(720,720))
        stage.kit['bow'].hide_render=True;stage.kit['bow_string'].hide_render=True
        base.hc.gk.aim_camera(cam,target,Vector((0,1,-.12)),.30)
        base.hc.gk.render_png(cam,OUT/f'{name}_hand_only.png',(720,720))
        stage.kit['bow'].hide_render=False;stage.kit['bow_string'].hide_render=False
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/'audit.json').write_text(json.dumps({'hand_audit':records,'source_sha256':frozen},indent=2))

if __name__=='__main__':main()
