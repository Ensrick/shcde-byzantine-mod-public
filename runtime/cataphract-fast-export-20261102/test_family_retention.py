"""Actual existing policy/scoped dispatch; fake decoded Image buffer boundary."""
import ast
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('retention_metadata_fixture',HERE/'test_metadata_family_fallback.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
target=base.target
from execution_inputs import git_blob


class Retention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.Family.setUpClass();cls.catalog=base.Family.catalog
        cls.retention_worker_source=git_blob(base.ROOT,'5c5173bdbb3792e8472772b3e797d7f11efc4654',
            'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
        if hashlib.sha256(cls.retention_worker_source).hexdigest()!='f75028f3c37f75072db08cea683373a4f56adab117dbf12b02859d914e8f13ce':
            raise AssertionError('Exact committed retention worker fixture required')

    def setUp(self):
        base.Family.setUp(self)
        path=base.ROOT/'runtime/cataphract-low-memory-pilot-20261029/policy.py'
        spec=importlib.util.spec_from_file_location('owned_retention_policy',path)
        self.policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.policy)
        self.original_factory=self.policy.ScopedImageBuffers

    image=base.Family.image

    def decoded(self,pointer=1,**kwargs):
        image=self.image(pointer,**kwargs);image.has_data=True;image.freed=0
        def free():image.has_data=False;image.freed+=1
        image.buffers_free=free
        return image

    def install(self):
        retained=target.FamilyImageBuffers(self.policy,self.fallback);self.addCleanup(retained.close)
        return retained

    def test_only_validated_family_retains_other_buffers_free_exactly(self):
        retained=self.install();scope=self.policy.ScopedImageBuffers(self.native,self.images)
        family=self.decoded();other=self.decoded(2,name='Other.png')
        scope.release(family);scope.release(other)
        self.assertTrue(family.has_data);self.assertEqual(family.freed,0)
        self.assertFalse(other.has_data);self.assertEqual(other.freed,1);self.assertEqual(scope.released,1)
        report=retained.close()
        self.assertEqual((report['retained_release_calls'],report['unique_retained_image_ids'],report['other_buffers_freed']),(1,1,1))
        self.assertIs(self.policy.ScopedImageBuffers,self.original_factory)
        self.assertEqual(self.fallback.hits,0) # Validation/release observation is not an original-getter hit.

    def test_actual_existing_hash_scope_retains_family_and_restores_wrappers(self):
        retained=self.install();original_hash=self.native.sha_image
        family=self.decoded();other=self.decoded(2,name='Other.png')
        with self.policy.ScopedImageBuffers(self.native,self.images)as scope:
            self.native.sha_image(family);self.native.sha_image(other)
        self.assertIs(self.native.sha_image,original_hash)
        self.assertTrue(family.has_data);self.assertFalse(other.has_data)
        self.assertEqual(scope.report()['clean_buffer_evictions'],1)
        self.assertEqual(self.fallback.hits,1)
        self.assertEqual(retained.close()['other_buffers_freed'],1)

    def test_tenth_id_and_changed_payload_refuse_before_retention(self):
        retained=self.install();scope=self.policy.ScopedImageBuffers(self.native,self.images)
        for pointer in range(1,10):scope.release(self.decoded(pointer))
        tenth=self.decoded(10)
        with self.assertRaisesRegex(RuntimeError,'nine unique'):scope.release(tenth)
        corrupt=self.decoded(1,data=self.data[:-1]+b'!')
        with self.assertRaisesRegex(RuntimeError,'packed bytes'):scope.release(corrupt)
        self.assertEqual(retained.retained_calls,9);self.assertEqual(len(retained.retained_ids),9)
        self.assertEqual(tenth.freed,0);self.assertEqual(corrupt.freed,0)

    def test_foreign_factory_refuses_restores_and_worker_restores_before_finish(self):
        retained=self.install();self.policy.ScopedImageBuffers=lambda *args:None
        with self.assertRaisesRegex(RuntimeError,'factory changed'):retained.check()
        with self.assertRaisesRegex(RuntimeError,'original restored'):retained.close()
        self.assertIs(self.policy.ScopedImageBuffers,self.original_factory)
        self.policy.ScopedImageBuffers=lambda *args:None
        with self.assertRaisesRegex(RuntimeError,'Exact original'):target.FamilyImageBuffers(self.policy,self.fallback)
        self.policy.ScopedImageBuffers=self.original_factory
        tree=ast.parse(self.retention_worker_source)
        calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)]
        close=lambda name:next(n for n in calls if isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)
            and n.func.value.id==name and n.func.attr=='close')
        finish=next(n for n in calls if isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)
            and n.func.value.id=='metadata'and n.func.attr=='finish')
        self.assertLess(close('image_retention').lineno,close('target_getters').lineno)
        self.assertLess(close('target_getters').lineno,finish.lineno)


if __name__=='__main__':unittest.main()
