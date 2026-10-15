"""Production adapter/domain/packing regressions; does not import or run Blender."""
from pathlib import Path
import contact_adapter_checks
import argparse,ast,json,math,types
import numpy as np
import contracts
import aggregate
OWN=Path(__file__).resolve().parent;LEGACY=OWN.parents[1]/'greeting'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();assert not args.out.exists();args.out.mkdir(parents=True)
    checks=[]
    def case(name,call,refuse=False):
        try:call()
        except (AssertionError,KeyError):
            assert refuse,name;checks.append(dict(name=name,expected_refusal=True));return
        assert not refuse,name;checks.append(dict(name=name,expected_refusal=False))
    def assert_true(value):assert value
    for chunk in contracts.PLAN:case('fixed domain '+str(chunk['index']),lambda c=chunk:contracts.validate_domain(c))
    for bad in (dict(contracts.PLAN[1],context=None),dict(contracts.PLAN[1],start=99),dict(contracts.PLAN[5],end=565),dict(contracts.PLAN[0],index=True)):
        case('changed domain refused '+str(bad),lambda bad=bad:contracts.validate_domain(bad),True)
    owned=[i for c in contracts.PLAN for i in range(c['start'],c['end']+1)];sampled=[i for c in contracts.PLAN for i in contracts.sampled_indices(c)]
    assert owned==list(range(565)) and len(sampled)==578 and [i for i in set(sampled) if sampled.count(i)>1]==[c['end'] for c in contracts.PLAN[:-1]]
    for filename in ('build_chunk.py','capture_chunk.py'):
        tree=ast.parse((OWN/filename).read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='adapted_source')
        scope=dict(OWN=OWN,STAGED=OWN.parent/'actor_staged_r43',LEGACY=LEGACY,Path=Path,ast=ast,sampled_indices=contracts.sampled_indices)
        exec(compile(ast.Module(body=[node],type_ignores=[]),filename,'exec'),scope)
        for c in contracts.PLAN:ast.parse(scope['adapted_source'](c))
        checks.append(dict(name=filename+' fourteen generated sources parse offline',expected_refusal=False))
        if filename=='capture_chunk.py':capture_source=scope['adapted_source']
    # Actual generated capture loop, with explicit stand-ins for native mesh,
    # rig and BVH APIs. This proves indexing/durability only, never contacts.
    scene=types.SimpleNamespace(frame=0.)
    scene.frame_set=lambda frame,subframe=0.:setattr(scene,'frame',frame+subframe)
    matrix=lambda m:np.asarray(m).tolist()
    rigs=('test_body','test_arms');names=contracts.NAMES
    objects={n:types.SimpleNamespace(name=n) for n in names}
    for n in rigs:objects[n]=types.SimpleNamespace(pose=types.SimpleNamespace(bones=[]))
    objects['Lord_Mace'].evaluated_get=lambda dg:types.SimpleNamespace(matrix_world=np.eye(4))
    bpy=types.SimpleNamespace(context=types.SimpleNamespace(scene=scene,view_layer=types.SimpleNamespace(update=lambda:None),evaluated_depsgraph_get=lambda:None),data=types.SimpleNamespace(objects=objects))
    class Tree:
        @staticmethod
        def FromPolygons(*a,**k):return Tree()
        def overlap(self,other):return []
    triangles=np.array([[0,1,2]],dtype=np.int32)
    def world_mesh(obj):return np.full((3,3),scene.frame+names.index(obj.name)),triangles
    gk=types.SimpleNamespace(world_mesh=world_mesh)
    for c in (contracts.PLAN[7],contracts.PLAN[13]):
        tree=ast.parse(capture_source(c));defs=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
        scope=dict(Path=Path,json=json,math=math,np=np,bpy=bpy,BVHTree=Tree,NAMES=list(names),RIGS=rigs,matrix=matrix,sha=contracts.sha,joint_frames=lambda:{n:dict(world=matrix(np.eye(4)),pose={}) for n in rigs})
        exec(compile(ast.Module(body=defs,type_ignores=[]),'actual adapted original capture','exec'),scope)
        calls=[];out=args.out/('capture_'+str(c['index']))
        report=scope['capture'](out,gk,{}, {},[],keyed=True,expected_triangles={n:triangles for n in names},after_durable_sample=lambda i,f,*a:calls.append((i,f)))
        assert calls==[(i,i/2) for i in contracts.sampled_indices(c)] and report['global_indices']==contracts.sampled_indices(c)
        with np.load(out/(names[0]+'.npz')) as bank:
            assert bank['world'].shape==(len(calls),3,3) and all(np.array_equal(bank['world'][local],np.full((3,3),i/2)) for local,(i,f) in enumerate(calls))
        checks.append(dict(name='actual capture global/local offsets chunk'+str(c['index']),expected_refusal=False))
    # Complete fourteen-block bank assembly, with actual duplicate source contexts.
    chunks=[]
    def state(i):return dict(global_index=i,frame=i/2,rigs={str(r):dict(world=matrix(np.eye(4)),pose={'b':matrix(np.eye(4))},basis={'b':matrix(np.eye(4))}) for r in range(4)},active_actions={},mace_world=matrix(np.eye(4)))
    for c in contracts.PLAN:
        root=args.out/('bank_'+str(c['index']));(root/'geometry').mkdir(parents=True);(root/'critical_checks').mkdir();indices=contracts.sampled_indices(c)
        world=np.asarray([np.full((3,3),i) for i in indices],dtype=np.float64);np.savez_compressed(root/'geometry/Probe.npz',world=world,triangles=triangles)
        aggregate.write(root/'geometry/BOUNDARIES.json',dict(rows={str(indices[0]):state(indices[0]),str(indices[-1]):state(indices[-1])}))
        for stream in ('POSES_NATIVE.jsonl','CONTACTS_NATIVE.jsonl'):(root/'geometry'/stream).write_text(''.join(json.dumps(dict(frame=i/2,value=i))+'\n' for i in indices))
        for i in indices:aggregate.write(root/f'critical_checks/phase_{i:03}.json',dict(frame=i/2,violations=[]))
        chunks.append(dict(spec={'chunk':c},root=root))
    case('thirteen actual exact boundary contexts',lambda:aggregate.boundary_checks(chunks))
    packed=args.out/'packed.npz';raw=args.out/'packed.npy';aggregate.assemble_bank('Probe.npz',chunks,packed,raw)
    with np.load(packed) as bank:assert np.array_equal(bank['world'],np.asarray([np.full((3,3),i) for i in range(565)]))
    checks.append(dict(name='full565 actual bank packing and saved reopen',expected_refusal=False))
    case('actual NPZ header dimensions',lambda:contracts.validate_bank(packed,dict(vertices=3,triangles=1),565))
    case('wrong NPZ sample count refused',lambda:contracts.validate_bank(packed,dict(vertices=3,triangles=1),564),True)
    boundary=chunks[3]['root']/'geometry/BOUNDARIES.json';original=boundary.read_text();altered=json.loads(original);altered['rows']['299']['rigs']['3']['basis']['b'][0][3]=1e-9;aggregate.write(boundary,altered)
    case('fourth rig boundary corruption refused',lambda:aggregate.boundary_checks(chunks),True);boundary.write_text(original)
    path=chunks[3]['root']/'geometry/Probe.npz'
    with np.load(path) as bank:world=bank['world'];world[0,0,0]+=1e-9
    np.savez_compressed(path,world=world,triangles=triangles)
    case('1nm context surface corruption refused',lambda:aggregate.assemble_bank('Probe.npz',chunks,args.out/'bad.npz',args.out/'bad.npy'),True)
    world[0,0,0]-=1e-9;np.savez_compressed(path,world=world,triangles=triangles)
    # Every other overlap is also exact; corrupt one visible coordinate at
    # each of the13 joins and require the actual production packer to refuse.
    for chunk in chunks[1:]:
        c=chunk['spec']['chunk'];path=chunk['root']/'geometry/Probe.npz'
        with np.load(path) as bank:original_world=bank['world'].copy()
        bad=original_world.copy();bad[0,0,0]+=1e-9
        np.savez_compressed(path,world=bad,triangles=triangles)
        case('exact context surface join refused '+str(c['context']),lambda c=c:aggregate.assemble_bank('Probe.npz',chunks,args.out/('bad_join_'+str(c['index'])+'.npz'),args.out/('bad_join_'+str(c['index'])+'.npy')),True)
        np.savez_compressed(path,world=original_world,triangles=triangles)
    path=chunks[3]['root']/'geometry/Probe.npz'
    with np.load(path) as bank:original_world=bank['world'].copy()
    np.savez_compressed(path,world=original_world,triangles=triangles[:,::-1])
    case('triangle identity change at original/new join refused',lambda:aggregate.assemble_bank('Probe.npz',chunks,args.out/'bad_triangles.npz',args.out/'bad_triangles.npy'),True)
    np.savez_compressed(path,world=original_world,triangles=triangles)
    # Existing producers cannot be relabelled or rebound to failed original01.
    for c in contracts.PLAN[:7]:
        bad=dict(kind=contracts.KINDS[c['index']],chunk=c,freeze=dict(path='not_read',sha256='0'*64))
        case('changed original R45 freeze refused '+str(c['index']),lambda bad=bad:contracts.validate_existing(bad),True)
        bad=dict(bad,kind='new_r47')
        case('old producer relabel refused '+str(c['index']),lambda bad=bad:contracts.validate_existing(bad),True)
    tree=ast.parse((OWN/'capture_chunk.py').read_text());configure=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='configure');scope={}
    exec(compile(ast.Module(body=[configure],type_ignores=[]),'actual R47 configure','exec'),scope)
    for c in contracts.PLAN[:7]:case('new native capture rejects old index '+str(c['index']),lambda c=c:scope['configure'](dict(kind='new_r47',chunk=c)),True)
    checks.extend(contact_adapter_checks.run())
    report=dict(schema='lord_r47_offline_review/1',status='PASS_OFFLINE_ONLY',checks=checks,unique_owned_phases=565,actual_sampled_phases=578,files={name:contracts.sha(OWN/name) for name in ('build_chunk.py','capture_chunk.py','contracts.py','run_chunk.py','prepare_chunks.py','aggregate.py','offline_checks.py','contact_adapter_checks.py','contact_separation.py')},scope='Production source adapters, fixed domains, actual generated capture loop with explicit native API/BVH stand-ins, exact four-rig boundary and NPZ packing/refusal. No Blender, original physical predicate, real model, native resource success, cloth or visual approval is established.')
    aggregate.write(args.out/'REVIEW.json',report);print(json.dumps(dict(path=str(args.out/'REVIEW.json'),sha256=contracts.sha(args.out/'REVIEW.json'),checks=len(checks))))
if __name__=='__main__':main()
