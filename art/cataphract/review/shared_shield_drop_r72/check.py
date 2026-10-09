"""Check all accepted shields on one exact carrier bake, actual surfaces."""
from pathlib import Path
import sys,importlib.util
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
import gear_kit as gk
from contact_geometry import crossing_pairs

sp=importlib.util.spec_from_file_location('r72_preservation',R/'art/cataphract/candidates/rear_trim_r7/common.py')
c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
assert sha(SOURCE)==EXPECTED and sha(Path(receipt['scene']))==receipt['scene_sha256']
cache=W.parent/'shield_collision_r71/protected_source_385.json'
assert sha(cache)=='8186d943af066bfdf4ec6ee79c9bd1bd7a74ca6e4bcb600c74d02bf008c201b3'
baseline=json.loads(cache.read_text(encoding='utf-8'))
# R71 already independently verified its original body against this exact cache.
r71=json.loads((OLD/'teardrop_saved_checks.json').read_text(encoding='utf-8'))
assert r71['candidate_sha256']==EXPECTED and r71['original_assets_materials_rig_poses_evaluated_body_preserved']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));set_frame(1)
assets={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
action=bpy.data.objects['Cataphract_Shield'].animation_data.action
curve_hash=c.digest([[fc.data_path,fc.array_index,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in fc.keyframe_points]] for fc in action.fcurves])
bpy.ops.wm.open_mainfile(filepath=receipt['scene']);set_frame(1)
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in assets.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in materials.items())
action=bpy.data.objects['Cataphract_Shield'].animation_data.action
assert c.digest([[fc.data_path,fc.array_index,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in fc.keyframe_points]] for fc in action.fcurves])==curve_hash
for item in receipt['variants']:
    for name in item['all_objects']:
        o=bpy.data.objects[name];o.hide_render=False;o.hide_set(False)
bpy.context.view_layer.update()

def shield_related(o):
    while o:
        if o.name=='Cataphract_Shield':return True
        o=o.parent
    return False
protected=[bpy.data.objects[n] for n in baseline['assets'] if not shield_related(bpy.data.objects[n])]
rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
targets=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and not shield_related(o) and o.name not in ['Cataphract_Lance','R68_Donor_Ground_Blood','Cataphract_R70_Arrow_Horse_Front_Flank']]
variants=receipt['variants'];stats={v['key']:{'samples':0,'failures':[],'minimum_z_m':10.,'final_z_m':None,'max_local_deviation_m':0.} for v in variants}
locals=[]
for i,v in enumerate(variants):
    data=np.load(W/f'local_{i:02d}.npz')
    locals.append([(data[f'{j}_vertices'],data[f'{j}_triangles']) for j in range(len(v['parts']))])
for i in range(385):
    f=1+i/2;set_frame(f);dg=bpy.context.evaluated_depsgraph_get();state={}
    for o in protected:
        ev=o.evaluated_get(dg);me=ev.to_mesh();v=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',v.ravel());ev.to_mesh_clear()
        state[o.name]=hashlib.sha256(v.tobytes()+np.array(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest()
    for o in rigs:state['rig:'+o.name]=hashlib.sha256(np.array([b.matrix_basis for b in o.pose.bones],dtype=np.float32).tobytes()).hexdigest()
    assert state==baseline['samples'][str(i)],('original body changed',f)
    body={o.name:gk.world_mesh(o) for o in targets};bounds={n:(v.min(0),v.max(0)) for n,(v,t) in body.items()};trees={}
    carrier=bpy.data.objects['Cataphract_Shield'];mat=np.array(carrier.matrix_world);inv=np.array(carrier.matrix_world.inverted())
    for j,item in enumerate(variants):
        st=stats[item['key']];st['samples']+=1;contacts={};low=10.
        for k,name in enumerate(item['parts']):
            # Evaluate every real part, including original static MASK results.
            v,t=gk.world_mesh(bpy.data.objects[name]);rest,tri=locals[j][k]
            assert np.array_equal(t,tri),(item['key'],'topology changed',f)
            shifted=v
            if item['shape']=='sentinel_small_round':
                helper=bpy.data.objects[receipt['round_ground_contact']['object']]
                delta=np.array(helper.matrix_world.translation-carrier.matrix_world.translation)
                assert abs(delta[0])<3e-6 and abs(delta[1])<3e-6 and delta[2]>=-3e-6
                assert f>=15 or np.linalg.norm(delta)<3e-6
                shifted=v-delta
            local=(np.column_stack([shifted,np.ones(len(v))])@inv.T)[:,:3]
            deviation=float(np.max(np.abs(local-rest)));st['max_local_deviation_m']=max(st['max_local_deviation_m'],deviation)
            assert deviation<3e-6,(item['key'],'shield deformation',f,deviation)
            used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);low=min(low,float(lo[2]));tree=None
            for n,(bv,bt) in body.items():
                blo,bhi=bounds[n]
                if np.any(hi<blo) or np.any(bhi<lo):continue
                if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
                if n not in trees:trees[n]=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
                count=crossing_pairs(v,t,bv,bt,tree.overlap(trees[n]))
                if count:contacts[name+' vs '+n]=count
        st['minimum_z_m']=min(st['minimum_z_m'],low)
        if f==193:st['final_z_m']=low
        if contacts or low<-.002:st['failures'].append({'frame':f,'floor_z_m':low,'crossings':contacts})
    if i%48==0:print('## common-bake all16 actual-surface samples',f,flush=True)
result={'source_sha256':EXPECTED,'scene_sha256':receipt['scene_sha256'],'same_original_carrier_action':True,'original_meshes_materials_and_body_385_phases_preserved':True,'variants':stats,'status':'NUMERICAL PASS ONLY' if not any(v['failures'] for v in stats.values()) else 'REVISE: actual compatibility failures','limitations':'385 integer/half phases, actual segment-triangle/floor tests, 2mm floor tolerance. Not continuous collision/containment, appearance review or game acceptance.'}
(H/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('##',result['status'],[(n,len(v['failures']),v['final_z_m']) for n,v in stats.items()],flush=True)
