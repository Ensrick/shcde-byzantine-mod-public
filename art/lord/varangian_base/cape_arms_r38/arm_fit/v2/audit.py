"""Fresh saved241-phase protection and actual support coverage; no source save."""
import ast
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5]
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/fit_audit_v2')
BUILD=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/build.json')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
sys.path[:0]=[str(REPO/'art/lord/varangian_base/donor_arms_r30'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),str(OWN.parents[1]/'arm_diagnosis')]
from stable_signature import signature,differences
from capture import capture_mesh

def capture(label,names,editable):
    scene=bpy.context.scene; hashes=[]; changed={n:[] for n in editable};triangles={};landmarks=[]
    rig_names=['Shared_Humanoid_CC0_Rig','Lord_R26_Original_Quaternius_Arm_Rig','B1_UAL1_Donor','B1_UAL2_Donor']
    for frame in np.arange(240,360.1,.5):
        scene.frame_set(int(frame),subframe=float(frame-int(frame)));bpy.context.view_layer.update()
        row={'frame':float(frame),'meshes':{},'rigs':{}}
        for name in names:
            world,tri,poly,mats=capture_mesh(bpy.data.objects[name])
            if name in editable:
                changed[name].append(world)
                if name not in triangles:triangles[name]=tri
                assert np.array_equal(triangles[name],tri),('Changing native tessellation',label,name,float(frame))
            else:
                row['meshes'][name]={'world':hashlib.sha256(world.tobytes()).hexdigest(),
                    'triangles':hashlib.sha256(tri.tobytes()).hexdigest(),'polygons':hashlib.sha256(poly.tobytes()).hexdigest(),
                    'material_ids':hashlib.sha256(mats.tobytes()).hexdigest()}
        for name in rig_names:
            rig=bpy.data.objects[name]
            row['rigs'][name]=digest({'world':[list(r) for r in rig.matrix_world],
                'bones':{b.name:{'matrix':[list(r) for r in b.matrix],'head':list(b.head),'tail':list(b.tail)} for b in rig.pose.bones}})
        rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
        landmarks.append([[list(rig.matrix_world@rig.pose.bones[b+'_'+s].head) for b in ('upperarm','lowerarm','hand')]
                          for s in ('l','r')])
        hashes.append(row)
        if float(frame)%30==0:print('## R38 fresh saved protected phase',label,float(frame),flush=True)
    return {'hashes':hashes,'changed':{n:np.array(v) for n,v in changed.items()},'triangles':triangles,'landmarks':np.array(landmarks)}

