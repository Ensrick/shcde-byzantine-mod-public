"""Explicit, pinned public oneTBB2021.13 allocator-cache experiment.

No target DLL is loaded, no allocator mode is changed, and importing this module
does not call native code. Only the installed Blender4.4.0 binaries audited in
allocator_cache_source/STATIC_PE.json are supported. Public command0 may release
unused default-pool caches; it cannot guarantee lower commit or finite latency.
"""
import ctypes
import hashlib
from pathlib import Path
import struct
import time

BLENDER = Path("C:/Program Files/Blender Foundation/Blender 4.4")
PINS = {
    "blender.exe": dict(path=BLENDER/"blender.exe", bytes=90247312,
        sha256="fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5", exports={}),
    "tbbmalloc.dll": dict(path=BLENDER/"blender.shared/tbbmalloc.dll", bytes=112640,
        sha256="1f4cc443ec9f6284ff63bc620861b23e63486775fda234e98595a379d3ba14dd",
        exports=dict(scalable_allocation_command=33808, scalable_malloc=30416,
                     scalable_free=30464, scalable_realloc=30832)),
    "tbbmalloc_proxy.dll": dict(path=BLENDER/"blender.shared/tbbmalloc_proxy.dll", bytes=30720,
        sha256="c62c475a8204649983511fd1ba919b2447ed0bba5c4285c1da8602c17c0f7ee8",
        exports=dict(TBB_malloc_replacement_log=7392, __TBB_malloc_proxy=15680)),
    "tbb12.dll": dict(path=BLENDER/"blender.shared/tbb12.dll", bytes=330752,
        sha256="fc254ef48c1f633a1b95926285318012f1bff0d906e3f7ca9ffa785add22c696", exports={})}
IMPORTS = (  # Exact main-executable PE64 IAT RVAs; never guessed heap addresses.
    ("tbbmalloc.dll", "scalable_free", 58018600),
    ("tbbmalloc.dll", "scalable_realloc", 58018608),
    ("tbbmalloc.dll", "scalable_malloc", 58018616),
    ("tbbmalloc_proxy.dll", "__TBB_malloc_proxy", 58018632))
API = "https://github.com/uxlfoundation/oneTBB/blob/v2021.13.0/include/oneapi/tbb/scalable_allocator.h"


def fingerprint(path):
    path = Path(path).resolve(strict=True)
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(64*1024), b""):
            digest.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError("Allocator binary changed during fingerprint")
    return dict(path=str(path), bytes=before.st_size, sha256=digest.hexdigest())


class WindowsModules:
    """Read already-loaded module exports/IAT; invoke only named public APIs."""
    def __init__(self):
        if struct.calcsize("P") != 8:
            raise RuntimeError("Pinned allocator ABI requires Windows AMD64")
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
        self.kernel.GetModuleHandleW.restype = ctypes.c_void_p
        self.kernel.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32]
        self.kernel.GetModuleFileNameW.restype = ctypes.c_uint32
        self.kernel.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        self.kernel.GetProcAddress.restype = ctypes.c_void_p

    def module(self, name):
        handle = self.kernel.GetModuleHandleW(None if name == "blender.exe" else name)
        if not handle:
            raise RuntimeError("Required allocator module is not already loaded: "+name)
        buffer = ctypes.create_unicode_buffer(32768)
        count = self.kernel.GetModuleFileNameW(handle, buffer, len(buffer))
        if not 0 < count < len(buffer):
            raise RuntimeError("Cannot resolve actual loaded allocator path")
        return int(handle), Path(buffer.value)

    def address(self, handle, name):
        result = self.kernel.GetProcAddress(handle, name.encode("ascii"))
        if not result:
            raise RuntimeError("Required public allocator export absent: "+name)
        return int(result)

    def pointer(self, address):
        return ctypes.c_void_p.from_address(address).value

    def proxy_log(self, address):
        # Borrowed null-terminated char**; oneTBB source caps64 records/260chars.
        records = ctypes.POINTER(ctypes.c_void_p)()
        function = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))(address)
        status = int(function(ctypes.byref(records)))
        lines = []
        if records:
            for index in range(65):
                pointer = records[index]
                if not pointer:
                    break
                if index == 64:
                    raise RuntimeError("Public proxy log exceeds64 records")
                raw = bytearray()
                for offset in range(260):
                    byte = ctypes.c_ubyte.from_address(pointer+offset).value
                    if not byte:
                        break
                    raw.append(byte)
                else:
                    raise RuntimeError("Public proxy log exceeds260 bytes per record")
                lines.append(raw.decode("utf-8", errors="replace"))
        return status, lines

    def command(self, address, command, parameter):
        function = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_void_p)(address)
        return int(function(command, parameter))


