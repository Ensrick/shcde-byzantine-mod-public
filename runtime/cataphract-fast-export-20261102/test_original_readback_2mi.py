"""Bounded metadata/logical-buffer controls; no native renderer or large arrays.

The 2Mi transport uses an allocation ledger, not a real film. FakeJobs models
only public engine callbacks; it cannot establish native owner or GPU quality.
"""
import ast
import builtins
import copy
import gc
import hashlib
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(parent for parent in HERE.parents if (parent/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import numpy as np
import test_cycles_readback as cycle_fixture
import test_pool_readback as pool_fixture
from original_facing_group import OriginalFacingGroupPlanner
from render_catalog import SourceRenderCatalog

def load(name):
    if HERE==FAST:return __import__(name)
    if HERE!=ROOT/'_work/cataphract-fast-export-20261102/original_film_2mi_source':
        raise RuntimeError('Unrecognized original-film readback test location')
    spec=importlib.util.spec_from_file_location('two_mi_'+name,HERE/(name+'.py'))
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module

cycles=load('cycles_readback')
with patch.dict(sys.modules,cycles_readback=cycles):pool=load('pool_readback')
ONE,TWO=2**20,2**21


class Block:
    def __init__(self,owner,size):
        self.owner,self.size=owner,size
        owner.live+=size;owner.peak=max(owner.peak,owner.live)
    def __del__(self):self.owner.live-=self.size


class LogicalArray:
    def __init__(self,owner,count,*,block=None,shape=None):
        self.owner,self.size=owner,count
        self.block=Block(owner,count*4)if block is None else block
        self.shape=(count,)if shape is None else shape
        self.flags=NS(writeable=True)
    @property
    def nbytes(self):return self.size*4
    def reshape(self,shape):return LogicalArray(self.owner,self.size,block=self.block,shape=shape)
    def __getitem__(self,key):
        assert key==slice(None,None,-1)
        return LogicalArray(self.owner,self.size,block=self.block,shape=self.shape)
    def copy(self):return LogicalArray(self.owner,self.size,shape=self.shape)


class FiniteMask:
    def __init__(self,owner,count):self.block=Block(owner,count)
    def all(self):return True


class LogicalNumpy:
    """Accounts live logical field storage; allocates no pixel payload."""
    float32=np.float32
    def __init__(self):self.live=self.peak=0;self.allocations=[]
    def empty(self,count,dtype):
        assert dtype is self.float32
        self.allocations.append(count)
        return LogicalArray(self,count)
    def isfinite(self,array):return FiniteMask(self,array.size)


def logical_result(extent):
    passes={};reads=[]
    for field,name,channels in cycles.PASS_LAYOUT:
        def read(array,channels=channels,name=name):
            assert array.size==extent[0]*extent[1]*channels
            reads.append(name)
        passes[name]=NS(channels=channels,rect=NS(foreach_get=read))
    return NS(resolution_x=extent[0],resolution_y=extent[1],
              layers=[NS(name='OwnedLayer',passes=passes)]),reads


class Tests(unittest.TestCase):
    def setUp(self):
        for fixture,subject in ((cycle_fixture,cycles),(pool_fixture,pool)):
            route=patch.object(fixture,'subject',subject);route.start();self.addCleanup(route.stop)

    def test_default_budget_refusals_precede_result_reads_and_allocations(self):
        ledger=LogicalNumpy()
        for extent,options in (((TWO,1),{}),((TWO+1,1),dict(max_pixels=TWO)),
                               ((True,1),dict(max_pixels=TWO)),((1,1),dict(max_pixels=True)),
                               ((1,1),dict(max_pixels=TWO+1)),((1,1),dict(max_pixels=0))):
            with self.subTest(extent=extent,options=options),self.assertRaises(RuntimeError):
                cycles.read_native_passes(None,extent,'OwnedLayer',ledger,**options)
        self.assertEqual(ledger.allocations,[])
        self.assertEqual(cycles.MAX_PIXELS,ONE)

    def test_explicit_two_mi_fields_keep28_retained_and_bounded_logical_peak(self):
        ledger=LogicalNumpy();result,reads=logical_result((2048,1024))
        fields=cycles.read_native_passes(result,(2048,1024),'OwnedLayer',ledger,max_pixels=TWO)
        self.assertEqual(reads,[row[1]for row in cycles.PASS_LAYOUT])
        self.assertEqual(ledger.allocations,[4*TWO,TWO,TWO,TWO])
        self.assertEqual(sum(value.nbytes for value in fields),28*TWO)
        self.assertEqual(ledger.live,28*TWO)
        self.assertLessEqual(ledger.peak,44*TWO)
        self.assertTrue(all(not value.flags.writeable for value in fields))
        del fields;gc.collect();self.assertEqual(ledger.live,0)

    def test_small_real_fields_are_byte_exact_readonly_top_down_in_both_modes(self):
        for options in ({},dict(max_pixels=TWO)):
            result=cycle_fixture.result_for()
            fields=cycles.read_native_passes(result,(3,2),'OwnedLayer',np,**options)
            for (_,name,channels),actual in zip(cycles.PASS_LAYOUT,fields):
                expected=result.layers[0].passes[name].rect.values[::-1]
                if channels==1:expected=expected[:,:,0]
                self.assertEqual(actual.tobytes(),expected.tobytes())
                self.assertEqual(actual.dtype,np.float32)
                self.assertFalse(actual.flags.writeable)
                self.assertTrue(actual.flags.c_contiguous)
                self.assertFalse(np.shares_memory(actual,expected))

    def test_manager_role_requires_exact_two_mi_before_signature_probe(self):
        fake=cycle_fixture.FakeJobs()
        cases=[dict(max_pixels=TWO),dict(max_pixels=True),dict(max_pixels=TWO+1),
               *(dict(max_pixels=limit,original_facing_groups=True)for limit in (1,ONE,TWO+1,True)),
               *(dict(max_pixels=TWO,original_facing_groups=flag)for flag in (1,0,None,'true'))]
        with patch.object(cycles,'official_signature',side_effect=AssertionError('No official probe before admission')):
            for options in cases:
                with self.subTest(options=options),self.assertRaises(RuntimeError):
                    cycles.CyclesReadback(fake.bpy,np,fake.cycles,fake.scene,fake.layer,**options)
        self.assertEqual(fake.events,[])

    def test_actual_engine_callback_keeps_four_arg_off_and_explicit_bound_on(self):
        original=cycles.read_native_passes
        for on in (False,True):
            fake=cycle_fixture.FakeJobs();calls=[]
            if on:
                def read(result,extent,name,np_module,*,max_pixels):
                    calls.append(max_pixels);return original(result,extent,name,np_module,max_pixels=max_pixels)
            else:
                def read(result,extent,name,np_module):
                    calls.append(None);return original(result,extent,name,np_module)
            options=dict(max_pixels=TWO,original_facing_groups=True)if on else{}
            manager=fake.manager(**options)
            with patch.object(cycles,'read_native_passes',side_effect=read):
                with manager:fields,receipt=manager.render()
            self.assertEqual(calls,[TWO if on else None])
            self.assertEqual(receipt['array_bytes'],6*28)
            self.assertEqual(fake.operator_calls,1)
            self.assertEqual(fake.scene.render.engine,'CYCLES')
            self.assertFalse(fake.registry.get(cycles.ENGINE_ID))
            self.assertTrue(manager.stats()['closed'])

    def test_pool_admission_is_exact_and_precedes_native_import_or_manager(self):
        def full():
            cap,_=pool_fixture.compositor_fixture()
            cap.plan_policy=OriginalFacingGroupPlanner;cap.full_source=True;cap.max_contexts=30;cap.max_pixels=TWO
            cap.render_catalog=SourceRenderCatalog(cap)
            return cap
        for change in (dict(plan_policy=None),dict(plan_policy=object()),dict(full_source=1),
                       dict(max_contexts=True),dict(max_contexts=29),dict(max_pixels=ONE),
                       dict(max_pixels=TWO+1),dict(max_pixels=True),dict(render_catalog=NS()),
                       dict(render_catalog=type('DerivedCatalog',(SourceRenderCatalog,),{})(NS()))):
            cap=full();cap.__dict__.update(change);native_import=builtins.__import__
            def imports(name,*args,**kwargs):
                if name in ('bpy','cycles'):raise AssertionError('No native import before admission')
                return native_import(name,*args,**kwargs)
            with self.subTest(change=change),patch('builtins.__import__',side_effect=imports), \
                 patch.object(pool,'CyclesReadback',side_effect=AssertionError('No manager before admission')):
                with self.assertRaises(RuntimeError):pool.DirectPoolReadback(cap,'pbr2x',lambda:None)
        for on in (False,True):
            cap=full()if on else pool_fixture.compositor_fixture()[0]
            calls=[];bpy=NS(data=NS(filepath='owned-fixture.blend',scenes=[cap.s]))
            if on:
                def manager(*args,max_pixels,pre_close,original_facing_groups):
                    calls.append((max_pixels,original_facing_groups));return NS()
            else:
                def manager(*args,max_pixels,pre_close):calls.append((max_pixels,False));return NS()
            with patch.dict(sys.modules,bpy=bpy,cycles=NS()),patch.object(pool,'CyclesReadback',side_effect=manager):
                backend=pool.DirectPoolReadback(cap,'pbr2x',lambda:None)
            self.assertEqual(calls,[(TWO,True)if on else(1024,False)])
            self.assertFalse(backend.entered)

    def test_existing_owner_lifecycle_and_field_loop_ast_are_unchanged(self):
        expected=UNCHANGED_METHODS
        for module,class_name in ((cycles,'CyclesReadback'),(pool,'DirectPoolReadback')):
            tree=ast.parse(Path(module.__file__).read_bytes())
            klass=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name==class_name)
            methods={node.name:node for node in klass.body if isinstance(node,ast.FunctionDef)}
            for name,digest in expected[class_name].items():self.assertEqual(ast_sha(methods[name]),digest,name)
            if class_name=='CyclesReadback':
                callback=copy.deepcopy(methods['_make_type'])
                engine=next(n for n in callback.body if isinstance(n,ast.ClassDef))
                finish=next(n for n in engine.body if getattr(n,'name',None)=='render_frame_finish')
                body=finish.body[0].body
                options=[n for n in body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='options'for t in n.targets)]
                self.assertEqual(len(options),1);body.remove(options[0])
                delivery=next(n for n in body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Attribute)and t.attr=='_fields'for t in n.targets))
                self.assertEqual(len(delivery.value.keywords),1);delivery.value.keywords=[]
                self.assertEqual(ast_sha(callback),'ed0a952cdca9b7f6145c163ce391a166a56c23e7f1e43968e75517c5ec7f5ea9')
                reader=next(n for n in tree.body if getattr(n,'name',None)=='read_native_passes')
                loop=next(n for n in reader.body if isinstance(n,ast.For))
                self.assertEqual(ast_sha(loop),'37f4ad07deb35f48958cd55967a931a59b4149e65793008d076926708d29c3a4')
            else:
                signature=next(n for n in tree.body if getattr(n,'name',None)=='compositor_signature')
                self.assertEqual(ast_sha(signature),'882ec234a3bf4117584d74f816e1090e0c66365528e5631a401c1d5672fa31e3')


