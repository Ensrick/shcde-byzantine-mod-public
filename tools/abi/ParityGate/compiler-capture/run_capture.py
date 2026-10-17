# ROOT-ONLY SOURCE DRAFT. No action until exact external approval is supplied.
import argparse, base64, hashlib, json, os, re, stat, subprocess, threading, time, types
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr

W = Path(r"C:\Users\danjo\source\repos\shcde-byzantine-mod\_work\bc7-dds-20261012")
HERE = Path(__file__).absolute().parent
SOURCE_ROOT = HERE.parents[3]
ROOT = W / "root-pg2-compact-compiler-input-capture-1"
BUILD = W / "root-pg2-compact-compiler-capture-build-2"
SDK = Path(r"C:\Program Files\dotnet\sdk\9.0.311")
HOST = Path(r"C:\Program Files\dotnet\dotnet.exe")
TARGET = HERE / "CaptureCompilerInputs.targets"
TARGET_SHA = "886eac2e21ff5d9ab82f064f033386d4164b4f67e001a5e82a3b477d13da23de"
CAPTURE_PLAN = TARGET.parent / "ROOT_CAPTURE_PLAN_DATA.json"
CAPTURE_PLAN_SHA = "ccdb2216c096c0cfb1f86a64d4dc9cf1a5476802ee83a9ce0b2a69af125b4522"
ANALYZER_TARGET = SOURCE_ROOT / "tools/abi/ParityGate/ParityGateCaptureNoAnalyzers.targets"
ANALYZER_SHA = "dccf897fb1eec03a8cecded1f7218b2e7c65a4ce48b078423fa7a33dfb8a98ea"
PG_COMMIT = "c7b4745a5d22d7815b1b1fc292e7cec3960d3fb2"
PG_PROJECT = "tools/abi/ParityGate/ParityGate.csproj"
PG_SOURCES = {'tools/abi/ParityGate/ParityGate.csproj': 'fbc0d82cf389170a8d5a3a146c815ceaaeb672719608f44c5719cbc8e0a19f83', 'tools/abi/ParityGate/Program.cs': '2370f06f772265121d4b11617cbf086bc6e9128ac6747c3641ef30410be06f14', 'tools/abi/ParityGate/src/Allowlist.cs': '0ca0482ab48a09e4a69389ff636629296843340603a56bfe90e4f686d0c3cc00', 'tools/abi/ParityGate/src/Compare.cs': '0de414ac4a365bf49f7b72806f73383f36ad09b5909ed5b8a5a28560696321a9', 'tools/abi/ParityGate/src/Decompile.cs': 'cdb2d8a47e0e39acdbffffeb6af16fe133b9931b011f9de56dbeb1b12b04df13', 'tools/abi/ParityGate/src/Il.cs': '2d2f26d32171e6516b8ac82db40ae6041dc994c13d47c9f44c30264f722f3b17', 'tools/abi/ParityGate/src/Inventory.cs': '3bec3974910a9a0df902daf966ed28b189dd5701c348397e8d5925daf55b871f', 'tools/abi/ParityGate/src/InventoryJson.cs': 'c865beb7387f980ca765dee8f94f8d71e33d58927c6a3319a3df6b3d86caf731', 'tools/abi/ParityGate/src/Metadata.cs': '164d773defb81fd525295a93ce0482458d494e00ece73317ecd0ec6302436245', 'tools/abi/ParityGate/src/Naming.cs': 'ee1c2d2878b4d76e6f2524921ba5569a3a2916d6cb0f2aa3407688ed6d36c1a7', 'tools/abi/ParityGate/src/Render.cs': 'dd049fb0b317660855aefac71c5d26a48810ffc709d86a41e4f53d0bfb5acbed', 'tools/abi/ParityGate/src/StackShape.cs': '9cb12b563e2612b458a7c02c156b7ad8f72b3745fac4406bf9939bcccff93253', 'tools/abi/ParityGate/src/TextDiff.cs': 'd450e03ea783de885eaf8ee0c1df926d57226fa45a595381792b5f453650bcc4'}
PG_SOURCE_BYTES = {'tools/abi/ParityGate/ParityGate.csproj': 952, 'tools/abi/ParityGate/Program.cs': 19525, 'tools/abi/ParityGate/src/Allowlist.cs': 40099, 'tools/abi/ParityGate/src/Compare.cs': 10955, 'tools/abi/ParityGate/src/Decompile.cs': 5954, 'tools/abi/ParityGate/src/Il.cs': 8251, 'tools/abi/ParityGate/src/Inventory.cs': 13327, 'tools/abi/ParityGate/src/InventoryJson.cs': 2509, 'tools/abi/ParityGate/src/Metadata.cs': 8454, 'tools/abi/ParityGate/src/Naming.cs': 18134, 'tools/abi/ParityGate/src/Render.cs': 13937, 'tools/abi/ParityGate/src/StackShape.cs': 32248, 'tools/abi/ParityGate/src/TextDiff.cs': 5731}
KERNEL = HERE / "capture_kernel.py"
KERNEL_SHA = "21728ea59be51d2697e63891c1889abcf26d74d2297b2301bb706a1f6f60de79"
MAX_ITEMS, MAX_SIDECAR, MAX_PP, MAX_LOG = 4096, 2**21, 2**24, 2**18


def need(value, message):
    if not value:
        raise ValueError(message)


def error_text(error):
    # Diagnostics are secondary and bounded; hostile __str__/__repr__ may fail.
    try:
        return (type(error).__name__ + ': ' + str(error))[:2048]
    except BaseException:
        return '<error formatting unavailable>'


def note(rows, value):
    # Resource cleanup never depends on successful diagnostic bookkeeping.
    try:
        if len(rows) < MAX_ITEMS + 8:
            rows.append(value)
            return True
    except BaseException:
        pass
    return False


def safe(value):
    p = Path(value)
    need(p.is_absolute() and '..' not in p.parts, 'Absolute lexical path required')
    for q in (*reversed(p.parents), p):
        try:
            s = q.lstat()
        except FileNotFoundError:
            continue
        need(not stat.S_ISLNK(s.st_mode) and not getattr(s, 'st_file_attributes', 0) & 0x400,
             'Reparse ancestry refused: ' + str(q))
    return p


