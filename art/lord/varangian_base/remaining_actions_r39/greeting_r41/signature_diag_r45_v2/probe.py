"""Read-only exact candidate/frame0 full-signature diagnosis; no physical replay."""
from pathlib import Path
import hashlib,json,sys
import bpy
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5]
sys.path.insert(0,str(REPO/'art/lord/varangian_base/skirt_restore_r29'))
from model_signature import signature,differences

def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def type_paths(a,b,path=''):
    rows=[]
    if type(a)!=type(b):rows.append(dict(path=path,actual_type=type(a).__name__,expected_type=type(b).__name__))
    if isinstance(a,dict) and isinstance(b,dict):
        for key in a.keys()&b.keys():rows+=type_paths(a[key],b[key],path+'/'+str(key))
    elif isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        for i,(left,right) in enumerate(zip(a,b)):rows+=type_paths(left,right,path+'/'+str(i))
    return rows

def main():
    freeze=Path(sys.argv[-1]);spec=json.loads(freeze.read_text());freeze_sha=sha(freeze)
    for path,digest in spec['sha256'].items():assert sha(path)==digest
    assert sha(bpy.data.filepath)==sha(spec['candidate_scene'])=='03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
    assert sha(spec['source'])==spec['source_sha256']=='dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
    expected_ref=spec['expected_signature'];assert sha(expected_ref['path'])==expected_ref['sha256'];expected=json.loads(Path(expected_ref['path']).read_text())
    out=Path(spec['out']);out.mkdir(parents=True,exist_ok=False)
    write(out/'EXPECTED_SIGNATURE.json',expected);snapshots=[]
    for label,history in [('fresh0',[0]),('after49_5_to0',[49.5,0]),('after282_to0',[282,0])]:
        for frame in history:
            bpy.context.scene.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
        assert bpy.context.scene.frame_current==0 and bpy.context.scene.frame_subframe==0
        actual=signature();canonical=json.loads(json.dumps(actual,allow_nan=False))
        suffix='' if label=='fresh0' else '_'+label
        actual_path=out/('ACTUAL_SIGNATURE'+suffix+'.json');diff_path=out/('DIFF'+suffix+'.json');arm_path=out/('ARMATURE_DETAILS'+suffix+'.json')
        # Persist every actual value BEFORE comparison. No assertion suppresses
        # the first differing category or rewrites the frozen expected record.
        write(actual_path,actual)
        diff=dict(raw_equal=actual==expected,canonical_equal=canonical==expected,raw_differences=differences(actual,expected),canonical_differences=differences(canonical,expected),type_differences=type_paths(actual,expected))
        write(diff_path,diff);details={}
        for rig in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
            details[rig.name]=dict(rest=[(b.name,b.parent.name if b.parent else None,[list(r) for r in b.matrix_local],b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in rig.data.bones],pose=[(p.name,p.rotation_mode,list(p.location),list(p.scale),list(p.rotation_euler),list(p.rotation_quaternion),list(p.lock_location),list(p.lock_rotation),list(p.lock_scale)) for p in rig.pose.bones],action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None)
        write(arm_path,details)
        snapshots.append(dict(label=label,frame_history=history,actual_signature=dict(path=str(actual_path),sha256=sha(actual_path)),armature_details=dict(path=str(arm_path),sha256=sha(arm_path)),diff=dict(path=str(diff_path),sha256=sha(diff_path)),raw_equal=diff['raw_equal'],canonical_equal=diff['canonical_equal']))
        print('Read-only signature snapshot',label,diff['raw_equal'],diff['canonical_equal'],flush=True)
    for path,digest in spec['sha256'].items():assert sha(path)==digest
    assert sha(freeze)==freeze_sha and sha(bpy.data.filepath)=='03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
    first=snapshots[0]
    report=dict(schema='lord_r45_signature_diagnostic/1',status='COMPLETE_READ_ONLY_SIGNATURE_DIAGNOSTIC',source=dict(path=spec['source'],sha256=spec['source_sha256']),candidate=dict(path=spec['candidate_scene'],sha256=sha(spec['candidate_scene'])),native_freeze=dict(path=str(freeze.resolve()),sha256=freeze_sha),expected_signature=expected_ref,actual_signature=first['actual_signature'],armature_details=first['armature_details'],diff=first['diff'],raw_equal=first['raw_equal'],canonical_equal=first['canonical_equal'],snapshots=snapshots,all_snapshots_canonical_equal=all(row['canonical_equal'] for row in snapshots),source_candidate_unchanged=True,no_save=True,no_render=True,scope='Original full signature at fresh0,49.5-to0 and282-to0; all actual/type/canonical evidence retained. No100-phase physical replay, animation/model edit, acceptance, cloth, render or export.')
    write(out/'DIAGNOSTIC.json',report);print(json.dumps(dict(all_snapshots_canonical_equal=report['all_snapshots_canonical_equal'])),flush=True)
if __name__=='__main__':main()