class AllocatorCache:
    """One opt-in command after exact loaded-binary/export/import proof."""
    def __init__(self, bridge, *, pins=PINS, hash_file=fingerprint):
        self.bridge, self._calls, self.last_command = bridge, 0, None
        self.modules, self.exports = {}, {}
        for name, pin in pins.items():
            handle, actual = bridge.module(name)
            if not handle or Path(actual).resolve() != Path(pin["path"]).resolve():
                raise RuntimeError("Unexpected loaded allocator module path: "+name)
            measured = hash_file(actual)
            if any(measured[key] != pin[key] for key in ("bytes", "sha256")):
                raise RuntimeError("Loaded allocator binary pin mismatch: "+name)
            self.modules[name] = dict(measured, handle=handle, version="4.4.0" if name == "blender.exe" else "2021.13.0")
            for symbol, rva in pin["exports"].items():
                actual_address = bridge.address(handle, symbol)
                if actual_address != handle+rva:
                    raise RuntimeError("Public allocator export/RVA mismatch: "+symbol)
                self.exports[name, symbol] = actual_address
        self.imports = []
        for module, symbol, iat_rva in IMPORTS:
            actual = bridge.pointer(self.modules["blender.exe"]["handle"]+iat_rva)
            expected = self.exports[module, symbol]
            if actual != expected:
                raise RuntimeError("Main Blender allocator IAT binding mismatch: "+symbol)
            self.imports.append(dict(module=module, symbol=symbol, iat_rva=iat_rva, actual_address=actual))
        status, lines = bridge.proxy_log(self.exports["tbbmalloc_proxy.dll", "TBB_malloc_replacement_log"])
        if status not in (0, -1) or len(lines) > 64 or any(len(line) > 260 for line in lines):
            raise RuntimeError("Invalid public allocator proxy log result")
        self.proof = dict(modules=self.modules, main_import_bindings=self.imports,
            proxy_log=dict(status=status, records=lines, replacement_reported=status == 0),
            direct_main_allocator_bound=True, all_process_allocations_proven=False, api_source=API,
            limits="Default oneTBB pool only; proxy log is not an exhaustive allocation trace. No finite call latency or RAM reduction guarantee.")

    @property
    def command_attempted(self):
        return self._calls != 0

    def clean(self):
        if self._calls:
            raise RuntimeError("Finite allocator probe permits at most one cleanup call")
        self._calls += 1  # Never retry a failed or interrupted native command.
        began = time.monotonic()
        result = self.bridge.command(self.exports["tbbmalloc.dll", "scalable_allocation_command"], 0, None)
        self.last_command = dict(command=0, parameter_is_null=True, result=result,
            result_name={0: "TBBMALLOC_OK", 4: "TBBMALLOC_NO_EFFECT"}.get(result, "UNEXPECTED"),
            seconds=time.monotonic()-began, accepted=result in (0, 4), cleanup_reported=result == 0)
        if result not in (0, 4):
            raise RuntimeError("Public allocator cleanup failed: "+repr(self.last_command))
        return self.last_command
