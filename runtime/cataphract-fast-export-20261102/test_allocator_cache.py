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


class PressureAllocatorTests(unittest.TestCase):
    def candidate(self, bridge=None, **kwargs):
        return cache.PressureAllocatorCache(bridge or Bridge(), hash_file=fake_hash, **kwargs)

    def test_pressure_reuses_single_verification_and_native_command_for_bounded_calls(self):
        bridge = Bridge()
        candidate = self.candidate(bridge, threshold_bytes=100, max_calls=3)
        proof = candidate.proof
        self.assertEqual((candidate.threshold_bytes, candidate.max_calls, candidate.calls), (100, 3, 0))
        self.assertFalse(candidate.command_attempted)
        self.assertIsNone(candidate.last_command)
        for index, status in enumerate((0, 4, 0), 1):
            bridge.result = status
            result = candidate.clean_released_group(101, released_rasters=True)
            self.assertTrue(result["accepted"])
            self.assertEqual(result["cleanup_reported"], status == 0)
            self.assertEqual(candidate.calls, index)
            self.assertTrue(candidate.command_attempted)
            self.assertIs(candidate.proof, proof)
            self.assertEqual(bridge.calls[-1], ("command", bridge.handles["tbbmalloc.dll"]+33808, 0, None))
        self.assertEqual(sum(call[0] == "proxy_log" for call in bridge.calls), 1)
        self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 3)

    def test_default_policy_is_exact_and_threshold_and_release_gates_skip_without_native_call(self):
        bridge = Bridge()
        candidate = self.candidate(bridge)
        self.assertEqual(candidate.threshold_bytes, 48*2**30//10)
        self.assertEqual(candidate.max_calls, 64)
        for released in (False, None, 0, 1, "true", [], object()):
            with self.subTest(released=released):
                self.assertFalse(candidate.needs_cleanup(candidate.threshold_bytes+1, released_rasters=released))
                self.assertIsNone(candidate.clean_released_group(candidate.threshold_bytes+1, released_rasters=released))
        for private in (0, candidate.threshold_bytes-1, candidate.threshold_bytes):
            self.assertFalse(candidate.needs_cleanup(private, released_rasters=True))
            self.assertIsNone(candidate.clean_released_group(private, released_rasters=True))
        self.assertTrue(candidate.needs_cleanup(candidate.threshold_bytes+1, released_rasters=True))
        self.assertEqual(candidate.calls, 0)
        self.assertFalse(candidate.command_attempted)
        self.assertIsNone(candidate.last_command)
        self.assertEqual([call[0] for call in bridge.calls], ["proxy_log"])

    def test_configuration_refuses_before_any_bridge_or_hash_access(self):
        invalid_positive = (None, False, True, 0, -1, 1.0, "1", [], object())
        cases = [(dict(threshold_bytes=value), "threshold_bytes") for value in invalid_positive]
        cases += [(dict(max_calls=value), "max_calls") for value in invalid_positive]
        cases += [(dict(threshold_bytes=value), "threshold_bytes") for value in (21*2**30//4, 21*2**30//4+1)]
        cases += [(dict(max_calls=65), "max_calls")]
        class NoBindings:
            def __getattr__(self, name):
                raise AssertionError("Configuration must validate before any bridge access: "+name)
        def no_hash(path):
            raise AssertionError("Configuration must validate before hashing")
        for kwargs, field in cases:
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, field):
                cache.PressureAllocatorCache(NoBindings(), hash_file=no_hash, **kwargs)

    def test_private_bytes_are_strict_nonnegative_in_both_gates(self):
        bridge = Bridge()
        candidate = self.candidate(bridge, threshold_bytes=100)
        for private in (None, False, True, -1, 1.0, "101", [], object()):
            for method in (candidate.needs_cleanup, candidate.clean_released_group):
                with self.subTest(private=private, method=method.__name__), self.assertRaisesRegex(ValueError, "private_bytes"):
                    method(private, released_rasters=True)
                with self.assertRaisesRegex(ValueError, "private_bytes"):
                    method(private)  # A missing release proof does not hide invalid measurements.
        self.assertEqual(candidate.calls, 0)
        self.assertEqual([call[0] for call in bridge.calls], ["proxy_log"])

    def test_exact_64_attempt_budget_refuses_pressure_before_command_and_still_skips_unreleased_or_cool(self):
        bridge = Bridge(4)
        candidate = self.candidate(bridge, threshold_bytes=100, max_calls=64)
        for _ in range(64):
            candidate.clean_released_group(101, released_rasters=True)
        self.assertEqual(candidate.calls, 64)
        for method in (candidate.needs_cleanup, candidate.clean_released_group):
            with self.assertRaisesRegex(RuntimeError, "budget"):
                method(101, released_rasters=True)
            self.assertFalse(method(100, released_rasters=True))
            self.assertFalse(method(101))
        self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 64)

    def test_unexpected_results_are_terminal_without_retries(self):
        for status in (1, 2, 3, 5, -1):
            bridge = Bridge(status)
            candidate = self.candidate(bridge, threshold_bytes=100)
            with self.subTest(status=status), self.assertRaisesRegex(RuntimeError, "cleanup failed"):
                candidate.clean_released_group(101, released_rasters=True)
            self.assertEqual(candidate.calls, 1)
            self.assertEqual(candidate.last_command["result"], status)
            self.assertFalse(candidate.last_command["accepted"])
            for method in (candidate.needs_cleanup, candidate.clean_released_group):
                with self.assertRaisesRegex(RuntimeError, "terminal"):
                    method(101, released_rasters=True)
                with self.assertRaisesRegex(RuntimeError, "terminal"):
                    method(0)
            self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 1)

    def test_new_attempt_is_counted_and_clears_last_result_before_native_boundary(self):
        bridge = Bridge()
        candidate = self.candidate(bridge, threshold_bytes=100)
        candidate.clean_released_group(101, released_rasters=True)
        previous = candidate.last_command
        original = bridge.command
        def observe(address, command, parameter):
            self.assertEqual(candidate.calls, 2)
            self.assertIsNone(candidate.last_command)
            self.assertTrue(candidate.command_attempted)
            return original(address, command, parameter)
        bridge.command = observe
        result = candidate.clean_released_group(101, released_rasters=True)
        self.assertIsNot(result, previous)
        self.assertIs(candidate.last_command, result)

    def test_raised_native_boundary_is_terminal_and_cannot_leave_stale_success(self):
        for error in (OSError("fake native failure"), KeyboardInterrupt("fake interrupted command")):
            bridge = Bridge()
            candidate = self.candidate(bridge, threshold_bytes=100)
            candidate.clean_released_group(101, released_rasters=True)
            bridge.result = error
            original = bridge.command
            def raise_boundary(address, command, parameter):
                if isinstance(bridge.result, BaseException) and not isinstance(bridge.result, Exception):
                    bridge.calls.append(("command", address, command, parameter))
                    raise bridge.result
                return original(address, command, parameter)
            bridge.command = raise_boundary
            with self.subTest(error=type(error).__name__), self.assertRaises(type(error)):
                candidate.clean_released_group(101, released_rasters=True)
            self.assertEqual(candidate.calls, 2)
            self.assertTrue(candidate.command_attempted)
            self.assertIsNone(candidate.last_command)
            with self.assertRaisesRegex(RuntimeError, "terminal"):
                candidate.clean_released_group(101, released_rasters=True)
            self.assertEqual(sum(call[0] == "command" for call in bridge.calls), 2)

    def test_pressure_uses_the_same_pin_and_proxy_protocol_refusals_before_command(self):
        for mismatch in ("path", "hash", "export", "iat", "missing", "proxy"):
            bridge = Bridge()
            hashed = fake_hash
            if mismatch == "path":
                bridge.path_override = Path("C:/wrong/tbbmalloc.dll")
            elif mismatch == "hash":
                hashed = lambda path: dict(fake_hash(path), sha256="0"*64)
            elif mismatch == "export":
                bridge.export_override = 123
            elif mismatch == "iat":
                bridge.iat_override = 123
            elif mismatch == "missing":
                bridge.module = lambda name: (_ for _ in ()).throw(RuntimeError("missing module"))
            else:
                bridge.log_status = 7
            with self.subTest(mismatch=mismatch), self.assertRaises(RuntimeError):
                cache.PressureAllocatorCache(bridge, hash_file=hashed)
            self.assertFalse(any(call[0] == "command" for call in bridge.calls))


if __name__ == "__main__":
    unittest.main()
