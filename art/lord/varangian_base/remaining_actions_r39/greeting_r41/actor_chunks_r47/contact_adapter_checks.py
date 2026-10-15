"""Execute the production evaluate adapter with explicit BVH/native stand-ins.

These fixtures establish adapter control flow and dictionary preservation, not
Blender collision results, current model clearance or author approval.
"""
from pathlib import Path
import ast
import types
import numpy as np
import contact_separation as separation

OWN=Path(__file__).resolve().parent
LEGACY=OWN.parents[1]/'greeting/greeting_critical_v8.py'


def run():
    tree=ast.parse((OWN/'build_chunk.py').read_text())
    factory=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='critical_evaluate_definition')
    scope=dict(STAGED=OWN.parent/'actor_staged_r43',ast=ast)
    exec(compile(ast.Module(body=[factory],type_ignores=[]),'actual R47 evaluate adapter factory','exec'),scope)
    adapted=scope['critical_evaluate_definition']()
    original=next(n for n in ast.walk(ast.parse(LEGACY.read_text())) if isinstance(n,ast.FunctionDef) and n.name=='evaluate')
    # Remove exactly the inserted negative-proof branch and conditional result
    # publication. The complete remaining original method must be identical.
    stripped=ast.parse(ast.unparse(adapted)).body[0]
    for parent in ast.walk(stripped):
        for _,value in ast.iter_fields(parent):
            if isinstance(value,list):
                value[:]=[n for n in value if not (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='disjoint_bvh_candidates' for t in n.targets)) and not (isinstance(n,ast.If) and ast.unparse(n.test)=='len(points) < 2')]
    assert isinstance(stripped.body[-3],ast.Assign)
    restored=ast.Return(value=stripped.body[-3].value);stripped.body[-3:]=[restored]
    assert ast.dump(stripped,include_attributes=False)==ast.dump(original,include_attributes=False)
    results=[dict(name='complete original critical method AST exact after removing only inserted negative-proof branch',expected_refusal=False)]

    mace='Mace';hands='Hands';body='Body';tri=np.array([[0,1,2]],dtype=np.int32)
    a=np.array([[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]])
    disjoint=np.array([[3.,0.,-1.],[4.,0.,1.],[5.,0.,-1.]])
    crossing=np.array([[-.25,0.,-1.],[.25,0.,1.],[.5,0.,-1.]])
    class Tree:
        count=0;pairs=True;body_pair=False;genuine_pair=False
        @staticmethod
        def FromPolygons(*args,**kwargs):
            obj=Tree();obj.label=(mace,hands,body,'genuine_l','genuine_r')[Tree.count];Tree.count+=1;return obj
        def overlap(self,other):
            if self.label==mace and other.label==hands and Tree.pairs:return [(0,0)]
            if self.label==mace and other.label==body and Tree.body_pair:return [(0,0)]
            if self.label=='genuine_l' and other.label==body and Tree.genuine_pair:return [(0,0)]
            return []
    bpy=types.SimpleNamespace(context=types.SimpleNamespace(evaluated_depsgraph_get=lambda:None),data=types.SimpleNamespace(objects={mace:types.SimpleNamespace(evaluated_get=lambda dg:types.SimpleNamespace(matrix_world=np.eye(4)))}))

    def method(node,prove):
        g=dict(np=np,BVHTree=Tree,bpy=bpy,MACE=mace,HANDS=hands,_r47_prove_disjoint=prove)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'actual original or adapted evaluate','exec'),g)
        return g['evaluate']
    old=method(original,None)
    def execute(fn,points,geometry=disjoint,safe=False,*,pairs=True,body_pair=False,genuine_pair=False):
        Tree.count=0;Tree.pairs=pairs;Tree.body_pair=body_pair;Tree.genuine_pair=genuine_pair
        stats=dict(calls=0,single_point_exact_attempts=0,proved_positive_rescues=0,unproved_preserved=0,exact_seconds=0.,maximum_exact_seconds=0.)
        def point_query(*args):stats['calls']+=1;return points
        point_query.diagnostics=stats
        query=separation.bind_shared_budget(point_query);assert query.diagnostics is stats
        self=types.SimpleNamespace(physical_names=(mace,hands,body),body_names=(body,),triangles={n:tri for n in (mace,hands,body)},intersection_points=query,hand_faces={'l':{0},'r':set()},haft_faces={0},haft_range=[-1,1],boundary_shaft_classification={'fixture':True})
        hold=[]
        self.holding_contact_allowed=lambda *args:(hold.append(args) or safe)
        self.grip_locus=lambda points,inverse:dict(count=len(points))
        row=fn(self,{mace:(a,tri),hands:(geometry,tri),body:(a+10,tri)})
        return row,hold,stats
    def never(*args):raise AssertionError('Negative proof called for resolved positive segment')
    for count in (0,1):
        fn=method(adapted,separation.prove_disjoint)
        row,hold,stats=execute(fn,[np.zeros(3)]*count)
        assert not row['violations'] and not hold and len(row['proved_disjoint_bvh_candidates'])==1
        record=row['proved_disjoint_bvh_candidates'][0]
        assert record['classification']=='strict_disjoint_not_holding' and record['proof']['input_sha256']==separation.input_sha256(a,disjoint)
        assert stats['separation_exact_attempts']==stats['proved_disjoint']==1
        results.append(dict(name=f'unresolved {count}-point BVH candidate removed only by actual exact disjoint proof',expected_refusal=False))
    # Real crossing or unknown/coplanar relation cannot acquire a new exemption.
    for count in (0,1):
        for label,geometry in (('crossing',crossing),('coplanar',a)):
            row,hold,stats=execute(method(adapted,separation.prove_disjoint),[np.zeros(3)]*count,geometry)
            assert row['violations'] and len(hold)==1 and 'proved_disjoint_bvh_candidates' not in row
            assert stats['separation_exact_attempts']==stats['unproved_separation']==1
            results.append(dict(name=f'{label} unresolved {count}-point candidate retains original holding refusal',expected_refusal=False))
    for safe in (False,True):
        points=[np.zeros(3),np.ones(3)]
        new,hold,stats=execute(method(adapted,never),points,safe=safe)
        prior,old_hold,_=execute(old,points,safe=safe)
        assert new==prior and len(hold)==len(old_hold)==1 and not stats['separation_exact_attempts']
        assert bool(new['violations']) is (not safe) and 'proved_disjoint_bvh_candidates' not in new
        results.append(dict(name=f'resolved segment retains original entire dictionary and holding safe={safe}',expected_refusal=False))
    new,_,_=execute(method(adapted,never),[],pairs=False)
    prior,_,_=execute(old,[],pairs=False)
    assert new==prior and 'proved_disjoint_bvh_candidates' not in new
    results.append(dict(name='no-correction critical boundary dictionary exactly original, no empty new field',expected_refusal=False))
    for body_pair,genuine_pair in ((True,False),(False,True)):
        new,_,_=execute(method(adapted,never),[],pairs=False,body_pair=body_pair,genuine_pair=genuine_pair)
        prior,_,_=execute(old,[],pairs=False,body_pair=body_pair,genuine_pair=genuine_pair)
        assert new==prior and new['violations']
        results.append(dict(name=f'original weapon/body and genuine-hand/body gate retained {body_pair}/{genuine_pair}',expected_refusal=False))
    return results
