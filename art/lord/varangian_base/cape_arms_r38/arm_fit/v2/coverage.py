"""Source/candidate actual metal+cloth joint-ring coverage, no model saves."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5]
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_coverage_v2')
BUILD=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/build.json')
sys.path.insert(0,str(OWN.parents[1]/'arm_diagnosis'))
from capture import capture_mesh
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def unit(v):return v/np.linalg.norm(v)

def run(key,path,digest):
    assert sha(path)==digest
    bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
    rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];rows=[]
    for frame in np.arange(240,360.1,.5):
        scene.frame_set(int(frame),subframe=float(frame-int(frame)));bpy.context.view_layer.update()
        for side in ('l','r'):
            S,E,W=[np.array(rig.matrix_world@rig.pose.bones[n+'_'+side].head) for n in ('upperarm','lowerarm','hand')]
            up=unit(E-S);low=unit(W-E);hinge=unit(np.cross(up,low))
            names=[f'Lord_R30_Scale_{role}_{side}' for role in ('shoulder','upper','lower')]
            names += [f'Lord_R30_Proximal_Shoulder_Underlay_{side}',f'Lord_R32_Elbow_Underlay_{side}',
                      f'Lord_R26_Rigid_Bracer_{side}','Lord_R14_Lamellar_Torso']
            verts=[];triangles=[];labels=[]
            for name in names:
                world,tri,poly,mat=capture_mesh(bpy.data.objects[name]);assert len(tri)>0
                offset=len(verts);verts.extend(world.tolist());triangles.extend((tri+offset).tolist())
                labels.extend((name,int(i),int(p)) for i,p in enumerate(poly))
            tree=BVHTree.FromPolygons(verts,triangles,all_triangles=True,epsilon=0)
            for joint,offsets in [('elbow',[-.06,-.04,-.02,0.,.02,.04,.06]),('shoulder',[-.03,-.015,0.,.015,.03,.05,.08])]:
                sectors=[]
                for offset in offsets:
                    tangent=(up if offset<0 else low if offset>0 else unit(up+low)) if joint=='elbow' else up
                    origin=(E if joint=='elbow' else S)+offset*tangent
                    a=unit(np.cross(hinge,tangent));b=unit(np.cross(tangent,a));hits=[];owners=[];radii=[]
                    for angle in np.arange(32)*2*np.pi/32:
                        direction=np.cos(angle)*a+np.sin(angle)*b
                        hit,normal,index,distance=tree.ray_cast(Vector(origin+direction*.0001),Vector(direction),.1999)
                        valid=index is not None
                        hits.append(valid);owners.append(labels[index][0] if valid else None)
                        radii.append(float(distance+.0001) if valid else None)
                    sectors.append({'offset_m':offset,'hits':hits,'count':sum(hits),'owners':owners,'first_radius_m':radii})
                rows.append({'key':key,'frame':float(frame),'side':side,'joint':joint,'rings':sectors})
        if float(frame)%30==0:print('## R38 actual joint metal+cloth coverage',key,float(frame),flush=True)
    assert sha(path)==digest
    return rows

def main():
    ROOT.mkdir(parents=True,exist_ok=False)
    build=json.loads(BUILD.read_text())
    freeze=json.loads((OWN/'COVERAGE_FREEZE.json').read_text())
    for p,h in freeze['repo_dependencies'].items():assert sha(REPO/p)==h
    source=run('source',Path(build['source']),build['source_sha256'])
    candidate=run('candidate',Path(build['candidate']),build['candidate_sha256'])
    index={(r['frame'],r['side'],r['joint']):r for r in candidate};summary={};records=[]
    for row in source:
        other=index[(row['frame'],row['side'],row['joint'])]
        lost=[];gained=[]
        for i,(a,b) in enumerate(zip(row['rings'],other['rings'])):
            lost.extend({'offset_m':a['offset_m'],'sector':j,'angle_deg':j*11.25,
                         'source_owner':a['owners'][j],'source_radius_m':a['first_radius_m'][j]}
                        for j,(x,y) in enumerate(zip(a['hits'],b['hits'])) if x and not y)
            gained.extend({'offset_m':a['offset_m'],'sector':j,'angle_deg':j*11.25,
                           'candidate_owner':b['owners'][j],'candidate_radius_m':b['first_radius_m'][j]}
                          for j,(x,y) in enumerate(zip(a['hits'],b['hits'])) if y and not x)
        key=row['side']+'/'+row['joint'];s=summary.setdefault(key,{'phases':0,'lost_sectors':0,'gained_sectors':0,'maximum_lost_at_phase':0,'source_patterns':set(),'candidate_patterns':set()})
        s['phases']+=1;s['lost_sectors']+=len(lost);s['gained_sectors']+=len(gained)
        s['maximum_lost_at_phase']=max(s['maximum_lost_at_phase'],len(lost))
        s['source_patterns'].add(tuple(r['count'] for r in row['rings']))
        s['candidate_patterns'].add(tuple(r['count'] for r in other['rings']))
        if lost or gained or row['frame'] in (240,301,360):
            records.append({'frame':row['frame'],'side':row['side'],'joint':row['joint'],
                            'source_counts':[r['count'] for r in row['rings']],
                            'candidate_counts':[r['count'] for r in other['rings']],
                            'lost':lost,'gained':gained})
    for s in summary.values():
        for k in ('source_patterns','candidate_patterns'):s[k]=sorted(s[k])
    report={'status':'ACTUAL SAVED METAL+CLOTH SECTOR COMPARISON; NOT A SOLID OR VISIBLE CLEARANCE CERTIFICATE',
            'source_sha256':build['source_sha256'],'candidate_sha256':build['candidate_sha256'],
            'build_sha256':sha(BUILD),'recipe_sha256':sha(__file__),'freeze_sha256':sha(OWN/'COVERAGE_FREEZE.json'),
            'summary':summary,'records':records,'native_saves':0,
            'limits':'241 native phases per input, seven rings each at shoulder/elbow,32 rays per ring, actual visible same-side metal+cloth+torso union. First-hit radius.1mm..20cm; origin can be outside bent source contour and a ray may reach a distant fold/torso, so losses are bounded warnings requiring pixels/source anatomy, not automatically holes. No coplanar/volume proof, continuous-time guarantee, other actions or author acceptance.'}
    (ROOT/'COVERAGE.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
