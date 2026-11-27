"""Run MonoBench in the game's own embedded Mono (no Unity, no game launch), after the icon-bearer pattern.

    py -3 run_game_mono_bench.py --game <game> --assembly bin/Release/net481/MonoBench.exe --art <game>/BepInEx/plugins/HospitallerTest/art --pillow <pillow.json>

Loads MonoBleedingEdge/EmbedRuntime/mono-2.0-bdwgc.dll read-only in this process. Lower this process's priority
yourself (BelowNormal) when the desktop is in use.
"""
import argparse, ctypes, os
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('--game', '--assembly', '--art', '--pillow'):
        ap.add_argument(name, required=True, type=Path)
    a = ap.parse_args()
    game, assembly = a.game.resolve(), a.assembly.resolve()
    runtime = game / 'MonoBleedingEdge/EmbedRuntime'
    managed = game / 'Stronghold Crusader Definitive Edition_Data/Managed'
    keep = os.add_dll_directory(str(runtime))
    # Mono P/Invokes MonoPosixHelper (DeflateStream) with a plain library search: put the embedded runtime on
    # this process's PATH, as the game's own folder layout does for the game process.
    os.environ['PATH'] = str(runtime) + os.pathsep + os.environ.get('PATH', '')
    mono = ctypes.CDLL(str(runtime / 'mono-2.0-bdwgc.dll'))
    mono.mono_set_assemblies_path.argtypes = [ctypes.c_char_p]
    mono.mono_set_dirs.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    mono.mono_jit_init_version.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    mono.mono_jit_init_version.restype = ctypes.c_void_p
    mono.mono_domain_assembly_open.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    mono.mono_domain_assembly_open.restype = ctypes.c_void_p
    mono.mono_jit_exec.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]
    mono.mono_jit_exec.restype = ctypes.c_int
    mono.mono_set_dirs(str(managed).encode(), str(game / 'MonoBleedingEdge/etc').encode())
    mono.mono_set_assemblies_path(os.pathsep.join([str(assembly.parent), str(managed)]).encode())
    domain = mono.mono_jit_init_version(b'hospitaller-mono-bench', b'v4.0.30319')
    if not domain:
        raise RuntimeError('Cannot initialize the embedded Mono.')
    image = mono.mono_domain_assembly_open(domain, str(assembly).encode())
    if not image:
        raise RuntimeError('The embedded Mono cannot load the bench.')
    argv_list = [str(assembly).encode(), str(a.art.resolve()).encode(), str(a.pillow.resolve()).encode()]
    argv = (ctypes.c_char_p * len(argv_list))(*argv_list)
    result = mono.mono_jit_exec(domain, image, len(argv_list), argv)
    del keep
    return result


if __name__ == '__main__':
    raise SystemExit(main())
