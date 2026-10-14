"""181-phase current actual weapon versus correctly transported rigid equipment.

Only captured BONE-parented no-skin surfaces are eligible. Never reuse source
walk samples as overhead body geometry. This is an offline falsification gate,
not an actual native/full-body/continuous/containment clearance certificate.
"""
from pathlib import Path
import argparse,os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import json,hashlib,sys,time
import numpy as np
sys.path.insert(0,'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/remaining_actions_r39/mapping_review')
from strict_surface_contacts import contacts,regression

WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['right_diagonal'],required=True);args=parser.parse_args();ACTION=args.action
OWN=WORK/('existing_actions/reachable_'+ACTION+'_grip_v2')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
point=lambda matrix,value:(np.c_[value,np.ones(len(value))]@np.asarray(matrix).T)[:,:3]

def main():
    t=time.monotonic();reg=regression()
    gp=WORK/'existing_actions/current_geometry_v1/RESULT.json';g=load(gp)
    assert sha(gp)=='e6c1a5ee5dfabd759ea12eb184cfccd4c3692867bcaff6a53351704cfccec555'
    assert sha(g['surfaces_npz'])==g['surfaces_sha256']=='0e149a8f086c3363fce6e9a501617bc1cff12d182e9ee4705b18678545d0ee34'
    z=np.load(g['surfaces_npz']);planfile=OWN/'PLAN.json';p=load(planfile)
    sm=WORK/('existing_actions/samples_v2/'+ACTION+'.json');m=load(sm);s=np.load(m['samples_file'])
    assert sha(m['samples_file'])==m['samples_sha256'] and len(p['rows'])==m['sample_count'] and len(s['phases'])==m['sample_count']
    assert p['current_native_sha256']==g['source_sha256']==g['source_after_sha256']
    raw=z['mace_raw_local_points'];mo=next(o for o in g['objects'] if o['name']=='Lord_Mace')
    wverts=z[mo['array_prefix']+'_world'];wt=z[mo['array_prefix']+'_triangles']
    assert len(raw)==len(wverts) and np.max(abs(point(g['mace_world'],raw)-wverts))<3e-6
    parts=[]
    for o in g['objects']:
        if not (o['name'].startswith('Lord_Helmet') or o['name']=='Lord_R17_Neck_and_Upper_Chest_Guard'):continue
        assert any(a['name']==o['parent']=='Shared_Humanoid_CC0_Rig' for a in m['animated_objects']) and o['parent_type']=='BONE'
        bone=o['parent_bone'];assert bone in g['head_neck_chest']
        assert not o['modifiers'] or (o['name']=='Lord_R17_Neck_and_Upper_Chest_Guard' and [v['type'] for v in o['modifiers']]==['SOLIDIFY'])
        verts=z[o['array_prefix']+'_world'];tri=z[o['array_prefix']+'_triangles'];assert len(verts) and len(tri)
        bind=np.array(g['head_neck_chest'][bone]['matrix_world'])
        parts.append(dict(name=o['name'],bone=bone,bone_index=m['bones'].index(bone),points=point(np.linalg.inv(bind),verts),triangles=tri))
    assert len(parts)==9
    rows=[]
    checkpoint_file=OWN/'RIGID_PHASES.jsonl';assert not checkpoint_file.exists()
    for i,row in enumerate(p['rows']):
        assert abs(row['source_phase']-s['phases'][i])<1e-10
        w=point(row['weapon_world'],raw);pairs=[]
        for part in parts:
            pose=s['world'][i]@s['pose'][i,part['bone_index']]
            b=point(pose,part['points']);rec=contacts(w,wt,b,part['triangles'])
            rec.update(name=part['name'],bone=part['bone'])
            pairs.append(rec)
        observed=dict(source_phase=row['source_phase'],contacts=pairs);rows.append(observed)
        with checkpoint_file.open('a',encoding='utf-8') as checkpoint:checkpoint.write(json.dumps(observed)+'\n')
        if i%30==0:print('ACTUAL_RIGID',row['source_phase'],sum(q['noncoplanar_crossing_pairs'] for q in pairs),flush=True)
    bad=[dict(source_phase=r['source_phase'],name=q['name'],pairs=q['noncoplanar_crossing_pairs']) for r in rows for q in r['contacts'] if q['noncoplanar_crossing_pairs']]
    result=dict(status='REJECTED actual transported rigid-surface crossings' if bad else 'NO NONCOPLANAR ACTUAL RIGID-SURFACE CROSSINGS; native/full-body/containment still pending',
                plan_sha256=sha(planfile),geometry_result_sha256=sha(gp),geometry_npz_sha256=g['surfaces_sha256'],sample_sha256=m['samples_sha256'],
                recipe_sha256=sha(__file__),kernel_sha256=sha(Path(__import__('strict_surface_contacts').__file__)),regression=reg,samples=len(rows),action=ACTION,
                actual_equipment_names=[q['name'] for q in parts],bad=bad,rows=rows,elapsed_seconds=time.monotonic()-t,
                method='Current actual captured weapon raw mesh, verified against actual evaluated capture. Exact actual eight rigid Head-parent helmet surfaces transported by original approved full-body Head matrices. Evaluated solidified spine03 collar transported by source spine03. Complete source half-phases, inclusive noncoplanar edge/triangle intersection after conservative AABB broad phase. No static global helmet, guessed body ellipsoid, or walking body samples.',
                limitations='No skinning approximation is silently accepted. Current actual skinned head, gloves, torso, skirt, boots, forearms and cloth need actual native evaluation. Coplanar, containment and continuous inter-sample geometry remain separate. No visual/native actor author approval.')
    out=OWN/'ACTUAL_RIGID_SURFACES.json';out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('COMPLETE',out,'bad',bad,'seconds',result['elapsed_seconds'],flush=True)

if __name__=='__main__':main()
