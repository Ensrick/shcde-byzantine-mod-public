"""Fresh private build, source/toolchain closure and bounded worker invocation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import stat
import ctypes
import types
import importlib.abc
import importlib.machinery
import importlib.util
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True

if not globals().get('_CAPTURED_STAGE', False):
    _captured = Path(__file__).read_bytes()
    _raw_sha = hashlib.sha256(_captured).hexdigest()
    if Path(__file__).read_bytes() != _captured: raise RuntimeError('Own source changed before captured execution')
    _scope = {'__name__': __name__, '__file__': str(Path(__file__).absolute()), '_CAPTURED_STAGE': True, '_CAPTURED_SELF': _captured, '_RAW_BOOTSTRAP_SHA256': _raw_sha}
    exec(compile(_captured, _scope['__file__'], 'exec', dont_inherit=True), _scope)
    globals().update(_scope)
else:
    def captured_inventory(values):
        return {str(p): {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)} for p, data in sorted(values.items())}

    def capture(paths):
        return {Path(p): Path(p).read_bytes() for p in sorted(set(paths))}

    def own_binding():
        path = absolute(__file__)
        require(sha(path) == hashlib.sha256(_CAPTURED_SELF).hexdigest(), 'Executed wrapper source differs from captured bytes')
        return {'path': str(path), 'rawBootstrapSHA256': _RAW_BOOTSTRAP_SHA256,
                'executedCapturedSHA256': hashlib.sha256(_CAPTURED_SELF).hexdigest()}

    def execute_captured(path, data, name, expected):
        path = absolute(path)
        require(hashlib.sha256(data).hexdigest() == expected and sha(path) == expected, 'Captured module binding differs before execution')
        module = types.ModuleType(name); module.__file__ = str(path)
        module.__dict__.update(_CAPTURED_STAGE=True, _CAPTURED_SELF=data, _RAW_BOOTSTRAP_SHA256=expected)
        exec(compile(data, str(path), 'exec', dont_inherit=True), module.__dict__)
        require(sha(path) == expected, 'Captured module disk changed during execution')
        return module

    class ReadLocks:
        """Windows read-sharing only: deny writes/deletes until the closure completes."""
        def __init__(self, paths):
            require(os.name == 'nt', 'Reviewed Windows file-lock closure required')
            self.handles = []
            self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            self.kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
            self.kernel.CreateFileW.restype = ctypes.c_void_p
            self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]; self.kernel.CloseHandle.restype = ctypes.c_int
            try:
                for path in sorted(set(paths)):
                    handle = self.kernel.CreateFileW(str(absolute(path)), 0x80000000, 1, None, 3, 0x80, None)
                    require(handle not in (None, ctypes.c_void_p(-1).value), 'Read lock refused: ' + str(path))
                    self.handles.append(handle)
            except BaseException:
                self.close(); raise
        def close(self):
            for handle in self.handles: self.kernel.CloseHandle(handle)
            self.handles.clear()
        def __enter__(self): return self
        def __exit__(self, *unused): self.close()

    class CapturedPackageFinder(importlib.abc.MetaPathFinder):
        """Never consumes pyc; every NumPy/Pillow source module uses captured bytes."""
        def __init__(self, roots, captured):
            self.roots = {name: absolute(path) for name, path in roots.items()}
            self.captured = captured
            self.executed = {}
        def find_spec(self, fullname, path=None, target=None):
            top = fullname.split('.')[0]
            if top == 'defusedxml': raise ModuleNotFoundError('Uncaptured optional XML package refused', name=fullname)
            if top not in self.roots:
                spec = importlib.machinery.PathFinder.find_spec(fullname, path)
                if spec is not None and spec.origin not in (None, 'built-in', 'frozen'):
                    origin = absolute(spec.origin)
                    standard = absolute(Path(sys.base_prefix) / 'Lib')
                    extension = absolute(Path(sys.base_prefix) / 'DLLs')
                    if not (origin.is_relative_to(standard) and not origin.is_relative_to(standard / 'site-packages') or origin.is_relative_to(extension)):
                        raise ModuleNotFoundError('Uncaptured external dependency refused: ' + fullname, name=fullname)
                return None
            spec = importlib.machinery.PathFinder.find_spec(fullname, path)
            if spec is None: raise ModuleNotFoundError('Missing captured package module: ' + fullname, name=fullname)
            require(spec.origin is not None, 'Uncaptured package module refused: ' + fullname)
            origin = absolute(spec.origin)
            require(origin.is_relative_to(self.roots[top]) and origin in self.captured, 'Uncaptured package origin refused: ' + fullname)
            require(sha(origin) == hashlib.sha256(self.captured[origin]).hexdigest(), 'Package disk differs before import: ' + fullname)
            if origin.suffix == '.py':
                finder = self
                class Loader(importlib.abc.Loader):
                    def create_module(self, spec): return None
                    def exec_module(self, module):
                        data = finder.captured[origin]
                        require(sha(origin) == hashlib.sha256(data).hexdigest(), 'Package disk differs before captured execution')
                        exec(compile(data, str(origin), 'exec', dont_inherit=True), module.__dict__)
                        require(sha(origin) == hashlib.sha256(data).hexdigest(), 'Package disk changed during captured execution')
                        finder.executed[fullname] = {'path': str(origin), 'executedCapturedSHA256': hashlib.sha256(data).hexdigest()}
                spec.loader = Loader()
            else:
                require(origin.suffix == '.pyd' and isinstance(spec.loader, importlib.machinery.ExtensionFileLoader), 'Unreviewed package loader refused')
            return spec

    def require(value, reason):
        if not value: raise RuntimeError(reason)

    def absolute(value):
        p = Path(value)
        require(p.is_absolute() and '..' not in p.parts, 'Explicit nonescaping absolute path required')
        for q in (p, *p.parents):
            try: info = q.lstat()
            except FileNotFoundError: continue
            require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400, 'Raw reparse ancestry refused')
        return p.resolve()

    def sha(path):
        with Path(path).open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()

    def inventory(paths):
        return {str(p): {'sha256': sha(p), 'bytes': p.stat().st_size} for p in sorted(set(paths))}

    def sources(source):
        files = sorted(p for p in source.iterdir() if p.is_file())
        require(not any(p.is_dir() for p in source.iterdir()), 'Source directory must not contain generated subdirectories')
        require(all(p.suffix in ('.py', '.cs', '.csproj', '.json', '.md') for p in files), 'Unexpected source member')
        require({p.name for p in files} == {'Codec.cs','Program.cs','FastBc7Fitter.csproj','global.json','build.py','controls.py','INTERFACE.md','README.md'}, 'Reviewed eight-file source membership required')
        for p in files: absolute(p)
        return files

    def toolchain(source):
        executable = absolute(shutil.which('dotnet'))
        version = '9.0.311'
        require(json.loads((source / 'global.json').read_text())['sdk']['version'] == version, 'Reviewed SDK9.0.311 required')
        root = executable.parent
        paths = [executable]
        for folder in (root / 'sdk' / version, root / 'shared/Microsoft.NETCore.App/9.0.13', root / 'packs/Microsoft.NETCore.App.Ref/9.0.13', root / 'host/fxr'):
            require(folder.is_dir(), 'Reviewed compiler/runtime/reference directory missing: ' + str(folder))
            paths.extend(p for p in folder.rglob('*') if p.is_file() and p.suffix in ('.dll', '.exe', '.json', '.props', '.targets'))
        return inventory(paths)

    def write(path, value):
        path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    def fresh(root, out, inputs):
        root, out = absolute(root), absolute(out)
        require(not out.exists() and out.is_relative_to(root) and out != root, 'Fresh private descendant output required')
        require(all(not out.is_relative_to(p) and not p.is_relative_to(out) for p in inputs), 'Input/output overlap')
        out.mkdir(parents=True)
        return out

    def build(source, root, out):
        source = absolute(source)
        own = own_binding(); require(absolute(__file__) == source / 'build.py', 'Declared build source differs from executed wrapper')
        out = fresh(root, out, [source])
        source_before = inventory(sources(source)); compiler_before = toolchain(source)
        write(out / 'inputs-before.json', {'source': source_before, 'toolchain': compiler_before})
        original_project = (source / 'FastBc7Fitter.csproj').read_bytes()
        require(hashlib.sha256(original_project).hexdigest() == source_before[str(source / 'FastBc7Fitter.csproj')]['sha256'], 'Project source changed before capture')
        project = ET.fromstring(original_project)
        items = ET.SubElement(project,'ItemGroup')
        for name in ('Codec.cs','Program.cs'): ET.SubElement(items,'Compile',Include=str(source / name))
        build_project = out / 'CapturedBuildInputs.csproj'
        build_project.write_bytes(ET.tostring(project,encoding='utf-8',xml_declaration=True))
        project_before = inventory([build_project])
        command = ['dotnet', 'build', str(build_project), '-c', 'Release', '-nologo', '-v', 'q',
                   '-p:BaseIntermediateOutputPath=' + str(out / 'obj') + '/', '-p:OutputPath=' + str(out / 'bin') + '/',
                   '-p:ImportDirectoryBuildProps=false', '-p:ImportDirectoryBuildTargets=false',
                   '-p:EnableDefaultItems=false',
                   '-p:UseSharedCompilation=false', '-nodeReuse:false', '--disable-build-servers',
                   '--ignore-failed-sources']
        command[0] = str(absolute(shutil.which('dotnet')))
        with ReadLocks([Path(p) for p in compiler_before] + sources(source) + [build_project]):
            require(source_before == inventory(sources(source)) and compiler_before == toolchain(source), 'Source/toolchain changed before execution lock')
            require(project_before == inventory([build_project]), 'Captured project changed before execution lock')
            version = subprocess.check_output([command[0], '--version'], cwd=source, text=True).strip()
            require(version == '9.0.311', 'Actual locked SDK version differs')
            result = subprocess.run(command, cwd=source, capture_output=True, text=True,
                                    env=dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1'))
            require(source_before == inventory(sources(source)) and compiler_before == toolchain(source), 'Locked source/toolchain drift during build')
            require(project_before == inventory([build_project]), 'Locked captured project drift during build')
        (out / 'build.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        require(result.returncode == 0, 'Build failed; log retained')
        after = {'source': inventory(sources(source)), 'toolchain': toolchain(source)}
        require(after == {'source': source_before, 'toolchain': compiler_before}, 'Source/toolchain drift during build')
        binary = out / 'bin/FastBc7Fitter.dll'
        artifacts = inventory(p for p in (out / 'bin').iterdir() if p.is_file())
        receipt = {'schema': 'troop_dds_fast_bc7_build/1', 'passed': True, 'source': str(source),
                   'sourceBefore': source_before, 'sourceAfter': after['source'], 'toolchainBefore': compiler_before,
                   'toolchainAfter': after['toolchain'], 'binary': str(binary), 'binarySHA256': sha(binary), 'artifacts': artifacts,
                   'command': command, 'capturedExplicitCompileProject':project_before, 'compileSourceFiles':['Codec.cs','Program.cs'], 'implicitSourceGlobsEnabled':False, 'executedWrapperSource': own, 'executionClosure': 'Captured wrapper Python bytes; explicit source compile items; read-locked declared source/compiler/runtime files; interpreter/stdlib bootstrap trusted.', 'sourceAndCompilerRuntimeStable': True, 'nugetDependencies': [],
                   'scope': 'Managed owned tiny-block fitter only; no page DDS, game, install or preservation acceptance.'}
        write(out / 'receipt.json', receipt)
        return receipt

    def worker_command(binary, mode, input_path, out):
        return [str(absolute(shutil.which('dotnet'))), 'exec', '--fx-version', '9.0.13', '--roll-forward', 'Disable', str(binary), mode, '--input', str(input_path), '--output', str(out)]

    def run(binary, binary_sha, mode, input_path, out, timeout=300):
        own_binding()
        binary, input_path, out = absolute(binary), absolute(input_path), absolute(out)
        require(sha(binary) == binary_sha and not out.exists(), 'Pinned binary/fresh output required')
        require(mode in ('fit', 'pack', 'decode') and input_path.stat().st_size <= 64 * 1024 * 1024, 'Bounded operation/input required')
        executable = absolute(shutil.which('dotnet'))
        runtime_root = executable.parent
        worker_files = sorted(p for p in binary.parent.iterdir() if p.is_file())
        execution_files = [*worker_files, input_path, absolute(__file__), executable]
        for folder in (runtime_root / 'shared/Microsoft.NETCore.App/9.0.13', runtime_root / 'host/fxr'):
            execution_files.extend(p for p in folder.rglob('*') if p.is_file() and p.suffix in ('.dll', '.exe', '.json'))
        before = inventory(execution_files)
        with ReadLocks(execution_files):
            require(before == inventory(execution_files), 'Runtime/input changed before execution lock')
            require(before[str(binary)]['sha256'] == binary_sha and sha(binary) == binary_sha, 'Pinned binary differs before locked execution')
            result = subprocess.run(worker_command(binary, mode, input_path, out),
                                    capture_output=True, text=True, timeout=timeout,
                                    env=dict(os.environ, DOTNET_ROLL_FORWARD='LatestPatch', DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_TieredCompilation='0'))
            require(before == inventory(execution_files), 'Locked worker runtime/input churn')
        require(result.returncode == 0, 'Worker refused/failed: ' + result.stderr.strip())
        require(before == inventory(execution_files), 'Worker runtime/input/binary churn')
        require(worker_files == sorted(p for p in binary.parent.iterdir() if p.is_file()), 'Worker sidecar membership churn')
        lines = out.read_text(encoding='utf-8').splitlines()
        require(len(lines) >= 3, 'Incomplete worker result')
        header, footer = json.loads(lines[0]), json.loads(lines[-1])
        require(header['schema'] == 'troop_dds_fast_bc7_' + mode + '_results/1' and header['runtimeVersion'] == '9.0.13'
                and (mode != 'fit' or header['jitPolicy'] == '0'), 'Worker schema/runtime/JIT policy differs')
        require(header['inputSHA256'] == footer['inputSHA256'] == sha(input_path) and header['binarySHA256'] == footer['binarySHA256'] == binary_sha,
                'Worker input/binary output binding differs')
        require(footer['schema'] == 'troop_dds_fast_bc7_batch_complete/1' and footer['completed'] == header['records'] == len(lines) - 2,
                'Worker completion/count differs')
        rows = [json.loads(line) for line in lines[1:-1]]
        ids = [row['id'] for row in rows]
        require(len(set(ids)) == len(ids), 'Duplicate worker output identity')
        require(ids == [json.loads(line)['id'] for line in input_path.read_text().splitlines()[1:]], 'Missing/reordered output identity')
        return header, rows, footer

    if __name__ == '__main__':
        ap = argparse.ArgumentParser(); ap.add_argument('--source', type=Path, required=True); ap.add_argument('--root', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
        args = ap.parse_args(); result = build(args.source, args.root, args.out)
        print(json.dumps({'passed': result['passed'], 'binary': result['binary'], 'sha256': result['binarySHA256']}))