def sha(path):
    with safe(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def ref(path):
    p = safe(path)
    need(p.is_file(), 'Ordinary file required: ' + str(p))
    return {'path': str(p), 'sha256': sha(p), 'bytes': p.stat().st_size}


def check_ref(row):
    current = ref(row['path'])
    need(current == row, 'Exact path/hash/length differs: ' + row['path'])
    return Path(row['path'])


def json_read(path, cap=MAX_SIDECAR):
    p = safe(path)
    need(p.stat().st_size <= cap, 'JSON bound exceeded')
    return json.loads(p.read_bytes())


def write(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    need(len(raw) <= MAX_PP, 'Evidence JSON exceeds16MiB')
    with safe(path).open('xb') as stream:
        stream.write(raw)
    return ref(path)


# Existing pinned transaction.CodecClosure supplies the reviewed Win32 read-share
# kernel. Root must bootstrap this caller/kernel under its outer source locks.
# This wrapper adds finite inventory and independently records every raw close.
class Held:
    def __init__(self, kernel):
        self.k = kernel
        self.active = kernel.CodecClosure()
        self.closed = False

    def add(self, path, expected=None):
        p = safe(path)
        need(len(self.active.files) < MAX_ITEMS or str(p) in self.active.files, 'Held input count bound')
        if expected is not None:
            need(Path(expected['path']) == p, 'Expected path role differs')
        self.active.bind(p, expected['sha256'] if expected else None,
                         expected['bytes'] if expected else None)

    def snapshot(self):
        rows = {}
        for path, (digest, identity) in self.active.files.items():
            need(self.k.codec_file_identity(Path(path)) == identity, 'Held identity drift')
            need(self.k.sha(Path(path)) == digest, 'Held raw-byte drift')
            rows[path] = {'sha256': digest, 'bytes': identity[0], 'identity': list(identity)}
        return rows

    def close(self):
        need(not self.closed, 'Closure already closed')
        errors, raw_results, final = [], [], None
        failed, attempts, records_lost = False, 0, False
        try:
            try:
                final = self.snapshot()
            except BaseException as error:
                failed = True
                records_lost = not note(errors, error_text(error)) or records_lost
        finally:
            # Every owned handle gets its close attempt before any diagnostic
            # operation can fail. No repr/append exception escapes this loop.
            for handle in reversed(self.active.handles):
                attempts += 1
                value = None
                try:
                    value = self.active.kernel.CloseHandle(handle)
                    if type(value) is not int or value != 1:
                        failed = True
                        records_lost = not note(errors, 'CloseHandle did not return typed integer1') or records_lost
                except BaseException as error:
                    failed = True
                    records_lost = not note(errors, error_text(error)) or records_lost
                finally:
                    # Only JSON-safe raw API values are publishable. A failed
                    # record still refuses acceptance and cannot skip a close.
                    recorded = value if type(value) in (int, bool, type(None)) else None
                    records_lost = not note(raw_results, recorded) or records_lost
            try:
                self.active.handles.clear()
            except BaseException as error:
                failed = True
                records_lost = not note(errors, error_text(error)) or records_lost
            self.closed = True
        return {'passed': not failed and not records_lost, 'finalInputs': final,
                'rawCloseResults': raw_results, 'errors': errors,
                'closeAttempts': attempts, 'diagnosticRecordsLost': records_lost}


def phase(name, argv, cwd, env, extra_outputs=()):
    out, err = ROOT / (name + '.stdout'), ROOT / (name + '.stderr')
    start, cause = time.monotonic(), None
    overflow, pump_errors = threading.Event(), []
    child, readers, primary = None, [], None
    teardown_errors, teardown_failed = [], False

    def pump(stream, path):
        try:
            with path.open('xb') as target:
                count = 0
                while True:
                    block = stream.read(4096)
                    if not block:
                        break
                    remaining = MAX_LOG - count
                    target.write(block[:remaining]); count += min(remaining, len(block))
                    if len(block) > remaining:
                        overflow.set(); break
        except BaseException as error:
            overflow.set()
            note(pump_errors, error_text(error))
        finally:
            try:
                stream.close()
            except BaseException as error:
                overflow.set()
                note(pump_errors, error_text(error))

    try:
        # Unbuffered pipes permit finally to close the exact owned endpoints
        # without a BufferedReader lock held by a blocked reader thread.
        child = subprocess.Popen(argv, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, bufsize=0, creationflags=0x08000000)
        for stream, path in ((child.stdout, out), (child.stderr, err)):
            reader = threading.Thread(target=pump, args=(stream, path), daemon=True)
            readers.append(reader)
            reader.start()
        while child.poll() is None:
            if time.monotonic() - start > 85:
                cause = 'phase85s-inner-root90s-required'
            if overflow.is_set():
                cause = 'log256KiB-or-pump-error'
            for p, cap in extra_outputs:
                if p.exists() and p.stat().st_size > cap:
                    cause = 'sidecar-size'
            if cause:
                break
            time.sleep(0.05)
    except BaseException as error:
        primary = error
        raise
    finally:
        # Popen identity only: no process search, PID reuse, or descendant claim.
        # Root's outer owned Job/total/memory/quiescence gates remain mandatory.
        deadline = min(start + 90, time.monotonic() + 5)
        if child is not None:
            running = True
            try:
                running = child.poll() is None
            except BaseException as error:
                teardown_failed = True
                note(teardown_errors, error_text(error))
            if running:
                try:
                    child.kill()
                except BaseException as error:
                    teardown_failed = True
                    note(teardown_errors, error_text(error))
            try:
                child.wait(timeout=max(0, deadline - time.monotonic()))
            except BaseException as error:
                teardown_failed = True
                note(teardown_errors, error_text(error))
        # Let completed children drain their bounded logs before closing pipes.
        # A stuck reader consumes only the shared teardown allowance; endpoints
        # still close unconditionally and outer root Job cleanup remains needed.
        for reader in readers:
            try:
                reader.join(timeout=max(0, deadline - time.monotonic()))
            except BaseException as error:
                teardown_failed = True
                note(teardown_errors, error_text(error))
        if child is not None:
            for attribute in ('stdout', 'stderr'):
                try:
                    stream = getattr(child, attribute, None)
                    if stream is not None:
                        stream.close()
                except BaseException as error:
                    teardown_failed = True
                    note(teardown_errors, error_text(error))
        for reader in readers:
            try:
                if reader.is_alive():
                    teardown_failed = True
                    note(teardown_errors, 'Owned pipe reader remains live; root Job cleanup required')
            except BaseException as error:
                teardown_failed = True
                note(teardown_errors, error_text(error))
        if primary is not None and teardown_failed:
            try:
                primary.add_note('Owned phase teardown also failed; root outer Job cleanup required')
            except BaseException:
                pass
        # An exception already in flight always remains the primary failure.
        if primary is None:
            need(not teardown_failed, 'Owned phase teardown failed; root Job cleanup required')
    need(not pump_errors, 'Owned stream pump failed')
    if overflow.is_set() and cause is None:
        cause = 'log256KiB-or-pump-error'
    need(out.stat().st_size <= MAX_LOG and err.stat().st_size <= MAX_LOG, 'Final log cap exceeded')
    for p, cap in extra_outputs:
        need(not p.exists() or p.stat().st_size <= cap, 'Final sidecar cap exceeded')
    record = {'argv': argv, 'cwd': str(cwd), 'exitCode': child.returncode, 'stopCause': cause,
              'elapsedSeconds': time.monotonic() - start, 'stdout': ref(out), 'stderr': ref(err),
              'environmentSHA256': hashlib.sha256(json.dumps(env,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
              'directChildTeardownPassed': not teardown_failed, 'teardownErrors': teardown_errors,
              'outerJobQuiescenceAcceptancePending': True}
    write(ROOT / (name + '.json'), record)
    need(cause is None and child.returncode == 0 and record['elapsedSeconds'] < 90,
         'Phase failed or exceeded90s including cleanup: ' + name)
    return record


def roundtrip(common, cwd, env):
    # Exercise real MSBuild metadata/Base64, including characters the target
    # cannot safely publish as unescaped line-separated text.
    file_value = str(ROOT / 'probe space;percent%é.cs')
    arg_value = '/reference:"' + file_value + '"'
    escape = lambda value: ''.join('%%%02X' % ord(c) if c in "%$@();'" else c for c in value)
    project = ROOT / 'RoundTrip.proj'
    xml = ('<Project><ItemGroup><F Include=' + quoteattr(escape(file_value)) + '>'
           '<B64>$([MSBuild]::ConvertToBase64(\'%(FullPath)\'))</B64></F>'
           '<A Include=' + quoteattr(escape(arg_value)) + '>'
           '<B64>$([MSBuild]::ConvertToBase64(\'%(Identity)\'))</B64></A></ItemGroup>'
           '<Target Name="Emit"><WriteLinesToFile File=' + quoteattr(str(ROOT / 'roundtrip.files.b64')) +
           ' Lines="@(F-&gt;\'%(B64)\')" Overwrite="false" Encoding="UTF-8"/>'
           '<WriteLinesToFile File=' + quoteattr(str(ROOT / 'roundtrip.args.b64')) +
           ' Lines="@(A-&gt;\'%(B64)\')" Overwrite="false" Encoding="UTF-8"/></Target></Project>')
    project.write_text(xml, encoding='utf-8')
    phase('roundtrip', common[:2] + [str(project), '-t:Emit', '-nologo', '-m:1', '-nr:false'], cwd, env)
    need(sidecar(ROOT / 'roundtrip.files.b64') == [file_value], 'MSBuild FullPath roundtrip differs')
    need(sidecar(ROOT / 'roundtrip.args.b64') == [arg_value], 'MSBuild quoted argument roundtrip differs')
    return {'project': ref(project), 'files': ref(ROOT / 'roundtrip.files.b64'),
            'args': ref(ROOT / 'roundtrip.args.b64'), 'passed': True}


def windows_words(text):
    # Finite Windows quote/backslash tokenization, not shell evaluation.
    need('\x00' not in text, 'NUL argument refused')
    result, token, quoted, i, active = [], [], False, 0, False
    while i < len(text):
        c = text[i]
        if c in ' \t\r\n' and not quoted:
            if active:
                result.append(''.join(token)); token, active = [], False
            i += 1
        elif c == '\\':
            n = 0
            while i < len(text) and text[i] == '\\':
                n += 1; i += 1
            if i < len(text) and text[i] == '"':
                token.extend('\\' * (n // 2))
                if n % 2:
                    token.append('"')
                else:
                    quoted = not quoted
                i += 1
            else:
                token.extend('\\' * n)
            active = True
        elif c == '"':
            need(not (quoted and i + 1 < len(text) and text[i + 1] == '"'),
                 'Doubled-quote response syntax requires explicit root parser review')
            quoted = not quoted; active = True; i += 1
        else:
            token.append(c); active = True; i += 1
    need(not quoted, 'Unterminated compiler/RSP quote')
    if active:
        result.append(''.join(token))
    need(len(result) <= MAX_ITEMS, 'Argument count bound')
    return result


def sidecar(path):
    p = safe(path)
    need(p.stat().st_size <= MAX_SIDECAR, 'Sidecar exceeds2MiB')
    rows = []
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        z = base64.b64decode(line, validate=True)
        need(base64.b64encode(z).decode() == line, 'Noncanonical Base64')
        rows.append(z.decode('utf-8'))
    need(0 < len(rows) <= MAX_ITEMS, 'Empty/oversize sidecar')
    return rows


def absolute(value, cwd):
    p = Path(value)
    return safe(p if p.is_absolute() else cwd / p)



def quoted_generated_embed_rows(arguments,cwd):
    # The one observed SDK /embed file has a comma in its filename. Preserve
    # quote evidence per raw token; never infer it after Windows tokenization.
    generated=BUILD/'obj/Release/net9.0/.NETCoreApp,Version=v9.0.AssemblyAttributes.cs'
    raw_words=[];quoted=[];ordinary_count=0
    for row in arguments:
        words=windows_words(row);position=len(raw_words);raw_words.extend(words)
        need(len(raw_words)<=MAX_ITEMS,'Raw argument count bound')
        if len(words)!=1:
            continue
        word=words[0]
        if word and not word.startswith(('/','-','@')) and absolute(word,cwd)==generated:
            ordinary_count+=1
        if row.startswith('/embed:"') and row.endswith('"') and row.count('"')==2:
            value=row[len('/embed:"'):-1]
            if words==['/embed:'+value] and absolute(value,cwd)==generated and generated.name=='.NETCoreApp,Version=v9.0.AssemblyAttributes.cs':
                quoted.append(position)
    # This fixed exception never authorizes RSP-derived tokens, unquoted copies,
    # duplicate embeds or a file not also present once as an ordinary source.
    allowed=set(quoted) if len(quoted)==1 and ordinary_count==1 and not any(x.startswith('@') for x in raw_words) else set()
    return raw_words,allowed


def compiler_inputs(arguments, cwd):
    files, outputs, analyzers, seen_rsp = set(), set(), [], set()
    def expand(words, depth):
        need(depth <= 8, 'RSP nesting exceeds8')
        result = []
        for word in words:
            if word.startswith('@'):
                p = absolute(word[1:], cwd)
                need(p not in seen_rsp and p.stat().st_size <= MAX_SIDECAR, 'RSP cycle/size')
                seen_rsp.add(p); files.add(p)
                raw = p.read_bytes()
                value = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
                lines = [x for x in value.splitlines() if not x.lstrip().startswith('#')]
                result.extend(expand(windows_words('\n'.join(lines)), depth + 1))
            else:
                result.append(word)
            need(len(result) <= MAX_ITEMS, 'Expanded args exceed4096')
        return result
    raw_words,quoted_generated=quoted_generated_embed_rows(arguments,cwd)
    flattened = expand(raw_words, 0)
    file_switches = {'reference','r','link','l','addmodule','resource','res','linkresource',
                     'analyzer','a','additionalfile','additionalfiles','analyzerconfig','embed',
                     'ruleset','keyfile','win32res','win32icon','win32manifest','sourcelink','appconfig'}
    output_switches = {'out','pdb','refout','doc','errorlog','generatedfilesout'}
    # Only explicitly classified switches are admitted. Unknown options may
    # read files regardless of operand spelling/extension (notably /recurse).
    flag_switches = {'noconfig','nologo','utf8output','fullpaths','errorendlocation'}
    boolean_switches = {'checked','unsafe','optimize','debug','deterministic','publicsign',
                        'delaysign','highentropyva','nostdlib','parallel','reportanalyzer',
                        'refonly','warnaserror'}
    value_switches = {'define','d','nowarn','warn','w','warnaserror','langversion',
                      'target','t','platform','debug','nullable','checksumalgorithm',
                      'pathmap','features','subsystemversion','filealign','baseaddress',
                      'main','m','moduleassemblyname','modulename','instrument','preferreduilang'}
    no_config = False
    for position,word in enumerate(flattened):
        if word.lower() in ('/noconfig','-noconfig'):
            no_config = True
        if not word.startswith(('/', '-')):
            files.add(absolute(word, cwd)); continue
        name, colon, value = word[1:].partition(':'); name = name.lower()
        if name in file_switches:
            need(colon and value and not any(c in value for c in '\r\n'), 'Missing file operand')
            # Only unambiguous one-file forms are admitted. Alias references may
            # have one alias prefix. Comma resource metadata is not a file path.
            if name in ('reference','r','link','l') and '=' in value:
                alias,separator,operand=value.partition('=')
                need(value.count('=')==1 and bool(operand) and
                     re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',alias) is not None,
                     'Only one plain ASCII reference alias with a file is admitted')
                value=operand
            if name in ('resource','res','linkresource'):
                value = value.split(',',1)[0]
            one_prepared_embed=name=='embed' and position in quoted_generated
            need(';' not in value and (',' not in value or one_prepared_embed),
                 'Ambiguous multi-file operand requires root parser revision')
            p = absolute(value, cwd); files.add(p)
            if name in ('analyzer','a'):
                analyzers.append(str(p))
        elif name in output_switches:
            need(colon and value, 'Missing output operand')
            outputs.add(absolute(value.split(',',1)[0], cwd))
        elif name == 'errorreport':
            # Only the observed legacy Csc form; this supplies no file operand.
            need(colon and value == 'prompt', 'Only observed /errorreport:prompt is admitted')
        else:
            stem = name[:-1] if name.endswith(('+','-')) else name
            if colon:
                need(bool(value) and not any(c in value for c in '\r\n') and
                     (name in value_switches or (stem == 'warnaserror' and name != stem)),
                     'Unclassified compiler option refused: ' + word)
            else:
                need(name in flag_switches or name in boolean_switches or
                     (name != stem and stem in boolean_switches),
                     'Unclassified compiler option refused: ' + word)
    if not no_config:
        default = SDK / 'Roslyn/bincore/csc.rsp'
        need(not default.exists(), 'Implicit csc.rsp must be explicitly resolved by root')
    need(len(files) <= MAX_ITEMS, 'Compiler input count')
    return files, outputs, analyzers, flattened


def pp_imports(path):
    need(path.stat().st_size <= MAX_PP, 'PP exceeds16MiB')
    tree = ET.parse(path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    paths = set()
    for node in tree.iter():
        need(not isinstance(node.tag, str) or node.tag.rsplit('}', 1)[-1] != 'Import',
             'Unexpanded PP Import; closure pending')
        if node.tag is ET.Comment:
            for line in (node.text or '').splitlines():
                value = line.strip()
                # Active pp markers are rooted path lines; suffix is irrelevant.
                # Any rooted spelling we cannot resolve safely refuses closure.
                if re.match(r'^(?:[A-Za-z]:|[\\/])', value):
                    marker = safe(value)
                    need(marker.is_file(), 'Active import marker is not an ordinary file')
                    paths.add(marker)
                    need(len(paths) <= MAX_ITEMS, 'Active import count exceeds4096')
    need(paths and TARGET in paths, 'Active import markers missing')
    return paths


def dependency_files(rows, overrides, allowed_rids, rid_exclusions):
    paths = set()
    for row in rows:
        p = check_ref(row['manifest']); paths.add(p)
        data = json_read(p); target = data['runtimeTarget']['name']
        for package, record in data['targets'][target].items():
            for kind in ('runtime','native','resources','runtimeTargets'):
                for asset, metadata in record.get(kind,{}).items():
                    if asset == '_._' or asset.endswith('/_._'):
                        continue
                    key = str(p) + '|' + package + '|' + kind + '|' + asset
                    if kind == 'runtimeTargets' and metadata.get('rid') not in allowed_rids:
                        need(key in rid_exclusions and rid_exclusions[key] == metadata.get('rid'),
                             'Unselected RID asset requires exact root exclusion evidence: ' + key)
                        continue
                    if key in overrides:
                        candidate = safe(overrides[key])
                    else:
                        tail = Path(asset)
                        need(not tail.is_absolute() and '..' not in tail.parts, 'Dependency asset path traversal')
                        options = {safe(Path(row['assetRoot']) / tail), safe(Path(row['assetRoot']) / tail.name)}
                        if kind == 'resources':
                            options.add(safe(Path(row['assetRoot']) / tail.parent.name / tail.name))
                        present = [x for x in options if x.is_file()]
                        need(len(present)==1, 'Dependency asset requires exact root mapping: '+key)
                        candidate = present[0]
                    need(candidate.is_file(), 'Declared dependency missing')
                    paths.add(candidate)
    return paths


def resource_bindings(items, flattened, cwd, expected):
    # Finite actual evaluated-item to Csc-operand join. Unsupported resource
    # transforms fail closed; the project XML is not an exhaustive inventory.
    need(type(items) is list and len(items) <= MAX_ITEMS, 'Prepared EmbeddedResource inventory missing/bound')
    need(type(expected) is list and len(expected) <= MAX_ITEMS,
         'Fresh root evaluated resource expectations required')
    need(bool(items) == bool(expected), 'Empty resource list requires exact root evaluated empty projection')
    descriptors=[];specs=[]
    for item in items:
        need(type(item) is dict and item.get('Type')=='Non-Resx' and item.get('WithCulture')=='false',
             'Only prepared non-culture Non-Resx resources admitted by finite route')
        path=absolute(item['FullPath'],cwd)
        logical=item.get('LogicalName','')
        access=item.get('Access','') or 'public'
        need(type(logical) is str and logical and not any(c in logical for c in ',;\r\n')
             and access in ('public','private'), 'Explicit resource LogicalName/access required')
        spec={'path':str(path),'logicalName':logical,'access':access}
        specs.append(spec)
        descriptors.append({'path':str(path),'logicalName':logical,'access':access,
                            'manifestResourceName':item.get('ManifestResourceName',''),
                            'type':item['Type'],'withCulture':item['WithCulture']})
    key=lambda row:(row['path'],row['logicalName'],row['access'])
    need(all(type(row) is dict and set(row)=={'path','logicalName','access'} for row in expected),
         'Exact root resource expectation descriptor shape required')
    need(len({row['path'] for row in specs})==len(specs)
         and len({row['logicalName'] for row in specs})==len(specs), 'Duplicate prepared resource path/name refused')
    operands=[]
    for word in flattened:
        if not word.startswith(('/','-')):
            continue
        name,colon,value=word[1:].partition(':');name=name.lower()
        need(name!='linkresource', 'Linked resources not admitted by finite embedded-resource route')
        if name not in ('resource','res'):
            continue
        parts=value.split(',')
        need(colon and len(parts) in (2,3) and parts[0] and parts[1]
             and not any(c in value for c in ';\r\n'), 'Unambiguous Csc resource path/name required')
        access=parts[2] if len(parts)==3 else 'public'
        need(access in ('public','private'), 'Csc resource access differs')
        operands.append({'path':str(absolute(parts[0],cwd)),'logicalName':parts[1],'access':access})
    need(sorted(specs,key=key)==sorted(expected,key=key)==sorted(operands,key=key),
         'Actual Csc resource operands do not match every evaluated/expected EmbeddedResource')
    return {'descriptors':sorted(descriptors,key=key),'operands':sorted(operands,key=key)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--approval',type=Path,required=True)
    parser.add_argument('--approval-sha256',required=True);args=parser.parse_args()
    need(os.name=='nt','Windows root caller only')
    need(Path(__file__).absolute()==SOURCE_ROOT/'tools/abi/ParityGate/compiler-capture/run_capture.py',
         'Exact exported repository-layout capture caller path required')
    need(sha(args.approval)==args.approval_sha256,'Exact root approval required')
    approval=json_read(args.approval)
    need(approval['executionApproved'] is True and approval['root']==str(ROOT),'Root approval/fixedroot')
    need(approval['outerOwnedJobRequired'] is True and approval['existingCustomHook'] is not None
         and type(approval['existingCustomHookPresent']) is bool,
         'Root envelope and explicit prior-hook value/presence binding required')
    need(approval['selfSource'] == ref(Path(__file__).absolute()), 'Exact caller source binding required')
    need(not ROOT.exists(),'Fresh nonexistent root required')
    recipe_path=check_ref(approval['projectRecipe']);recipe=json_read(recipe_path)
    need(recipe.get('schema')=='pg2_canonical_capture_project_recipe/1' and
         recipe['sourceCommit']==PG_COMMIT and recipe['projectSource']==PG_PROJECT and
         recipe['sourceFiles']==PG_SOURCES and recipe['sourceLengths']==PG_SOURCE_BYTES,
         'Exact canonical committed PG project and twelve C# source recipe required')
    source_export=json_read(check_ref(recipe['sourceExport']))
    need(source_export.get('schema')=='troop_dds_committed_source_export/1' and
         source_export['sourceCommit']==PG_COMMIT,
         'Genuine actual committed PG export receipt required')
    exports=dict(source_export['sourceBindings'])
    for name,value in source_export.get('extraSourceBindings',{}).items():
        need(name not in exports or exports[name]==value,'Conflicting source export role')
        exports[name]=value
    need(all(exports.get(name)==value for name,value in PG_SOURCES.items()),
         'Actual export raw LF source domain differs from the committed13 source recipe')
    source_root=safe(recipe['sourceRoot']);project=safe(recipe['project']['path'])
    need(project==source_root/PG_PROJECT and recipe['sourcePaths']=={
         name:str(source_root/name) for name in PG_SOURCES}, 'Exact thirteen export path roles')
    need(recipe['project']=={'path':str(project),'sha256':PG_SOURCES[PG_PROJECT],
                            'bytes':PG_SOURCE_BYTES[PG_PROJECT]}, 'Canonical project raw byte binding')
    cwd=safe(recipe['phaseCwd']);need(cwd==project.parent, 'PG phases must run in exported project directory')
    obj=BUILD/'obj';bin_root=BUILD/'bin'
    props=['-p:Configuration=Release',
           '-p:BaseIntermediateOutputPath='+str(obj)+'/',
           '-p:MSBuildProjectExtensionsPath='+str(obj)+'/',
           '-p:IntermediateOutputPath='+str(obj/'Release/net9.0')+'/',
           '-p:BaseOutputPath='+str(bin_root)+'/',
           '-p:OutputPath='+str(bin_root/'Release/net9.0')+'/',
           '-p:Deterministic=true','-p:ContinuousIntegrationBuild=true',
           '-p:DebugType=portable','-p:DebugSymbols=true',
           '-p:UseSharedCompilation=false','-p:EnableNETAnalyzers=false',
           '-p:DdsParityGateCaptureNoAnalyzers=true','-p:SourceRevisionId='+PG_COMMIT]
    need(recipe['globalProperties']==props and recipe['ownedIntermediateRoot']==str(obj) and
         recipe['ownedOutputRoot']==str(bin_root), 'Exact owned PG build globals, no SDK cached output overwrite')
    need(approval['ownedIntermediateRoot']==str(obj) and set(approval['expectedCompilerOutputs'])=={
         str(obj/'Release/net9.0/ParityGate.dll'),str(obj/'Release/net9.0/ParityGate.pdb')},
         'Only exact fresh PG owned intermediate output pair allowed')
    prepared=recipe['preparedInputs']
    need(type(prepared) is dict and 0<len(prepared)<=MAX_ITEMS, 'Finite actual prepared input pins required')
    for name,path in recipe['sourcePaths'].items():
        need(prepared[path]=={'sha256':PG_SOURCES[name],'bytes':PG_SOURCE_BYTES[name]},
             'Prepared compiler source pin must be the exact committed-export byte domain')
    check_ref(recipe['project'])
    need(sha(ANALYZER_TARGET)==ANALYZER_SHA, 'Exact reviewed committed analyzer helper')
    need(sha(TARGET)==TARGET_SHA,'Pinned capture target')
    need(sha(CAPTURE_PLAN)==CAPTURE_PLAN_SHA,'Pinned PG capture plan')
    kernel_ref=approval['nativeKernel'];check_ref(kernel_ref)
    need(kernel_ref == {'path':str(KERNEL),'sha256':KERNEL_SHA,'bytes':194896}, 'Reviewed native kernel only')
    kernel=types.ModuleType('root_compiler_capture_native_kernel');kernel.__file__=kernel_ref['path']
    exec(compile(Path(kernel_ref['path']).read_bytes(),kernel_ref['path'],'exec'),kernel.__dict__)
    ROOT.mkdir();held=Held(kernel);close=None;record={'componentPassed':False,'declaredCompilerInputClosurePassed':False}
    primary_error = None
    check_prior_hook = None
    try:
        for row in (approval['selfSource'],kernel_ref,approval['projectRecipe'],recipe['sourceExport'],
                    {'path':str(ANALYZER_TARGET),'sha256':ANALYZER_SHA,'bytes':1516},
                    {'path':str(TARGET),'sha256':TARGET_SHA,'bytes':2635},ref(args.approval)):
            held.add(Path(row['path']),row)
        held.add(CAPTURE_PLAN,{'path':str(CAPTURE_PLAN),'sha256':CAPTURE_PLAN_SHA,'bytes':8590})
        for name,path in recipe['sourcePaths'].items():
            held.add(Path(path),{'path':path,'sha256':PG_SOURCES[name],'bytes':PG_SOURCE_BYTES[name]})
        record['phaseCwd']=str(cwd);record['projectRecipe']=approval['projectRecipe']
        record['sourceExport']=recipe['sourceExport'];record['sourceCommit']=PG_COMMIT
        need(sha(HOST)=='cbb1746f9b08dd9825129d451d99869e84e9024e62c804dede22c9fb61e0291d','Host pin')
        need(sha(SDK/'Roslyn/bincore/csc.dll')=='9dc221f7b2443b91237465346feb70807a02936a600bdf0b777e28232e2d607a','csc pin')
        need(not any(x.startswith('-p:CustomAfterMicrosoftCSharpTargets=') for x in props), 'Prior hook is joined separately')
        globals_rsp=ROOT/'globals.rsp'
        globals_rsp.write_text('\n'.join(subprocess.list2cmdline([x]) for x in props)+'\n',encoding='utf-8')
        common=[str(HOST),str(SDK/'MSBuild.dll'),str(project),'-nologo','-m:1','-nr:false','-v:quiet','@'+str(globals_rsp)]
        env=dict(os.environ)
        environment_sha=hashlib.sha256(json.dumps(env,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        fingerprint={'expectedAggregateSHA256':approval['inheritedEnvironmentSHA256'],
                     'actualAggregateSHA256':environment_sha,
                     'valueHashEncoding':'UTF-8/surrogatepass','variables':{}}
        record['inheritedEnvironmentFingerprint']=fingerprint
        need(len(env)<=MAX_ITEMS, 'Environment fingerprint item bound exceeded')
        value_hashes={key:hashlib.sha256(value.encode('utf-8','surrogatepass')).hexdigest()
                      for key,value in sorted(env.items())}
        need(len(json.dumps(value_hashes,ensure_ascii=True,separators=(',',':')).encode())<=MAX_LOG,
             'Environment fingerprint byte bound exceeded')
        fingerprint['variables']=value_hashes
        need(environment_sha == approval['inheritedEnvironmentSHA256'], 'Root environment changed')
        env.update(approval['environmentOverrides']);env['MSBUILDDISABLENODEREUSE']='1'
        env['DOTNET_CLI_TELEMETRY_OPTOUT']='1';env['DOTNET_NOLOGO']='1';env['DOTNET_SKIP_FIRST_TIME_EXPERIENCE']='1'
        env['PATH']=str(HOST.parent)+os.pathsep+env.get('PATH','')
        rt = roundtrip(common, cwd, env)
        query='CustomAfterMicrosoftCSharpTargets,NETCoreSdkVersion,MSBuildBinPath,MSBuildToolsPath,RoslynTasksAssembly,CscToolPath,CscToolExe,RoslynTargetsPath,MSBuildProjectExtensionsPath,BaseIntermediateOutputPath,IntermediateOutputPath,BaseOutputPath,OutputPath,AssemblyName,TargetFramework,EnableNETAnalyzers,DdsParityGateCaptureNoAnalyzers'
        phase('properties',common+['-getProperty:'+query],cwd,env)
        actual=json_read(ROOT/'properties.stdout')['Properties']
        need(actual['NETCoreSdkVersion']=='9.0.311','Actual SDK version')
        need(actual['CustomAfterMicrosoftCSharpTargets']==approval['existingCustomHook'],'Existing hook changed')
        need(Path(actual['MSBuildBinPath'])==SDK and Path(actual['MSBuildToolsPath'])==SDK,
             'Actual MSBuild toolset differs')
        need(actual == approval['evaluatedPropertiesExpected'], 'Exact evaluated task/compiler properties required')
        need(actual['AssemblyName']=='ParityGate' and actual['TargetFramework']=='net9.0' and
             actual['EnableNETAnalyzers']=='false' and actual['DdsParityGateCaptureNoAnalyzers']=='true',
             'Actual PG project and explicit analyzer opt-in properties')
        for name,path in {'BaseIntermediateOutputPath':obj,'MSBuildProjectExtensionsPath':obj,
                          'IntermediateOutputPath':obj/'Release/net9.0',
                          'BaseOutputPath':bin_root,'OutputPath':bin_root/'Release/net9.0'}.items():
            need(safe(actual[name])==path, 'Actual evaluated owned PG output path differs: '+name)
        need(actual['RoslynTasksAssembly']=='', 'Unexpected unused RoslynTasksAssembly override')
        need(Path(actual['RoslynTargetsPath'])==SDK/'Roslyn', 'Unexpected Roslyn targets root')
        task_definition_ref={'path':str(SDK/'Microsoft.Common.tasks'),
                             'sha256':'8eda47fe02c33e45ef94907b287a251423310cfedf78d28c4e627c1a9dffb842',
                             'bytes':19646}
        need(approval['cscTaskDefinition']==task_definition_ref, 'Exact SDK task-definition binding required')
        task_definition=check_ref(approval['cscTaskDefinition'])
        held.add(task_definition,approval['cscTaskDefinition'])
        declarations=[x for x in ET.parse(task_definition).getroot().findall('UsingTask')
                      if x.get('TaskName')=='Microsoft.CodeAnalysis.BuildTasks.Csc']
        need(len(declarations)==1 and declarations[0].attrib=={
             'TaskName':'Microsoft.CodeAnalysis.BuildTasks.Csc',
             'AssemblyFile':r'$(RoslynTargetsPath)\Microsoft.Build.Tasks.CodeAnalysis.dll'},
             'Pinned SDK Csc task declaration differs')
        task_assembly=Path(actual['RoslynTargetsPath'])/'Microsoft.Build.Tasks.CodeAnalysis.dll'
        need(check_ref(approval['cscTaskAssembly'])==task_assembly, 'Exact declared Csc task assembly binding required')
        held.add(task_assembly,approval['cscTaskAssembly'])
        record['declaredCscTaskBinding']={'definition':approval['cscTaskDefinition'],
                                        'assembly':approval['cscTaskAssembly'],
                                        'actualLoadedModuleClosureProven':False}
        need(not actual['CscToolPath'] or Path(actual['CscToolPath'])==SDK/'Roslyn/bincore',
             'Csc tool path differs from exact reviewed SDK')
        need(actual['CscToolExe'] in ('','csc.dll'), 'Unexpected Csc executable override')
        chain=ROOT/'OwnedCapture.targets';imports=[]
        old=absolute(approval['existingCustomHook'],project.parent) if approval['existingCustomHook'] else None
        record['priorCustomHookStates']=[]
        def check_prior_hook(stage):
            present=False
            if old is not None:
                safe(old)
                try:
                    info=old.lstat()
                except FileNotFoundError:
                    pass
                else:
                    need(stat.S_ISREG(info.st_mode), 'Prior custom hook must be an ordinary file')
                    present=True
            record['priorCustomHookStates'].append({'stage':stage,'evaluatedValue':approval['existingCustomHook'],
                                                     'path':str(old) if old is not None else None,'present':present})
            need(present is approval['existingCustomHookPresent'], 'Prior custom hook presence changed')
            return present
        if check_prior_hook('initial'):
            held.add(old);imports.append(old)
        imports.extend((ANALYZER_TARGET,TARGET))
        chain.write_text('<Project>'+''.join('<Import Project='+quoteattr(str(p))+'/>' for p in imports)+'</Project>\n',encoding='utf-8')
        hook=['-p:CustomAfterMicrosoftCSharpTargets='+str(chain),'-p:ProvideCommandLineArgs=true',
              '-p:UseSharedCompilation=false','-p:DdsCaptureRoot='+str(ROOT)]
        pp=ROOT/'imports.xml'
        check_prior_hook('preprocess-before')
        phase('preprocess',common+hook+['-p:SkipCompilerExecution=true','-p:DdsCaptureTag=capture','-pp:'+str(pp)],cwd,env,[(pp,MAX_PP)])
        check_prior_hook('preprocess-after')
        phase('capture',common+hook+['-t:PrepareResources,Compile','-p:SkipCompilerExecution=true','-p:DdsCaptureTag=capture','-getItem:Analyzer,EmbeddedResource'],cwd,env,
              [(ROOT/(project.stem+'.capture.files.b64'),MAX_SIDECAR),(ROOT/(project.stem+'.capture.args.b64'),MAX_SIDECAR)])
        check_prior_hook('capture-after')
        def captured(tag):
            prefix=ROOT/(project.stem+'.'+tag)
            argument_rows=sidecar(Path(str(prefix)+'.args.b64'))
            path_rows=sidecar(Path(str(prefix)+'.files.b64'))
            need(not any(word.startswith('@') for row in argument_rows for word in windows_words(row)),
                 'Fixed canonical PG recipe refuses all Csc response operands')
            declared={absolute(x,cwd) for x in path_rows}
            operand_files,outputs,analyzers,flat=compiler_inputs(argument_rows,cwd)
            return argument_rows,declared|operand_files,outputs,analyzers,flat
        cargs,cfiles,outputs,analyzers,flat=captured('capture')
        analyzer_items=json_read(ROOT/'capture.stdout')['Items']['Analyzer']
        need(isinstance(analyzer_items,list) and len(analyzer_items)<=MAX_ITEMS,'Analyzer inventory shape/bound')
        record['capturedAnalyzerInventory']=analyzer_items
        need(not analyzers and not analyzer_items,
             'Analyzer inventory nonempty: generator proof pending; real builds held')
        resource_preread=check_ref(approval['resourceMetadataPreread'])
        need(resource_preread.suffix.lower()=='.json', 'Fresh resource metadata preread JSON required')
        resource_projection=json_read(resource_preread)['Items']['EmbeddedResource']
        held.add(resource_preread,approval['resourceMetadataPreread'])
        resource_items=json_read(ROOT/'capture.stdout')['Items']['EmbeddedResource']
        captured_resources=resource_bindings(resource_items,flat,cwd,approval['expectedEmbeddedResources'])
        need(captured_resources==resource_bindings(resource_projection,flat,cwd,approval['expectedEmbeddedResources']),
             'Actual prepared preread projection differs from captured resources/Csc operands')
        need({Path(row['path']) for row in captured_resources['operands']} <= cfiles,
             'Actual resource operand is absent from captured compiler input union')
        record['resourceMetadataPreread']=approval['resourceMetadataPreread']
        record['capturedEmbeddedResourceItems']=resource_items
        record['capturedResourceBindings']=captured_resources
        need(approval['ridAndTaskDependencyReviewPassed'] is True,
             'RID/task dependency mapping remains pending')
        required_manifests={SDK/'MSBuild.deps.json',SDK/'Roslyn/bincore/csc.deps.json',
                            Path(r'C:\Program Files\dotnet\shared\Microsoft.NETCore.App\9.0.13\Microsoft.NETCore.App.deps.json')}
        need(required_manifests <= {Path(x['manifest']['path']) for x in approval['dependencyManifests']},
             'MSBuild/csc/configured framework manifests required')
        deps=dependency_files(approval['dependencyManifests'],approval['dependencyAssetOverrides'],
                              set(approval['selectedRuntimeRids']),approval['runtimeTargetExclusions'])
        config_inputs={check_ref(x) for x in approval['additionalDeclaredInputs']}
        required_configs={SDK/'MSBuild.runtimeconfig.json',SDK/'Roslyn/bincore/csc.runtimeconfig.json',
                          SDK/'Roslyn/Microsoft.CSharp.Core.targets',task_definition,task_assembly,
                          safe(approval['hostFxrPath']),HOST,SDK/'MSBuild.dll',SDK/'Roslyn/bincore/csc.dll',
                          safe(actual['MSBuildProjectExtensionsPath'])/'project.assets.json',
                          safe(actual['MSBuildProjectExtensionsPath'])/'project.nuget.cache'}
        for p in (SDK/'MSBuild.runtimeconfig.dev.json',SDK/'Roslyn/bincore/csc.runtimeconfig.dev.json'):
            if p.exists():
                required_configs.add(p)
        need(required_configs <= config_inputs, 'Runtime/compiler-task/hostfxr explicit input pins missing')
        for p in (SDK/'MSBuild.runtimeconfig.json',SDK/'Roslyn/bincore/csc.runtimeconfig.json'):
            framework=json_read(p)['runtimeOptions']['framework']
            need(framework=={'name':'Microsoft.NETCore.App','version':'9.0.13'}, 'Configured framework differs')
        expected_outputs={safe(x) for x in approval['expectedCompilerOutputs']}
        primary=[x for x in flat if x.lower().startswith(('/out:','-out:'))]
        need(len(primary)==1,'Actual primary compiler output missing')
        dll=absolute(primary[0].split(':',1)[1],cwd)
        pdb_rows=[x for x in flat if x.lower().startswith(('/pdb:','-pdb:'))]
        pdb=absolute(pdb_rows[0].split(':',1)[1],cwd) if pdb_rows else dll.with_suffix('.pdb')
        need({dll,pdb}==expected_outputs,'Root-bound actual intermediate DLL/PDB differ')
        obj=safe(approval['ownedIntermediateRoot'])
        need(all(x.is_relative_to(obj) for x in outputs|expected_outputs),'Compiler output escapes approved owned obj')
        inputs=cfiles|pp_imports(pp)|deps|config_inputs|{project,TARGET,chain,globals_rsp,HOST,
              SDK/'MSBuild.dll',SDK/'Roslyn/bincore/csc.dll',pp,ROOT/'properties.stdout',
              ROOT/'capture.stdout',ROOT/(project.stem+'.capture.files.b64'),ROOT/(project.stem+'.capture.args.b64')}
        for directory in (project.parent,*project.parents):
            for name in ('global.json','Directory.Build.props','Directory.Build.targets','NuGet.Config'):
                candidate=directory/name
                if candidate.is_file():
                    inputs.add(safe(candidate))
        inputs|={safe(x) for x in prepared}
        expected_rows={str(Path(x['path'])):x for x in approval['additionalDeclaredInputs']}
        expected_rows.update({str(Path(x['manifest']['path'])):x['manifest'] for x in approval['dependencyManifests']})
        need(inputs.isdisjoint(outputs|expected_outputs),'Compiler output overlaps immutable input')
        for p in sorted(inputs,key=str):
            prior=prepared.get(str(p))
            expected=expected_rows.get(str(p))
            if prior:
                original={'path':str(p),'sha256':prior['sha256'],'bytes':prior['bytes']}
                need(expected is None or expected==original, 'Late pin conflicts with exercised input')
                expected=original
            held.add(p,expected)
        for x in approval['additionalDeclaredInputs']:
            held.add(Path(x['path']),x)
        before=held.snapshot();write(ROOT/'INPUTS_BEFORE.json',before)
        builds=[]
        for tag in ('build1','build2'):
            # Exact actual compiler intermediates only. Never remove generated source,
            # prior private bin DLL evidence, assets, project trees or SDK files.
            for p in sorted(expected_outputs,key=str):
                if p.exists():
                    safe(p);need(p.is_file() and p.is_relative_to(obj),'Output deletion boundary');p.unlink()
            check_prior_hook(tag+'-before')
            phase(tag,common+hook+['-t:PrepareResources,Compile','-p:SkipCompilerExecution=false','-p:DdsCaptureTag='+tag,'-getItem:Analyzer,EmbeddedResource'],cwd,env,
                  [(ROOT/(project.stem+'.'+tag+'.files.b64'),MAX_SIDECAR),(ROOT/(project.stem+'.'+tag+'.args.b64'),MAX_SIDECAR)])
            check_prior_hook(tag+'-after')
            a2,f2,o2,an2,flat2=captured(tag)
            need(a2==cargs and f2==cfiles and o2==outputs and flat2==flat and not an2,'Actual Csc args/input union changed')
            build_items=json_read(ROOT/(tag+'.stdout'))['Items']
            need(build_items['Analyzer']==[], 'Actual build Analyzer inventory changed')
            build_resources=resource_bindings(build_items['EmbeddedResource'],flat2,cwd,approval['expectedEmbeddedResources'])
            need(build_resources==captured_resources, 'Prepared resource descriptors/operands changed')
            need(held.snapshot()==before,'Locked input drift')
            builds.append({'tag':tag,'dll':ref(dll),'pdb':ref(pdb)})
        need(builds[0]['dll']==builds[1]['dll'] and builds[0]['pdb']==builds[1]['pdb'],'DLL/PDB determinism differs')
        record.update(componentPassed=True,declaredCompilerInputClosurePassed=True,
                      closureScope='Captured actual Csc file/argument union, active pp import paths and explicitly resolved configured dependencies only',
                      actualCompilerArguments=cargs,fileUnion=sorted(map(str,cfiles)),imports=sorted(map(str,pp_imports(pp))),
                      configuredDependencyFiles=sorted(map(str,deps)),runtimeTargetExclusions=approval['runtimeTargetExclusions'],
                      evaluatedProperties=actual,base64Roundtrip=rt,analyzers=[],builds=builds,inputsBefore=before,
                      evaluatedResourceOperandJoinPassed=True,resourceBindings=captured_resources)
    except BaseException as error:
        primary_error = error
        record['error'] = error_text(error)
    finally:
        try:
            try:
                if check_prior_hook is not None:
                    check_prior_hook('final')
            except BaseException as error:
                if primary_error is None:
                    primary_error=error
                record['error']=error_text(primary_error)
                record['componentPassed']=False;record['declaredCompilerInputClosurePassed']=False
            finally:
                close=held.close();record['closure']=close
            if not close['passed']:
                record['componentPassed']=False;record['declaredCompilerInputClosurePassed']=False
            record.update(outerJobAndProcessQuiescencePending=True,actualLoadedModuleOrOSLoaderClosureProven=False,
                          sourceGeneratorClosureProven=False,wholeCompilerClosureProven=False,
                          wholeSDKClosureProven=False,releaseOrDDSOrInstallAcceptance=False)
            write(ROOT/'RESULT.json',record)
        except BaseException:
            # Failed closing/reporting cannot replace an earlier trial failure.
            if primary_error is not None:
                raise primary_error
            raise
    return 0 if record['componentPassed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
