"""Thin audited use of source69 CodecClosure; no process APIs.

The root controller must first capture/load the exact pinned module bytes under
its own existing input locks. This object then owns separate immutable locks for
the continuation transaction and records every actual CloseHandle result.
"""
from pathlib import Path
from closed_prefix import require, ref, path_key, digest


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
                    after = self.t.codec_file_identity(path)
                    actual = self.t.sha(path)
                    require(after == identity == self.t.codec_file_identity(path) and actual == sha,
                            'actual closing byte/file identity drift')
                    records[name] = {'sha256': sha, 'bytes': identity[0], 'before': list(identity),
                                     'after': list(after), 'actualClosingSHA256': actual}
                except BaseException as error:
                    errors.append({'path': name, 'error': repr(error)})
        finally:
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
        self.result = {'schema': 'troop_dds_continuation_input_closure/1', 'passed': not errors,
            'declaredInputCount': len(self.rows), 'actualHeldFileCount': len(self.active.files),
            'actualClosingByteReadback': True, 'actualBeforeAfterRecords': records,
            'recordDigestSHA256': digest(records), 'closeHandleResults': close_results, 'errors': errors,
            'limitsScope': 'existing root-owned job/deadline/memory envelope; no own process launcher'}
        return self.result
