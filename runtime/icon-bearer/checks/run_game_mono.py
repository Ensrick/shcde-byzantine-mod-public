"""Execute the offline managed fixture in the game's embedded Mono, no Unity/game launch.

The fixture supplies Unity/BepInEx hosting and a native hook double, and links
production startup, identity, the entire AttackArt loader and sprite assignment.
This validates the Mono/framework boundary; it does not render GPU pixels.
Run only in a separate console process; embedding runtime lifetime is process-local.
"""
import argparse
import ctypes
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", required=True, type=Path)
    parser.add_argument("--assembly", required=True, type=Path)
    parser.add_argument("--atlas", required=True, type=Path)
    parser.add_argument("--victory-regression", action="store_true")
    parser.add_argument("--cut-clock-regression", action="store_true")
    args = parser.parse_args()
    game, assembly, atlas = args.game.resolve(), args.assembly.resolve(), args.atlas.resolve()
    runtime = game / "MonoBleedingEdge/EmbedRuntime"
    managed = game / "Stronghold Crusader Definitive Edition_Data/Managed"
    search = [assembly.parent, managed, game / "BepInEx/core", game / "BepInEx/plugins/000shcdese"]
    # Keep the directory handle alive for the lifetime of the process.
    dll_directory = os.add_dll_directory(str(runtime))
    mono = ctypes.CDLL(str(runtime / "mono-2.0-bdwgc.dll"))
    mono.mono_set_assemblies_path.argtypes = [ctypes.c_char_p]
    mono.mono_set_dirs.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    mono.mono_jit_init_version.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    mono.mono_jit_init_version.restype = ctypes.c_void_p
    mono.mono_domain_assembly_open.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    mono.mono_domain_assembly_open.restype = ctypes.c_void_p
    mono.mono_jit_exec.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]
    mono.mono_jit_exec.restype = ctypes.c_int
    mono.mono_set_dirs(str(managed).encode(), str(game / "MonoBleedingEdge/etc").encode())
    mono.mono_set_assemblies_path(os.pathsep.join(map(str, search)).encode())
    domain = mono.mono_jit_init_version(b"icon-bearer-offline-startup", b"v4.0.30319")
    if not domain:
        raise RuntimeError("Cannot initialize installed embedded Mono.")
    image = mono.mono_domain_assembly_open(domain, str(assembly).encode())
    if not image:
        raise RuntimeError("Installed embedded Mono cannot load the offline fixture.")
    arguments = [str(assembly).encode(), str(atlas).encode()]
    if args.victory_regression:
        arguments.append(b"--victory-regression")
    if args.cut_clock_regression:
        if args.victory_regression:
            raise ValueError("Use one regression mode per isolated process")
        arguments.append(b"--cut-clock-regression")
    argv = (ctypes.c_char_p * len(arguments))(*arguments)
    result = mono.mono_jit_exec(domain, image, len(arguments), argv)
    if result == 0:
        print("ALL INSTALLED MONO CHECKS PASSED: offline managed fixture executed in installed embedded Mono; no game or GPU process.", flush=True)
    # The isolated process owns the runtime and all resources. Do not alter the
    # already-running game's domain or invoke engine/desktop input APIs.
    del dll_directory
    return result


if __name__ == "__main__":
    raise SystemExit(main())
