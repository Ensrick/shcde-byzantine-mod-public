"""Proposed committed-source capture seam for the explicit NEW reader only.

The caller first hash-checks/compiles this identical captured factory buffer
against committed source bindings. This factory owns the existing codec closure;
it creates no producer ImmutableInputs, process or independent job framework.
"""
import contextlib
import hashlib
from pathlib import Path
import sys
from types import ModuleType

ORDER = ('closed_prefix', 'prefix_ledger', 'native_reuse', 'continuation_ledger',
         'evidence_capsule', 'complete_gates', 'immutable_inputs',
         'coordinator_support', 'fresh_continuation', 'continuation_parent_contract')


def source_relatives(relative_root):
    return [relative_root + '/release/continuation_reader.py',
            relative_root + '/release/continuation_release_guard.py',
            relative_root + '/release/corpus_native_guard.py',
            *[relative_root + '/release/continuation/' + name + '.py' for name in ORDER]]


def capture(t, source_root, bindings, relative, name, *, register=False, inject=None):
    path = t.secure(source_root, relative)
    expected = bindings[relative]['exportSHA256']
    t.codec_stamp(path, expected)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError('Captured continuation source buffer differs from committed export')
    module = ModuleType(name)
    module.__file__, module.__capturedSourceSHA256 = str(path), expected
    if inject:
        module.__dict__.update(inject)
    if register:
        if name in sys.modules:
            raise RuntimeError('Continuation helper role was imported before captured admission')
        sys.modules[name] = module
    try:
        exec(compile(raw, str(path), 'exec'), module.__dict__)
    except BaseException as primary:
        if register and sys.modules.get(name) is module:
            del sys.modules[name]
        elif register:
            try:
                BaseException.add_note(primary, 'Failed captured module registration ownership changed')
            except BaseException:
                pass
        raise
    return module, {'path': str(path), 'sha256': expected, 'bytes': len(raw)}


@contextlib.contextmanager
def captured_reader(t, source_root, source_bindings, *, expected_fresh_authority=None):
    relative_root = t.REL
    required = source_relatives(relative_root)
    if any(relative not in source_bindings for relative in required):
        raise RuntimeError('Complete committed continuation consumer/helper sources required')
    primary = None
    loaded = {}
    with t.codec_immutable_closure():
        own = relative_root + '/release/continuation_reader.py'
        if globals().get('__capturedSourceSHA256') != source_bindings[own]['exportSHA256']:
            raise RuntimeError('Factory must execute its identical externally captured source buffer')
        t.codec_stamp(Path(__file__), source_bindings[own]['exportSHA256'])
        if any(name in sys.modules for name in ORDER):
            raise RuntimeError('Continuation captured helper roles must begin unimported')
        try:
            rows = {}
            for name in ORDER:
                relative = relative_root + '/release/continuation/' + name + '.py'
                module, row = capture(t, source_root, source_bindings, relative, name, register=True)
                loaded[name], rows[name] = module, row
            guard, _ = capture(t, source_root, source_bindings,
                relative_root + '/release/corpus_native_guard.py',
                'continuation_unchanged_native_guard', inject={'t': t})
            reader, _ = capture(t, source_root, source_bindings,
                relative_root + '/release/continuation_release_guard.py',
                'captured_continuation_release_guard')
            reader.configure(t, guard, loaded, rows, expected_fresh_authority=expected_fresh_authority)
            yield reader
        except BaseException as error:
            primary = error
            raise
        finally:
            changed = False
            for name, module in reversed(list(loaded.items())):
                if sys.modules.get(name) is module:
                    del sys.modules[name]
                else:
                    changed = True
            # capture() removes its own failed registration; any remaining
            # unowned object is drift and must not be silently accepted.
            for name in ORDER:
                if name not in loaded and name in sys.modules:
                    changed = True
            if changed:
                failure = RuntimeError('Captured continuation helper registration ownership changed')
                if primary is None:
                    raise failure
                try:
                    BaseException.add_note(primary, 'Captured helper module cleanup also refused')
                except BaseException:
                    pass
