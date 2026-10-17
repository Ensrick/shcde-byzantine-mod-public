"""Thin audited use of source69 CodecClosure; no process APIs.

The root controller must first capture/load the exact pinned module bytes under
its own existing input locks. This object then owns separate immutable locks for
the continuation transaction and records every actual CloseHandle result.
"""
import ctypes
import json
import os
import stat
import threading
from pathlib import Path
from closed_prefix import require, ref, path_key, digest, relative


class ImmutableInputs:
    def __init__(self, guard, rows):
        self.guard, self.t = guard, guard.t
        require(self.t._codec_closure is None, 'fresh private native guard/transaction modules required')
        self.rows = {path_key(ref(row)['path']): row for row in rows}
        require(len(self.rows) == len(rows), 'immutable input path collision')
        self.active = self.t.CodecClosure()
        self.closed, self.result = False, None
        self.t._codec_closure = self.active
        try:
            for row in rows:
                self.active.bind(Path(row['path']), row['sha256'], row['bytes'])
        except BaseException:
            self.close()
            raise

    def fingerprint(self, path):
        key = path_key(path)
        require(not self.closed and key in self.rows, 'input not in exact held admission inventory')
        row = self.rows[key]
        return self.active.bind(Path(row['path']), row['sha256'], row['bytes'])[0]

    def length(self, path):
        self.fingerprint(path)
        return self.rows[path_key(path)]['bytes']

    def reference(self, path):
        self.fingerprint(path)
        return self.rows[path_key(path)]

    def bytes(self, path):
        self.fingerprint(path)
        return Path(self.rows[path_key(path)]['path']).read_bytes()

    def read(self, row):
        ref(row)
        require(self.fingerprint(row['path']) == row['sha256'] and self.length(row['path']) == row['bytes'],
                'reference differs from exact held pin')
        return self.t.codec_read(Path(row['path']))

    def close(self):
        if self.closed:
            return self.result
        errors, records, close_results = [], {}, []
        try:
            for name, (sha, identity) in self.active.files.items():
                try:
                    path = Path(name)
                    readonly = getattr(self, 'readonly_history', None)
                    leased = (readonly is not None and not readonly.closed
                        and name in readonly._leased_files)
                    current_identity = readonly._selected_identity if leased else self.t.codec_file_identity
                    after = current_identity(path)
                    actual = self.t.sha(path)
                    require(after == identity == current_identity(path) and actual == sha,
                            'actual closing byte/file identity drift')
                    records[name] = {'sha256': sha, 'bytes': identity[0], 'before': list(identity),
                                     'after': list(after), 'actualClosingSHA256': actual}
                except BaseException as error:
                    errors.append({'path': name, 'error': repr(error)})
        finally:
            readonly = getattr(self, 'readonly_history', None)
            history_result, history_failed = None, False
            if readonly is not None:
                try:
                    history_result = readonly.close()
                    history_failed = history_result.get('passed') is not True
                except BaseException:
                    history_failed = True
            # Optional cleanup diagnostics cannot skip the original file closes.
            for handle in reversed(self.active.handles):
                try:
                    result = int(self.active.kernel.CloseHandle(handle))
                    close_results.append(result)
                    if result != 1:
                        errors.append({'error': 'CloseHandle did not return 1'})
                except BaseException as error:
                    close_results.append(None)
                    errors.append({'error': 'CloseHandle raised: ' + repr(error)})
            self.active.handles.clear()
            if self.t._codec_closure is self.active:
                self.t._codec_closure = None
            else:
                errors.append({'error': 'immutable closure ownership changed'})
            self.closed = True
        self.result = {'schema': 'troop_dds_continuation_input_closure/1', 'passed': not errors and not history_failed,
            'declaredInputCount': len(self.rows), 'actualHeldFileCount': len(self.active.files),
            'actualClosingByteReadback': True, 'actualBeforeAfterRecords': records,
            'recordDigestSHA256': digest(records), 'closeHandleResults': close_results, 'errors': errors,
            **({'readOnlyHistoryInputClosure': history_result, 'readonlyHistoryCleanupFailed': history_failed} if readonly is not None else {}),
            'limitsScope': 'existing root-owned job/deadline/memory envelope; no own process launcher'}
        return self.result


