"""Pinned API decision controls with named Win32/native-call fakes only."""
import ast
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import allocator_cache as cache


class Bridge:
    """No DLL loads or addresses are dereferenced in these tests."""
    def __init__(self, result=0):
        self.handles = {name: (index+1)*0x100000000 for index, name in enumerate(cache.PINS)}
        self.result, self.calls, self.log_status, self.logs = result, [], 0, ["Success: named fake opcode check"]
        self.path_override = self.hash_override = self.export_override = self.iat_override = None
    def module(self, name):
        return self.handles[name], self.path_override or cache.PINS[name]["path"]
    def address(self, handle, symbol):
        name = next(name for name, value in self.handles.items() if value == handle)
        return self.export_override or handle+cache.PINS[name]["exports"][symbol]
    def pointer(self, address):
        for name, symbol, rva in cache.IMPORTS:
            if address == self.handles["blender.exe"]+rva:
                return self.iat_override or self.address(self.handles[name], symbol)
        raise AssertionError("Unexpected arbitrary pointer read")
    def proxy_log(self, address):
        self.calls.append(("proxy_log", address))
        return self.log_status, self.logs
    def command(self, address, command, parameter):
        self.calls.append(("command", address, command, parameter))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def fake_hash(path):
    pin = next(pin for pin in cache.PINS.values() if pin["path"] == path)
    return dict(path=str(path), bytes=pin["bytes"], sha256=pin["sha256"])


class AllocatorTests(unittest.TestCase):
    def test_actual_proxy_reader_uses_char_triple_pointer_and_bounded_borrowed_storage(self):
        c = cache.ctypes
        for count, unterminated in ((0, False), (64, False), (65, False), (1, True)):
            buffers = [(c.c_ubyte*260)(*([120]*260)) if unterminated else c.create_string_buffer(b"Success")
                       for _ in range(count)]
            records = (c.c_void_p*(count+1))(*[c.addressof(buffer) for buffer in buffers], None)
            def callback(triple):
                c.cast(triple, c.POINTER(c.POINTER(c.c_void_p)))[0] = c.cast(records, c.POINTER(c.c_void_p))
                return 0
            factory = lambda address: callback
            with self.subTest(count=count, unterminated=unterminated), \
                    patch.object(c, "CFUNCTYPE", return_value=factory) as signature:
                reader = object.__new__(cache.WindowsModules)
                if count > 64 or unterminated:
                    with self.assertRaisesRegex(RuntimeError, "exceeds"):
                        reader.proxy_log(123)  #123 is never called; Python callback above.
                else:
                    status, lines = reader.proxy_log(123)
                    self.assertEqual(status, 0)
                    self.assertEqual(lines, ["Success"]*count)
                signature.assert_called_once_with(c.c_int, c.POINTER(c.POINTER(c.c_void_p)))

    def test_exact_loaded_modules_exports_and_main_imports_precede_any_cleanup(self):
        bridge = Bridge()
        candidate = cache.AllocatorCache(bridge, hash_file=fake_hash)
        self.assertTrue(candidate.proof["direct_main_allocator_bound"])
        self.assertFalse(candidate.proof["all_process_allocations_proven"])
        self.assertEqual(len(candidate.proof["main_import_bindings"]), 4)
        self.assertEqual([call[0] for call in bridge.calls], ["proxy_log"])

    def test_supported_command_is_exactly_cdecl_int_zero_null_once(self):
        for status in (0, 4):
            bridge = Bridge(status)
            candidate = cache.AllocatorCache(bridge, hash_file=fake_hash)
            result = candidate.clean()
            self.assertTrue(result["accepted"])
            self.assertEqual(result["cleanup_reported"], status == 0)
            self.assertEqual(bridge.calls[-1], ("command", bridge.handles["tbbmalloc.dll"]+33808, 0, None))
            with self.assertRaisesRegex(RuntimeError, "at most one"):
                candidate.clean()
            self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 1)

    def test_error_codes_and_raised_native_boundary_preserve_one_call_rule(self):
        for status in (1, 2, 3, 5, OSError("fake native failure")):
            bridge = Bridge(status)
            candidate = cache.AllocatorCache(bridge, hash_file=fake_hash)
            with self.assertRaises((RuntimeError, OSError)):
                candidate.clean()
            if isinstance(status, int):
                self.assertEqual(candidate.last_command["result"], status)
                self.assertFalse(candidate.last_command["accepted"])
            with self.assertRaisesRegex(RuntimeError, "at most one"):
                candidate.clean()
            self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 1)

    def test_wrong_loaded_path_hash_export_or_iat_refuses_before_command(self):
        for mismatch in ("path", "hash", "export", "iat"):
            bridge = Bridge()
            hashed = fake_hash
            if mismatch == "path":
                bridge.path_override = Path("C:/wrong/tbbmalloc.dll")
            elif mismatch == "hash":
                hashed = lambda path: dict(fake_hash(path), sha256="0"*64)
            elif mismatch == "export":
                bridge.export_override = 123
            else:
                bridge.iat_override = 123
            with self.subTest(mismatch=mismatch), self.assertRaises(RuntimeError):
                cache.AllocatorCache(bridge, hash_file=hashed)
            self.assertFalse(any(call[0] == "command" for call in bridge.calls))

    def test_missing_module_or_export_stays_unsupported_not_dynamically_loaded(self):
        for target in ("module", "address"):
            bridge = Bridge()
            setattr(bridge, target, lambda *args: (_ for _ in ()).throw(RuntimeError("missing loaded export")))
            with self.assertRaisesRegex(RuntimeError, "missing loaded"):
                cache.AllocatorCache(bridge, hash_file=fake_hash)
            self.assertEqual(bridge.calls, [])

    def test_proxy_failure_is_honest_and_does_not_negate_verified_direct_imports(self):
        bridge = Bridge()
        bridge.log_status, bridge.logs = -1, ["Fail: named fake opcode check"]
        candidate = cache.AllocatorCache(bridge, hash_file=fake_hash)
        self.assertFalse(candidate.proof["proxy_log"]["replacement_reported"])
        self.assertTrue(candidate.proof["direct_main_allocator_bound"])
        self.assertFalse(candidate.proof["all_process_allocations_proven"])

    def test_proxy_log_protocol_bounds_refuse_before_allocator_command(self):
        for status, lines in ((7, []), (0, ["x"]*65), (0, ["x"*261])):
            bridge = Bridge()
            bridge.log_status, bridge.logs = status, lines
            with self.assertRaisesRegex(RuntimeError, "proxy log"):
                cache.AllocatorCache(bridge, hash_file=fake_hash)
            self.assertFalse(any(call[0] == "command" for call in bridge.calls))

    def test_fingerprint_streams_actual_file_bytes_without_binary_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"binary.dll"
            data = b"testfile"*100000
            path.write_bytes(data)
            result = cache.fingerprint(path)
            self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(result["bytes"], len(data))

    def test_module_import_has_no_native_calls_or_allocator_modes(self):
        tree = ast.parse(Path(cache.__file__).read_text())
        self.assertFalse(any(isinstance(node, ast.Call) for node in tree.body))
        attributes = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
        self.assertTrue(attributes.isdisjoint({"LoadLibrary", "LoadLibraryW", "scalable_allocation_mode", "SetEnvironmentVariableW"}))
        native = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "WindowsModules")
        calls = [node for node in ast.walk(native) if isinstance(node, ast.Call)]
        conventions = [node for node in calls if isinstance(node.func, ast.Attribute) and node.func.attr == "CFUNCTYPE"]
        self.assertEqual(len(conventions), 2)


if __name__ == "__main__":
    unittest.main()
