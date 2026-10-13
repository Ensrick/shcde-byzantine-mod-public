"""Disposable native coordinate-response probes on exact supported cloth IDs."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

OWN=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
sys.path.insert(0,str(OWN));from capture import capture_mesh
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA
    out=ROOT/'response_v1';out.mkdir(parents=True,exist_ok=False)
    planpath=ROOT/'local_plan_v1/PLAN.json';wpath=ROOT/'remaining_overlay_v1/WITNESSES.json'
    plan=json.loads(planpath.read_text());w=json.loads(wpath.read_text());assert plan['source_sha256']==SOURCE_SHA
    originals={};current={};responses=[]
    for name,row in plan['objects'].items():
        ob=bpy.data.objects[name];assert ob.data.shape_keys is None
        assert len(ob.modifiers)==1 and ob.modifiers[0].type=='ARMATURE'
        originals[name]=np.array([v.co[:] for v in ob.data.vertices],np.float64)
        current[name]=originals[name].copy()
        for e in row['edits']:
            assert np.array_equal(originals[name][e['vertex_id']],np.array(e['from']))
            current[name][e['vertex_id']]=np.array(e['to'])
        for i,p in enumerate(current[name]):ob.data.vertices[i].co=p
        ob.data.update()
    maximum_validation=0.
    for frame in sorted({r['frame'] for r in w['witnesses']}):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        for name in sorted(plan['objects']):
            ids=sorted({r['native_vertex_id'] for r in w['witnesses'] if r['frame']==frame and r['cloth_object']==name})
            if not ids:continue
            ob=bpy.data.objects[name];base,tri,poly,mats=capture_mesh(ob);J=np.zeros((len(ids),3,3))
            for axis in range(3):
                q=current[name].copy();q[ids,axis]+=.0005
                for i in ids:ob.data.vertices[i].co=q[i]
                ob.data.update();bpy.context.view_layer.update();world,_,_,_=capture_mesh(ob)
                actual=np.array([ob.data.vertices[i].co[:] for i in ids],np.float64)
                true_step=actual[:,axis]-current[name][ids,axis]
                J[:,:,axis]=(world[ids]-base[ids])/true_step[:,None]
                for i in ids:ob.data.vertices[i].co=current[name][i]
                ob.data.update();bpy.context.view_layer.update()
            shift=np.array([.0014,-.0023,.0011])
            for i in ids:ob.data.vertices[i].co=current[name][i]+shift
            ob.data.update();bpy.context.view_layer.update();world,_,_,_=capture_mesh(ob)
            delta=np.array([ob.data.vertices[i].co[:] for i in ids],np.float64)-current[name][ids]
            predicted=base[ids]+np.einsum('nij,nj->ni',J,delta)
            error=np.linalg.norm(predicted-world[ids],axis=1)
            assert error.max()<1e-6,(name,frame,float(error.max()))
            maximum_validation=max(maximum_validation,float(error.max()))
            for i in ids:ob.data.vertices[i].co=current[name][i]
            ob.data.update();bpy.context.view_layer.update()
            restored,_,_,_=capture_mesh(ob);assert np.array_equal(restored,base)
            for i,vid in enumerate(ids):
                assert np.linalg.det(J[i])>.1,('Invalid deformation response',name,frame,vid)
                responses.append({'frame':frame,'object':name,'vertex_id':vid,'world':base[vid].tolist(),
                                  'jacobian':J[i].tolist(),'validation_error_m':float(error[i]),
                                  'raw_v1':current[name][vid].tolist(),'raw_r34':originals[name][vid].tolist()})
        print('## R38 native cloth coordinate response',frame,flush=True)
    for name,co in originals.items():
        ob=bpy.data.objects[name]
        for i,p in enumerate(co):ob.data.vertices[i].co=p
        ob.data.update()
        assert np.array_equal(np.array([v.co[:] for v in ob.data.vertices]),co)
    bpy.context.scene.frame_set(240);bpy.context.view_layer.update();assert sha(SOURCE)==SOURCE_SHA
    report={'status':'PASS DISPOSABLE NATIVE AFFINE-RESPONSE PROBES; ORIGINAL COORDINATES RESTORED; NO SAVE',
            'source_sha256':SOURCE_SHA,'recipe_sha256':sha(__file__),'capture_helper_sha256':sha(OWN/'capture.py'),
            'plan_sha256':sha(planpath),'witness_sha256':sha(wpath),'responses':responses,
            'maximum_affine_validation_error_m':maximum_validation,'native_saves':0,
            'limits':'Only named support vertices in a disposable R34 open receive0.5mm axis probes and a2.908mm combined validation offset. Skin/rig/body/fists/materials remain unmodified. The original source coordinates are bit-restored before exit. Validates the local fixed-pose deformation mapping for these points, not all motion/fabric/mesh normals or a new fit.'}
    (out/'RESPONSE.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R38 response validation max_m',maximum_validation,flush=True)

if __name__=='__main__':main()