class _HistoryFileId(ctypes.Structure):
    _fields_ = [('volume', ctypes.c_uint64), ('fileId', ctypes.c_ubyte * 16)]


def _history_unique(pairs):
    value = {}
    for key, row in pairs:
        require(key not in value, 'Duplicate readonly history metadata key')
        value[key] = row
    return value


def _history_document(pins, row):
    ref(row)
    require(0 < row['bytes'] <= 16 * 1024 ** 2 and pins.length(row['path']) == row['bytes'],
            'Readonly history metadata16MiB bound/exact held pin required')
    raw = pins.bytes(row['path'])
    require(len(raw) == row['bytes'], 'Observed readonly metadata length differs')
    def nonfinite(value):
        raise ValueError('Nonfinite readonly history metadata')
    value = json.loads(raw, object_pairs_hook=_history_unique, parse_constant=nonfinite)
    require(type(value) is dict, 'Readonly history metadata object required')
    return value


class ReadOnlyHistory:
    """A separately typed external immutable INPUT, never an output/cache owner.

    All names and actual identities come from a future closed Root verification.
    File bytes are independently protected by the existing immutable pin closure.
    This object adds full128 handle IDs, directory/ancestor delete-deny leases,
    exact before/end membership, and separately typed raw CloseHandle results.
    It has no create, copy, link, rename, delete, resource or process API.
    """
    def __init__(self, pins, manifest, expected):
        self.pins, self.t, self.manifest = pins, pins.t, manifest
        self.handles, self.errors, self.close_results = [], [], []
        self._leased_parents, self._leased_files = {}, {}
        self.closed, self.result, self.recording_failed = False, None, False
        self.pid, self.thread = os.getpid(), threading.get_ident()
        self.spec_ref = ref(manifest['readOnlyHistoryInput'])
        spec = _history_document(pins, self.spec_ref)
        require(set(spec) == {'schema', 'reuseApproved', 'historicalOutput', 'reusedHistoryRoot',
            'ownerOutput', 'historyId', 'prefixJobs', 'sourceCommit', 'recipeSHA256', 'ledger',
            'checkpoint', 'files', 'directories', 'evidence'}, 'Exact readonly history input schema keys')
        require(spec['schema'] == 'troop_dds_readonly_history_input/1' and spec['reuseApproved'] is True
            and spec['historicalOutput'] == manifest['historicalOutput']
            and spec['historyId'] == manifest['historyId'] and spec['prefixJobs'] == manifest['prefixJobs'] == 139
            and spec['sourceCommit'] == manifest['baseSourceCommit']
            and spec['recipeSHA256'] == manifest['baseRecipeSHA256']
            and spec['ledger'] == manifest['ledger'] and spec['checkpoint'] == manifest['checkpoint'],
            'Readonly tree cannot replace original139/C4/source69 authorities')
        self.root = Path(spec['reusedHistoryRoot']); fresh = path_key(manifest['freshOutput'])
        root = path_key(self.root); owner = path_key(spec['ownerOutput'])
        require(root == owner + '/history/' + manifest['historyId'] and root != fresh
            and not root.startswith(fresh + '/') and not fresh.startswith(root + '/')
            and root != path_key(manifest['historicalOutput']), 'Readonly input/owner/fresh path separation differs')
        require(type(expected) is dict and 0 < len(expected) <= 100000
            and type(spec['files']) is dict and set(spec['files']) == set(expected),
            'Exact original retained relative membership required')
        self.files, self.directories, self.source_expected = spec['files'], spec['directories'], expected
        tuples = {}
        needed_dirs = {'.'}
        for name, row in self.files.items():
            relative(name)
            require(set(row) == {'sha256', 'bytes', 'identity'} and type(row['bytes']) is int
                and row['sha256'] == expected[name]['sha256'] and row['bytes'] == expected[name]['bytes'],
                'Readonly copied bytes differ from actual original settled member')
            self._valid_identity(row['identity'])
            tuples[name] = {'sha256': row['sha256'], 'bytes': row['bytes']}
            for parent in Path(name).parents:
                needed_dirs.add(parent.as_posix())
            actual = self.root.joinpath(*name.split('/'))
            held = pins.reference(actual)
            require(held == {'path': str(actual), **tuples[name]}, 'Readonly file absent from exact protected pin inventory')
        require(type(self.directories) is dict and set(self.directories) == needed_dirs,
                'Readonly directories must be exact file-parent closure, no empty extras')
        for row in self.directories.values():
            self._valid_identity(row)
        self.tuple_digest = digest(tuples)
        self.identity_digest = digest({'files': self.files, 'directories': self.directories})
        self._evidence(spec)
        self.spec, self.before, self.after = spec, None, None
        self.kernel = pins.active.kernel
        self.kernel.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        self.kernel.GetFileInformationByHandleEx.restype = ctypes.c_int
        require(os.name == 'nt' and getattr(pins, 'readonly_history', None) is None,
                'One genuine Windows readonly history lifetime required')
        # Attach before first acquisition so existing coordinate finally owns cleanup.
        pins.readonly_history = self
        try:
            ancestors = list(reversed(self.root.parents))
            for path in ancestors:
                self._hold(path, True, None, ancestor=True)
            for name in sorted(self.directories, key=lambda x: (len(Path(x).parts), x)):
                self._hold(self.root if name == '.' else self.root.joinpath(*name.split('/')),
                           True, self.directories[name])
            for name, row in self.files.items():
                self._hold(self.root.joinpath(*name.split('/')), False, row['identity'])
                require(self._selected_tuple(self.root.joinpath(*name.split('/')))
                    == {'sha256': row['sha256'], 'bytes': row['bytes']}, 'Readonly actual held tuple differs')
            self.before = self._inventory()
        except BaseException:
            try:
                self.close()
            except BaseException:
                pass
            raise

    @staticmethod
    def _valid_identity(row):
        require(type(row) is dict and set(row) == {'stat', 'volumeSerialNumber', 'fileId128'}
            and type(row['stat']) is list and len(row['stat']) == 8
            and all(type(v) is int and v >= 0 for v in row['stat'])
            and type(row['volumeSerialNumber']) is int and 0 <= row['volumeSerialNumber'] < 2 ** 64
            and type(row['fileId128']) is int and 0 <= row['fileId128'] < 2 ** 128,
            'Actual full128/stat identity required')

    def _evidence(self, spec):
        rows = spec['evidence']
        require(type(rows) is dict and set(rows) == {'ownerClosure', 'sameFilesVerification', 'independentReview'},
                'Three actual closed readonly evidence roles required')
        owner, verify, review = [_history_document(self.pins, rows[name]) for name in
            ('ownerClosure', 'sameFilesVerification', 'independentReview')]
        require(rows['ownerClosure']['sha256'] == '3ada9704aeff273fc275ad3363789151543a78dfc7eee99d3b73bd10a4edec0e'
            and rows['ownerClosure']['bytes'] == 5860
            and owner['schema'] == 'root7_closed_failed_run_component_observations/1'
            and owner['fullCorpusAccepted'] is False and owner['fullRunPassed'] is False
            and owner['copyReuseAccepted'] is False and owner['completedJobs'] == 0
            and owner['rootObservedAllFourActorPidsAbsent'] is True
            and type(owner['actorPids']) is list and len(owner['actorPids']) == len(set(owner['actorPids'])) == 4
            and all(type(v) is int and v > 0 for v in owner['actorPids'])
            and owner['knownSubjectSupervisorObserverExitCodes'] == [1, 1, 1]
            and owner['failedSubjectJobZero']['passed'] is True
            and type(owner['failedSubjectJobZero']['observedActiveProcesses']) is int
            and owner['failedSubjectJobZero']['observedActiveProcesses'] == 0
            and path_key(Path(owner['reports']['corpusRed']['path']).parent) == path_key(spec['ownerOutput']),
            'Exact actual closed failedROOT7 component readback required; no run or copy acceptance')
        for name in ('observerCleanup', 'supervisorCleanup'):
            close = owner['closedSourceHandleObservations'][name]
            require(close['handleAuditPassed'] is True and close['closureComplete'] is True
                and close['acquiredCount'] == close['closedCount'] == 11543
                and close['allRawClosesTypedIntegerOne'] is True and close['inputMapsExactlyEqual'] is True
                and close['inputCount'] == 11539 and close['timerStoppedAndJoined'] is True,
                'Original actual source-handle closure scope differs')
        # Source closure is qualification only. Actual copied files receive their
        # own new native leases and full byte/tuple comparison below.
        for row in owner['reports'].values():
            ref(row)  # Named raw provenance; no giant cleanup or payload reread.
        require(verify['schema'] == 'troop_dds_readonly_history_file_verification/1'
            and verify['ownerClosure'] == rows['ownerClosure']
            and verify['historicalOutput'] == spec['historicalOutput']
            and verify['reusedHistoryRoot'] == spec['reusedHistoryRoot']
            and verify['ledger'] == spec['ledger'] and verify['checkpoint'] == spec['checkpoint']
            and verify['sourceCommit'] == spec['sourceCommit'] and verify['recipeSHA256'] == spec['recipeSHA256']
            and verify['originalFileTuplesDigest'] == verify['reusedFileTuplesDigest'] == self.tuple_digest
            and verify['filesBefore'] == verify['filesAfter'] == self.files
            and verify['directoriesBefore'] == verify['directoriesAfter'] == self.directories
            and verify['allStreamsClosed'] is True and type(verify['handleAcquisitions']) is int
            and verify['handleAcquisitions'] >= len(self.files) + len(self.directories)
            and len(verify['rawCloseHandleResults']) == verify['handleAcquisitions']
            and all(type(v) is int and v == 1 for v in verify['rawCloseHandleResults']),
            'Actual complete source/copy tuples, identity/membership and typed raw close verification required')
        selected_manifest = _history_document(self.pins, ref(verify['originalSelectionManifest']))
        require(all(selected_manifest[name] == self.manifest[name] for name in
            ('historicalOutput', 'baseSourceCommit', 'baseRecipeSHA256', 'sourceBindings', 'ledger', 'checkpoint', 'cutoffBytes', 'cutoffSHA256', 'prefixJobs', 'pageProofs')),
            'Verifier selection must be actual same original139 authority, not a relabeled owner run')
        closure = _history_document(self.pins, ref(verify['inputClosure']))
        require(closure['schema'] == 'troop_dds_continuation_input_closure/1' and closure['passed'] is True
            and closure['readOnlyHistoryInputClosure']['passed'] is True
            and all(type(v) is int and v == 1 for v in closure['closeHandleResults']),
            'Actual verification epoch full byte/native closure required')
        records = closure['actualBeforeAfterRecords']
        for name, row in self.files.items():
            for path in (self.source_expected[name]['path'], str(self.root.joinpath(*name.split('/')))):
                item = records[path]
                require(item['sha256'] == item['actualClosingSHA256'] == row['sha256']
                    and item['bytes'] == row['bytes'] and item['before'] == item['after'],
                    'Verifier actual closing source/copy byte tuple differs')
        require(verify['sourceFilesBefore'] == verify['sourceFilesAfter']
            and set(verify['sourceFilesBefore']) == set(self.files), 'Actual source native identity before/end missing')
        for row in verify['sourceFilesBefore'].values():
            self._valid_identity(row)
        require(review['schema'] == 'troop_dds_readonly_history_closed_input_review/1'
            and review['ownerClosure'] == rows['ownerClosure'] and review['sameFilesVerification'] == rows['sameFilesVerification']
            and review['originalFileTuplesDigest'] == self.tuple_digest and review['identityDigest'] == self.identity_digest
            and review['reusedHistoryRoot'] == spec['reusedHistoryRoot']
            and type(review['author']) is str and review['author'] and type(review['reviewer']) is str
            and review['reviewer'] and review['author'] != review['reviewer']
            and review['scope'] == 'closed-readonly-input-only'
            and review['historicalWholeRunAccepted'] is False and review['nativePrefixAccepted'] is False,
            'Independent exact closed INPUT readback required; native replay remains current work')

    @staticmethod
    def _stat(info):
        return [info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_nlink,
                info.st_mtime_ns, info.st_ctime_ns, getattr(info, 'st_file_attributes', 0)]

    def _id(self, handle):
        value = _HistoryFileId()
        require(self.kernel.GetFileInformationByHandleEx(handle, 18, ctypes.byref(value), ctypes.sizeof(value)),
                'Readonly full128 FileIdInfo failed')
        return value.volume, int.from_bytes(bytes(value.fileId), 'little')

    def _hold(self, path, directory, expected, ancestor=False):
        path = Path(path)
        require(path.is_absolute() and '..' not in path.parts, 'Absolute lexical leased path required')
        parent = self._leased_parents.get(path.parent)
        if parent is None:
            path = self.t.canonical_absolute(path)
        else:
            # Cache only the lexical ancestry already validated under a live
            # directory lease. Actual parent and leaf metadata/IDs remain fresh.
            fresh_parent = self._stat(path.parent.lstat());prior_parent = parent['identity']['stat']
            stable_parent = (fresh_parent[:3] == prior_parent[:3] and fresh_parent[4:5] == prior_parent[4:5]
                and fresh_parent[7:] == prior_parent[7:]) if parent['ancestor'] else fresh_parent == prior_parent
            require(not parent['closed'] and stable_parent,
                    'Actual leased parent metadata changed before leaf acquisition')
            volume, file_id = self._id(parent['handle'])
            require(volume == parent['identity']['volumeSerialNumber'] and file_id == parent['identity']['fileId128'],
                    'Actual leased parent full128 identity changed')
        before = path.lstat()
        require(not getattr(before, 'st_file_attributes', 0) & 0xE00
            and (stat.S_ISDIR(before.st_mode) if directory else stat.S_ISREG(before.st_mode) and before.st_nlink == 1),
            'Readonly ordinary nonsparse/noncompressed/nonreparse single-link type required')
        # Parent ancestors remain writable by unrelated namespaces but cannot be deleted.
        # Exact input-tree directories and files request read sharing only.
        handle = self.kernel.CreateFileW(str(path), 0x80 if directory else 0x80000000,
            3 if ancestor else 1, None, 3, 0x02200000 if directory else 0x00200080, None)
        require(handle not in (None, 0, ctypes.c_void_p(-1).value), 'Readonly native read/delete-deny lease failed')
        item = {'path': path, 'handle': handle, 'directory': directory, 'ancestor': ancestor, 'closed': False}
        try:
            self.handles.append(item)
        except BaseException:
            try:
                self.kernel.CloseHandle(handle)
            except BaseException:
                pass
            raise
        after = path.lstat();volume, file_id = self._id(handle)
        identity = {'stat': self._stat(after), 'volumeSerialNumber': volume, 'fileId128': file_id}
        require(self._stat(before) == identity['stat'] and file_id == after.st_ino,
                'Readonly path changed at actual full128 lease acquisition')
        require(expected is None or identity == expected, 'Actual lease identity differs from independently closed input')
        item['identity'] = identity
        if directory:
            self._leased_parents[path] = item
        else:
            self._leased_files[str(path)] = item

    def _selected_identity(self, path):
        """Fresh leaf/parent native IDs under already-held lexical ancestry."""
        path = Path(path);key = str(path)
        require(not self.closed and not self.pins.closed and self.pins.readonly_history is self
            and self.t._codec_closure is self.pins.active and os.getpid() == self.pid
            and threading.get_ident() == self.thread, 'Selected lease owner/lifetime changed')
        item = self._leased_files.get(key);parent = self._leased_parents.get(path.parent)
        require(item is not None and parent is not None and not item['closed'] and not parent['closed']
            and item['path'] == path and not item['directory'], 'Selected file/parent native lease absent')
        parent_stat = self._stat(path.parent.lstat());prior = parent['identity']['stat']
        stable = (parent_stat[:3] == prior[:3] and parent_stat[4:5] == prior[4:5]
            and parent_stat[7:] == prior[7:]) if parent['ancestor'] else parent_stat == prior
        volume, file_id = self._id(parent['handle'])
        require(stable and volume == parent['identity']['volumeSerialNumber']
            and file_id == parent['identity']['fileId128'], 'Selected leased parent stat/full128 drift')
        info = path.lstat();volume, file_id = self._id(item['handle'])
        require(self._stat(info) == item['identity']['stat'] and volume == item['identity']['volumeSerialNumber']
            and file_id == item['identity']['fileId128'] == info.st_ino,
            'Selected leased file stat/full128 drift')
        # Exact CodecClosure identity layout; no path resolution or cached stat.
        return (info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino,
                info.st_dev, info.st_nlink, getattr(info, 'st_file_attributes', 0))

    def _selected_tuple(self, path, acquire=False):
        """Bound tuple adapter limited to live selected file+parent native leases.

        A verifier-only new binding still hashes every complete byte and owns a
        separate original CodecClosure read-share handle. Production only reads
        existing immutable bindings. All final byte reads/closes remain required.
        """
        path = Path(path);key = str(path);identity = self._selected_identity(path)
        row = self.pins.rows.get(path_key(path))
        require(row is not None and str(Path(row['path'])) == key, 'Selected immutable row absent/aliased')
        active = self.pins.active
        if key not in active.files:
            require(acquire is True and type(self) is ReadOnlyHistoryVerificationEpoch
                and len(active.files) < 200000, 'New selected binding is verifier-only/bounded')
            handle = active.kernel.CreateFileW(key, 0x80000000, 1, None, 3, 0x80, None)
            require(handle not in (None, 0, ctypes.c_void_p(-1).value), 'Selected immutable read-share lock refused')
            try:
                active.handles.append(handle)
            except BaseException:
                try:active.kernel.CloseHandle(handle)
                except BaseException:pass
                raise
            fingerprint = self.t.sha(path)
            require(identity == self._selected_identity(path), 'Selected initial complete byte capture identity drift')
            require(fingerprint == row['sha256'] and identity[0] == row['bytes'], 'Selected initial SHA/length differs')
            active.files[key] = fingerprint, identity
        fingerprint, captured = active.files[key]
        require(identity == captured and fingerprint == row['sha256'] and identity[0] == row['bytes'],
                'Selected held immutable tuple differs')
        return {'sha256': fingerprint, 'bytes': identity[0]}

    def check(self):
        require(not self.closed and self.pins.readonly_history is self
            and not self.pins.closed and os.getpid() == self.pid and threading.get_ident() == self.thread,
            'Readonly history owner/lifetime changed')
        for item in self.handles:
            info = item['path'].lstat();prior = item['identity']['stat'];actual = self._stat(info)
            volume, file_id = self._id(item['handle'])
            require(volume == item['identity']['volumeSerialNumber'] and file_id == item['identity']['fileId128'] == info.st_ino,
                    'Fresh readonly full128 native handle identity differs')
            if item['ancestor']:
                require(actual[:3] == prior[:3] and actual[4:5] == prior[4:5] and actual[7:] == prior[7:],
                        'Readonly ancestor identity/attributes/link changed')
            else:
                require(actual == prior, 'Readonly held input identity/size/timestamp/attributes/link changed')
        return True

    def _inventory(self):
        self.check();files, directories = {}, {};pending = [self.root];entries = 0
        while pending:
            folder = pending.pop()
            key = '.' if folder == self.root else folder.relative_to(self.root).as_posix()
            require(key in self.directories and key not in directories, 'Unexpected readonly directory')
            directories[key] = self._stat(folder.lstat())
            for path in folder.iterdir():
                entries += 1;require(entries <= 200000, 'Readonly member bound exceeded')
                info = path.lstat();require(not getattr(info, 'st_file_attributes', 0) & 0xE00, 'Readonly member attributes differ')
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                else:
                    name = path.relative_to(self.root).as_posix()
                    require(name in self.files and stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                            'Unexpected readonly file/link/type')
                    require(self._stat(info) == self.files[name]['identity']['stat'], 'Readonly member identity drift')
                    files[name] = self._selected_tuple(path)
        require(set(files) == set(self.files) and set(directories) == set(self.directories)
            and digest(files) == self.tuple_digest, 'Exact readonly membership/hash/length drift')
        self.check()
        return {'fileTuplesDigest': digest(files), 'identityDigest': self.identity_digest,
                'fileCount': len(files), 'directoryCount': len(directories)}

    def close(self):
        if self.closed:
            return self.result
        snapshot_ok = False
        try:
            self.after = self._inventory()
            snapshot_ok = self.before is not None and self.after == self.before
        except BaseException:
            try:self.errors.append('Readonly final membership/identity verification failed')
            except BaseException:self.recording_failed = True
        finally:
            for item in reversed(self.handles):
                value = None
                try:
                    value = self.kernel.CloseHandle(item['handle'])
                    item['closed'] = type(value) is int and value == 1
                except BaseException:
                    item['closed'] = False
                try:
                    self.close_results.append(value if type(value) in (int, bool, type(None)) else None)
                except BaseException:
                    self.recording_failed = True
            self.closed = True
        self.result = {'schema': 'troop_dds_readonly_history_input_closure/1',
            'passed': snapshot_ok and not self.recording_failed and not self.errors
                and all(v['closed'] for v in self.handles),
            'input': self.spec_ref, 'reusedHistoryRoot': str(self.root),
            'before': self.before, 'after': self.after, 'fileCount': len(self.files),
            'directoryCount': len(self.directories), 'nativeHandleAcquisitions': len(self.handles),
            'rawCloseHandleResults': self.close_results, 'allHandlesClosed': all(v['closed'] for v in self.handles),
            'errors': self.errors, 'diagnosticRecordingFailed': self.recording_failed,
            'readOnlyInputOnly': True, 'historicalWholeRunAccepted': False,
            'currentNativeAndQualityReplayRequired': True}
        return self.result