def ast_sha(node):return hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest()


UNCHANGED_METHODS = {
    "CyclesReadback": {
        "_postprocess_flag": "284c63343bc83a9728e886741136fa5b5717d16b847b39d280b5950888caf98f",
        "_check": "f53862c22c794d2e12fb73342c31f3e7b9619fc6e6ad6724fd245a264b7c809b",
        "_instance_postprocess": "3d06a4eaf38e4629a64f6b5032b25447e783a6381358bf0072d35dbcbfa887b0",
        "_release": "2e5e8447656dc615bc3b594b07d0637fb7cff7973052cc44f35a29117473dd2e",
        "_record_error": "d16c54b6753b1238961ce328375bc9cbcd0461a16256dc03f4159700c1fef1f2",
        "__enter__": "9f5d0d5f43a1553b2b3e57d7866ff7d72bf8a2759afd5fe1c9c10a1ee1f56fda",
        "render": "09de51a2bc68481885f3a829a7fd803540eb903dc74c77c5507869eaaf1aa75f",
        "stats": "d94fdfac6554efbcea03cc000b9569cf9e05bab315aee130a6e91c553f529fe9",
        "close": "ba9b945dc504dc6359fbe53db5f54ac8237a9b31971e641be869a323d382660a",
        "__exit__": "784c026a35c12014b5302d685f97a7a3e499b84acd1d016cc2566b9614523dfb"
    },
    "DirectPoolReadback": {
        "_current": "0a5d5004e62b4301b1acb53809437fb7dddda8acf7dbe47f024125d8ec0a3b6a",
        "_pre_close": "469b3f9a7d41011a06f5721d57586ce50183f6f26e364194d8af70f82544335b",
        "__enter__": "8952a0681acaf10105a5fa78a91ab3ea425788fa49ef9943d7f0699a9969e9dd",
        "validate": "84ad518aece599302f8d40954bffe490ae3190a65ce9ba9b28340efa3be715b0",
        "render": "6d17d29e0faf167116d8809888c6e65afb33052948bcd9d0057b027ad3be20cf",
        "close": "6743861664bdcbafc407a97b7500c28517936194e85630683d2b4a6b521d7c27",
        "__exit__": "0cd33b6b5cbfb6c4ac6b0cba7bf8bd6a33ad268c488f61211eab84ecbd323630"
    }
}


if __name__=='__main__':unittest.main()