def main():
    ROOT.mkdir(parents=True,exist_ok=False)
    build=json.loads(BUILD.read_text());source=Path(build['source']);candidate=Path(build['candidate'])
    assert sha(source)==build['source_sha256'] and sha(candidate)==build['candidate_sha256']
    freeze=json.loads((OWN/'AUDIT_FREEZE.json').read_text())
    for p,h in freeze['repo_dependencies'].items():assert sha(REPO/p)==h,('Changed audit dependency',p)
    plan_path=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/local_plan_v4/PLAN.json')
    assert sha(plan_path)==build['plan_sha256'];plan=json.loads(plan_path.read_text())
    editable=set(plan['objects'])
    bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    old=signature();names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
    assert editable<=set(names) and len(names)>=35
    old_arrays={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float64) for n in editable}
    left=capture('source',names,editable)
    bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    new=signature();delta=differences(old,new)
    assert set(delta['meshes'])==editable
    assert all(not names for category,names in delta.items() if category!='meshes')
    for name,row in plan['objects'].items():
        expected=old_arrays[name].copy()
        for edit in row['edits']:
            assert np.array_equal(expected[edit['vertex_id']],np.array(edit['from']))
            expected[edit['vertex_id']]=np.array(edit['to'])
        actual=np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],np.float64)
        assert np.array_equal(actual,expected),(name,'Saved coordinate prescription mismatch')
        a,b=old['meshes'][name].copy(),new['meshes'][name].copy();a.pop('co');b.pop('co');assert a==b
    right=capture('candidate',names,editable)
    assert left['hashes']==right['hashes'],'Protected native surface or full rig pose changed'
    assert np.array_equal(left['landmarks'],right['landmarks'])
    # Original measured ray function and hinge-plane ring basis, source-first
    # query of actual new saved surfaces; no transfer of an old pass by identity.
    probe=REPO/'art/lord/varangian_base/elbow_fit_r32/audit_join/probe_annular.py'
    tree=ast.parse(probe.read_text());fns=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('unit','raycast','ring')]
    assert len(fns)==3
    angles=np.arange(32)*2*np.pi/32;env={'np':np,'angles':angles}
    exec(compile(ast.Module(body=fns,type_ignores=[]),str(probe),'exec'),env)
    unit,raycast,ring=[env[n] for n in ('unit','raycast','ring')]
    coverage=[]
    for side_index,side in enumerate(('l','r')):
        for fi,frame in enumerate(np.arange(240,360.1,.5)):
            S,E,W=left['landmarks'][fi,side_index];upper=unit(E-S);lower=unit(W-E);hinge=unit(np.cross(upper,lower))
            origins=[];directions=[]
            for offset in (-.06,-.04,-.02,0.,.02,.04,.06):
                tangent=upper if offset<0 else lower if offset>0 else unit(upper+lower)
                oo,dd=ring(E+offset*tangent,tangent,hinge);origins.extend(oo);directions.extend(dd)
            origins=np.array(origins);directions=np.array(directions)
            name='Lord_R32_Elbow_Underlay_'+side
            count={}
            # Cloth-only rays are diagnostic. Metal covers are unchanged and
            # their own source-sector gaps are inherited; full union query is
            # separately required before a coverage certificate is possible.
            for key,data in [('source',left),('candidate',right)]:
                hits,_=raycast(origins,directions,data['changed'][name][fi],data['triangles'][name])
                count[key]=np.isfinite(hits).reshape(7,32).sum(1).tolist()
            coverage.append({'frame':float(frame),'side':side,'cloth_only_ray_hits':count})
    arrays={}
    for key,data in [('source',left),('candidate',right)]:
        for name,value in data['changed'].items():arrays[key+'__'+name]=value
        for name,value in data['triangles'].items():arrays[key+'__tri__'+name]=value
    arrays['frames']=np.arange(240,360.1,.5);arrays['landmarks']=left['landmarks']
    np.savez_compressed(ROOT/'changed_motion.npz',**arrays)
    assert sha(source)==build['source_sha256'] and sha(candidate)==build['candidate_sha256']
    report={'status':'PASS EXACT DECLARED RAW AND ALL241 PROTECTED WORLD/RIG CHECKS; SUPPORT COVERAGE DIAGNOSTICS ONLY',
        'source':str(source),'source_sha256':build['source_sha256'],'candidate':str(candidate),'candidate_sha256':build['candidate_sha256'],
        'build_sha256':sha(BUILD),'recipe_sha256':sha(__file__),'freeze_sha256':sha(OWN/'AUDIT_FREEZE.json'),
        'phase_count':241,'integer_phases':121,'half_phases':120,'protected_visible_mesh_count':len(names)-len(editable),
        'protected_visible_mesh_names':sorted(set(names)-editable),'rigs':4,
        'raw_static_scope':'Every captured original mesh UV/weight/material/poly loop/key field plus binding subset, action curves, material node inputs/links, rest+posed rig; only4 declared coordinate subsets differ exactly by frozen plan.',
        'delta':delta,'protected_raw_complements_exact':True,'protected_world_geometry_and_four_full_rig_poses_exact':True,
        'changed_motion_sha256':sha(ROOT/'changed_motion.npz'),'elbow_cloth_only_coverage':coverage,
        'native_saves':0,'limits':'Compact raw signature is not the complete original typed RNA inventory. All visible protected world positions/triangles/polygon/material IDs and4fullrig poses checked at121integer+120half phases. New cloth ray hits alone do not establish complete shoulder/elbow coverage or penetration-free garments; actual metal union and pixel proof still required. Other actions/continuous times excluded; no author approval or game delivery.'}
    (ROOT/'AUDIT.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R38 saved arm audit completed',ROOT,flush=True)

if __name__=='__main__':main()