class ReadOnlyHistoryVerificationEpoch(ReadOnlyHistory):
    """Proof producer only: no input acceptance and no prior proof dependency.

    The Root-only verifier derives expected from a pinned original ledger cutoff.
    Later production ReadOnlyHistory rederives the full original prefix itself.
    """
    def __init__(self, pins, manifest, expected, copied_root):
        self.pins, self.t, self.manifest = pins, pins.t, manifest
        self.handles, self.errors, self.close_results = [], [], []
        self._leased_parents, self._leased_files = {}, {}
        self.closed, self.result, self.recording_failed = False, None, False
        self.pid, self.thread = os.getpid(), threading.get_ident()
        self.spec_ref, self.before, self.after, self.identity_digest = None, None, None, None
        self.root = Path(copied_root);self.source_expected = expected
        path_key(self.root)
        require(os.name == 'nt' and getattr(pins, 'readonly_history', None) is None
            and 0 < len(expected) <= 100000, 'Fresh bounded Windows verification epoch required')
        original = Path(manifest['historicalOutput'])
        require(path_key(self.root) != path_key(original)
            and not path_key(self.root).startswith(path_key(original) + '/')
            and not path_key(original).startswith(path_key(self.root) + '/'), 'Original/copy trees overlap')
        self.files = {name: {'sha256': row['sha256'], 'bytes': row['bytes']} for name, row in expected.items()}
        self.directories = {'.': None};self.source_files, self.source_directories = {}, {}
        for name in expected:
            relative(name)
            for parent in Path(name).parents:self.directories[parent.as_posix()] = None
        self.tuple_digest = digest(self.files)
        self.kernel = pins.active.kernel
        self.kernel.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        self.kernel.GetFileInformationByHandleEx.restype = ctypes.c_int
        pins.readonly_history = self
        try:
            # Preserve all native acquisition/close implementations from the
            # production lease; only prior-evidence admission is inapplicable here.
            for path in reversed(self.root.parents):self._hold(path, True, None, ancestor=True)
            for name in sorted(self.directories, key=lambda x: (len(Path(x).parts), x)):
                path=self.root if name=='.' else self.root.joinpath(*name.split('/'))
                self._hold(path, True, None);self.directories[name]=self.handles[-1]['identity']
            source_parents=set()
            for name, row in expected.items():
                path=Path(row['path']);source_parents.update(path.parents)
            for path in sorted(source_parents, key=lambda x:(len(x.parts),str(x))):
                # Original selected parents may contain unselected art/tail names;
                # their IDs are protected, without claiming a whole-root census.
                self._hold(path, True, None, ancestor=True)
                self.source_directories[str(path)]=self.handles[-1]['identity']
            for name, row in expected.items():
                source=Path(row['path']);target=self.root.joinpath(*name.split('/'))
                self._hold(source, False, None);self.source_files[name]=self.handles[-1]['identity']
                self._hold(target, False, None);self.files[name]['identity']=self.handles[-1]['identity']
                require(self._selected_tuple(source, acquire=True) == self._selected_tuple(target, acquire=True)
                    == {'sha256': row['sha256'], 'bytes': row['bytes']}, 'Actual original/copied byte tuple differs')
                progress = getattr(pins, 'verification_progress', None)
                if progress is not None:progress(len(self.source_files), len(expected))
            self.identity_digest=digest({'files':self.files,'directories':self.directories})
            self.before=self._inventory()
        except BaseException:
            try:self.close()
            except BaseException:pass
            raise
