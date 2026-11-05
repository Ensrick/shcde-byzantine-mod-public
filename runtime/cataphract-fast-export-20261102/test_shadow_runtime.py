"""Pure closed-package/refusal tests; no Pillow or shadow DLL import here."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import shadow_service as subject


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve();self.here=self.root/'runtime';self.here.mkdir()
        self.package=self.root/'_work/package';(self.package/'PIL').mkdir(parents=True)
        value=b'FAKE PACKAGE NEVER IMPORTED';(self.package/'PIL/__init__.py').write_bytes(value)
        self.lock=dict(schema='cat-shadow-runtime-lock/1',python=[3,12],pillow='12.3.0',numpy='2.3.5',
            interpreter=sys.executable,package_root='_work/package',files=[dict(path='PIL/__init__.py',
                bytes=len(value),sha256=hashlib.sha256(value).hexdigest())])
        raw=json.dumps(self.lock).encode();(self.here/'SHADOW_RUNTIME_LOCK.json').write_bytes(raw)
        self.patches=patch.multiple(subject,ROOT=self.root,HERE=self.here,RUNTIME_LOCK_SHA256=hashlib.sha256(raw).hexdigest())
        self.patches.start();self.addCleanup(self.patches.stop)

    def test_closed_package_spec_is_stdlib_only_and_does_not_change_parent_imports(self):
        before=list(sys.path);pil=sys.modules.get('PIL');value=subject.runtime_spec()
        self.assertEqual(value['pillow'],'12.3.0');self.assertEqual(value['files'],1)
        self.assertEqual(sys.path,before);self.assertIs(sys.modules.get('PIL'),pil)

    def test_changed_package_payload_is_refused_before_native_import(self):
        (self.package/'PIL/__init__.py').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'identity/size|payload changed'):subject.runtime_spec()

    def test_extra_bytecode_cache_is_refused_even_when_B_prevents_writes(self):
        cache=self.package/'PIL/__pycache__';cache.mkdir();(cache/'__init__.cpython-312.pyc').write_bytes(b'fake')
        with self.assertRaisesRegex(ValueError,'census'):subject.runtime_spec()

    def test_foreign_directory_is_refused_before_descending_into_its_subtree(self):
        foreign=self.package/'foreign';foreign.mkdir()
        def bounded_walk(*args,**kwargs):
            yield foreign
            raise AssertionError('Gate must refuse before traversing foreign subtree')
        with patch.object(Path,'rglob',bounded_walk):
            with self.assertRaisesRegex(ValueError,'census directory'):subject.runtime_spec()

    def test_changed_lock_cannot_select_a_different_version_or_package(self):
        path=self.here/'SHADOW_RUNTIME_LOCK.json';path.write_text('{}')
        with self.assertRaisesRegex(ValueError,'lock SHA'):subject.runtime_spec()

    def test_wrong_interpreter_refuses_before_pillow_import_or_path_change(self):
        before=list(sys.path)
        with patch.object(subject.sys,'version_info',(3,99)):
            with self.assertRaisesRegex(ValueError,'CPython3.12'):subject.activate_shadow_runtime()
        self.assertEqual(sys.path,before)

    def test_sitecustomize_preloaded_pillow_is_rejected_without_replacing_modules(self):
        info=dict(python=list(sys.version_info[:2]),interpreter=sys.executable,package_root=str(self.package))
        fake=NS(__file__='foreign/PIL/__init__.py');before=list(sys.path)
        with patch.object(subject,'runtime_spec',return_value=info),patch.dict(sys.modules,PIL=fake):
            with self.assertRaisesRegex(ValueError,'imported before'):subject.activate_shadow_runtime()
            self.assertIs(sys.modules['PIL'],fake)
        self.assertEqual(sys.path,before)


if __name__=='__main__':unittest.main()
