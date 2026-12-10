"""Small committed execution inputs, separate from cached reference identity.

Capture before asset/helper imports; bookend after construction and final close.
The original action/library guards remain authoritative and unchanged. This is
an explicit audited list, never a filesystem scan or prepared-cache invalidator.
"""
from contextlib import nullcontext
from dataclasses import dataclass
import copy
import hashlib
from pathlib import Path,PurePosixPath
import re
import subprocess
import time

MAX_FILE_BYTES=1024**2
MAX_TOTAL_BYTES=2*1024**2


class ExecutionInputError(RuntimeError):pass


def logical_path(value):
    if (not isinstance(value,str) or not value or '\\' in value or ':' in value
            or '\x00' in value or value.startswith('/') or any(p in ('','.', '..') for p in value.split('/'))
            or PurePosixPath(value).as_posix()!=value):
        raise ValueError('A canonical repository-relative input path is required')
    return value


@dataclass(frozen=True)
class Input:
    path:str
    scope:str='all-actions'
    purpose:str='execution'
    def __post_init__(self):
        logical_path(self.path)
        if self.scope not in ('all-actions','death-only','nondeath-only'):
            raise ValueError('Unknown execution input action scope')
    def applies(self,action):
        death='death' in action
        return self.scope=='all-actions' or (death if self.scope=='death-only' else not death)


INPUTS=(
    Input('art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json'),
    Input('art/cataphract/review/sprite_pilot_r96/sprite_config.json'),
    Input('art/cataphract/production/r115/fit_transfer_preflight.json'),
    Input('art/cataphract/review/shield_forearm_fit_r105/fit_c_receipt.json','nondeath-only'),
    Input('art/cataphract/review/shared_shield_drop_r72/scene_receipt.json','death-only'),
    Input('art/horse/kenchoo_coats/six_coats_r49/material_coats.py',purpose='late-constructor-code'),
    Input('art/horse/kenchoo_coats/apply_coat.py',purpose='late-constructor-import'),
    Input('art/hoplite/shared_spearman/anatomy_map.json',purpose='render-helper-import'),
    Input('art/shared_humanoid/candidates/uniform_scale/attachment_frames_uniform.json',purpose='render-helper-import'),
    Input('art/shared_humanoid/candidates/uniform_scale/gear_frames_uniform.json',purpose='render-helper-import'),
    Input('art/shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json',purpose='render-helper-import'),
)


def digest(data):return hashlib.sha256(data).hexdigest()
def normalized(data):return data.replace(b'\r\n',b'\n')


def git_blob(root,source_ref,path):
    """Bound the immutable blob before requesting its contents."""
    key=source_ref+':'+logical_path(path)
    options=dict(cwd=root,stderr=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    try:
        size=int(subprocess.check_output(['git','cat-file','-s',key],**options))
        if not 0<size<=MAX_FILE_BYTES:raise ExecutionInputError('Committed execution input exceeds byte bound: '+path)
        data=subprocess.check_output(['git','show',key],**options)
    except (subprocess.CalledProcessError,ValueError) as error:
        raise ExecutionInputError('Execution input missing from committed source: '+path) from error
    if len(data)!=size:raise ExecutionInputError('Committed execution input size changed: '+path)
    return data


class ExecutionInputs:
    def __init__(self,root,source_ref,action,*,blob_reader=git_blob,committed_reader=None):
        if not isinstance(source_ref,str) or not re.fullmatch('[0-9a-f]{40}',source_ref):
            raise ValueError('Full committed source reference required')
        if not isinstance(action,str) or not re.fullmatch('[a-z][a-z0-9_]{0,63}',action):
            raise ValueError('Explicit frozen action name required')
        self.root,self.source_ref,self.action=Path(root).resolve(),source_ref,action
        self._files,self._bookends,self._last_failure=[],[],None
        started=time.monotonic();total=0
        selected = [item for item in INPUTS if item.applies(action)]
        reader = self._committed_inputs(selected, committed_reader) if committed_reader is not None else nullcontext(
            lambda path: blob_reader(self.root, source_ref, path))
        with reader as committed:
            for item in selected:
                raw=self._read(item.path)
                canonical=committed(item.path)
                if not 0<len(canonical)<=MAX_FILE_BYTES:
                    raise ExecutionInputError('Committed execution input exceeds byte bound: '+item.path)
                if normalized(raw)!=normalized(canonical):
                    raise ExecutionInputError('Execution input differs from committed source: '+item.path)
                row=self._row(item,raw)
                row.update(committed_bytes=len(canonical),committed_sha256=digest(canonical),
                           committed_normalized_sha256=digest(normalized(canonical)))
                self._files.append(row);total+=len(raw)
                if total>MAX_TOTAL_BYTES:raise ExecutionInputError('Total execution input byte bound exceeded')
        self.initial_seconds=time.monotonic()-started

    def _committed_inputs(self, selected, committed_reader):
        try:
            return committed_reader(self.root, self.source_ref, [self.root / item.path for item in selected],
                max_blob_bytes=MAX_FILE_BYTES, max_total_bytes=MAX_TOTAL_BYTES)
        except (OSError, RuntimeError, ValueError) as error:
            raise ExecutionInputError('Committed execution input batch refused: ' + str(error)) from error

    def _read(self,path):
        target=self.root/logical_path(path)
        if not target.resolve().is_relative_to(self.root):
            raise ExecutionInputError('Execution input resolves outside repository: '+path)
        try:
            before=target.stat()
            if not 0<before.st_size<=MAX_FILE_BYTES:
                raise ExecutionInputError('Execution input exceeds byte bound: '+path)
            with target.open('rb') as stream:raw=stream.read(MAX_FILE_BYTES+1)
            after=target.stat()
        except OSError as error:raise ExecutionInputError('Execution input unavailable: '+path) from error
        if ((before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino)
                or len(raw)!=before.st_size):
            raise ExecutionInputError('Execution input changed during read: '+path)
        return raw

    @staticmethod
    def _row(item,raw):
        return dict(path=item.path,scope=item.scope,purpose=item.purpose,bytes=len(raw),
                    raw_sha256=digest(raw),normalized_sha256=digest(normalized(raw)))

    def verify(self,stage):
        if not isinstance(stage,str) or not 0<len(stage)<=64:raise ValueError('Bounded execution bookend stage required')
        if len(self._bookends)>=8:raise ExecutionInputError('Execution input bookend population exceeded')
        started=time.monotonic();rows=[]
        for expected in self._files:
            path=expected['path'];actual=None
            try:
                raw=self._read(path)
                actual=self._row(Input(path,expected['scope'],expected['purpose']),raw)
                if any(actual[k]!=expected[k] for k in ('bytes','raw_sha256','normalized_sha256')):
                    raise ExecutionInputError('Execution input changed since pre-import capture: '+path)
                rows.append(actual)
            except ExecutionInputError as error:
                self._last_failure=dict(stage=stage,path=path,error=str(error),
                    expected=copy.deepcopy(expected),observed=actual)
                raise
        record=dict(stage=stage,files=rows,seconds=time.monotonic()-started,unchanged=True)
        self._bookends.append(record)
        return copy.deepcopy(record)

    def receipt(self):
        return copy.deepcopy(dict(schema='cat-execution-inputs/1',source_ref=self.source_ref,action=self.action,
            files=self._files,excluded=[dict(path=i.path,scope=i.scope) for i in INPUTS if not i.applies(self.action)],
            initial_seconds=self.initial_seconds,bookends=self._bookends,last_failure=self._last_failure,
            prepared_reference_cache_changed=False,existing_action_library_guards_changed=False))
