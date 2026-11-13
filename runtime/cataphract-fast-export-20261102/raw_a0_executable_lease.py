"""STAGED ORIGINAL SOURCE ONLY. Not imported/run; no actual executable locked.

One owner, one non-inheritable read handle. No Job/process handle is borrowed or
copied. The integration/compatibility/test requirements are in DESIGN.md.
"""
import ctypes as C
from ctypes import wintypes as W
import hashlib
from pathlib import Path
import threading

INVALID=C.c_void_p(-1).value
READ=0x80000000
ATTRIBUTES=0x80
SHARE_READ=1
OPEN_EXISTING=3
OPEN_REPARSE=0x00200000


class FileId(C.Structure):
    _fields_=[('volume',C.c_ulonglong),('identifier',C.c_ubyte*16)]


class Standard(C.Structure):
    _fields_=[('allocation',C.c_longlong),('length',C.c_longlong),('links',W.DWORD),
        ('delete_pending',C.c_ubyte),('directory',C.c_ubyte)]


class AttributeTag(C.Structure):
    _fields_=[('attributes',W.DWORD),('tag',W.DWORD)]


class FileApi:
    def __init__(self):
        self.k=C.WinDLL('kernel32.dll',use_last_error=True,winmode=0x800)
        for name,args,result in (
            ('CreateFileW',[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE],W.HANDLE),
            ('GetFileInformationByHandleEx',[W.HANDLE,C.c_int,C.c_void_p,W.DWORD],W.BOOL),
            ('GetFileType',[W.HANDLE],W.DWORD),
            ('ReadFile',[W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p],W.BOOL),
            ('CloseHandle',[W.HANDLE],W.BOOL)):
            method=getattr(self.k,name);method.argtypes=args;method.restype=result

    def require(self,condition,message):
        if not condition:raise OSError(C.get_last_error(),message)

    def open(self,path,access):
        # NULL security attributes => no inheritance; omit WRITE and DELETE share.
        handle=self.k.CreateFileW(str(path),access,SHARE_READ,None,OPEN_EXISTING,OPEN_REPARSE,None)
        self.require(handle not in (None,0,INVALID),'Open immutable executable read lease')
        return handle

    def close(self,handle):self.require(self.k.CloseHandle(handle),'Close owned executable file handle')

    def info(self,handle):
        self.require(self.k.GetFileType(handle)==1,'Disk file required')
        identity,standard,attributes=FileId(),Standard(),AttributeTag()
        for kind,row in ((18,identity),(1,standard),(9,attributes)):
            self.require(self.k.GetFileInformationByHandleEx(handle,kind,C.byref(row),C.sizeof(row)),
                'Exact executable identity/extent/attribute query')
        self.require(not standard.directory and not standard.delete_pending
            and not attributes.attributes&0x400 and standard.length>0,'Regular live non-reparse executable')
        return int(identity.volume),bytes(identity.identifier),int(standard.length)

    def hash_new_read_handle(self,handle,expected_length):
        # Newly opened handle starts at0. The local scratch is discarded after
        # initial hashing; no file contents, mapping or bytebuffer is cached.
        digest=hashlib.sha256();buffer=C.create_string_buffer(1024*1024);total=0
        while True:
            count=W.DWORD()
            self.require(self.k.ReadFile(handle,buffer,len(buffer),C.byref(count),None),'Read leased executable')
            if not count.value:break
            total+=count.value
            self.require(total<=expected_length,'Executable grew during immutable acquisition')
            digest.update(buffer.raw[:count.value])
        self.require(total==expected_length,'Exact complete leased executable hash')
        return digest.hexdigest()


class ExecutableLease:
    def __init__(self,api,pin):
        # api is the exact source-qualified FileApi, not a public callback seam.
        self.api=api;self.pin=dict(pin);self.path=Path(pin['path'])
        self._lock=threading.RLock()
        self.handle=None;self.close_attempted=False;self.closed=False
        self.probe_handle=None;self.probe_close_attempted=False;self.probe_close_error=None
        api.require(self.path.is_absolute() and self.path.resolve()==self.path
            and type(pin['bytes']) is int and 0<pin['bytes']<=256*1024**2,'Exact bounded executable pin')
        try:
            self.handle=api.open(self.path,READ)
            self.identity=api.info(self.handle)
            api.require(self.identity[2]==pin['bytes'],'Leased executable extent mismatch')
            api.require(api.hash_new_read_handle(self.handle,pin['bytes'])==pin['sha256'],
                'Initial leased executable SHA mismatch')
            self.check(pin)
        except BaseException as error:
            try:self.close()
            except BaseException as cleanup:error.add_note('Partial executable lease close: '+repr(cleanup))
            raise

    def check(self,pin):
        # ctypes may release the GIL. Serialize native queries with retirement;
        # a check must never race close into a recycled numeric HANDLE.
        with self._lock:self._check_locked(pin)

    def _check_locked(self,pin):
        self.api.require(pin==self.pin and self.handle is not None and not self.close_attempted
            and not self.closed and self.probe_handle is None and self.probe_close_error is None,
            'Exact live unretired owned executable lease without unresolved probe')
        self.api.require(self.api.info(self.handle)==self.identity,'Held executable identity/extent changed')
        pending=None
        try:
            # Query the CURRENT approved name, not a cached mtime or final path.
            # A held-file identity alone does not prove the name still binds it.
            self.api.require(self.path.resolve()==self.path,'Executable path redirected')
            # Existing owner field is armed immediately on OpenFile return;
            # no new roster/dictionary allocation intervenes before cleanup.
            self.probe_close_attempted=False
            self.probe_handle=self.api.open(self.path,ATTRIBUTES)
            self.api.require(self.api.info(self.probe_handle)==self.identity,
                'Current executable path replaced/missing/stale')
        except BaseException as error:
            pending=error;raise
        finally:
            if self.probe_handle is not None:
                try:self._close_probe_locked()
                except BaseException as cleanup:
                    if pending is None:raise
                    pending.add_note('Current-name probe close: '+repr(cleanup))

    def _close_probe_locked(self):
        self.api.require(not self.probe_close_attempted,'No retry of unresolved current-name probe')
        self.probe_close_attempted=True
        try:self.api.close(self.probe_handle)
        except BaseException as error:
            # Keep handle + failure owned; later check/retirement cannot pass.
            self.probe_close_error=error
            raise
        self.probe_handle=None

    def close(self):
        with self._lock:
            if self.close_attempted:
                self.api.require(self.closed,'Previous executable close failed; no hidden retry')
                return
            self.close_attempted=True
            pending=None
            if self.handle is not None:
                try:self.api.close(self.handle);self.handle=None
                except BaseException as error:pending=error
            # Primary close failure must not skip another never-attempted close.
            if self.probe_handle is not None and not self.probe_close_attempted:
                try:self._close_probe_locked()
                except BaseException as error:
                    if pending is None:pending=error
                    else:pending.add_note('Current-name probe close: '+repr(error))
            self.closed=self.handle is None and self.probe_handle is None and self.probe_close_error is None
            if pending is not None:raise pending
            self.api.require(self.closed,'Unresolved executable probe close prevents successful retirement')
