"""Actual original cache RED under a Windows reader lock; isolated banks GREEN."""
import argparse,ast,ctypes,hashlib,json,runpy
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import finish_isolated
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
provider=finish_isolated.PROVIDER
ns=runpy.run_path(str(provider));cached=ns['cached']
def directory(text,args):
    tree=ast.parse(text)
    expr=next(n.value for n in ast.walk(tree.body[-1]) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='folder' for t in n.targets))
    return eval(compile(ast.Expression(expr),str(provider),'eval'),{'args':args,'hashlib':hashlib})
argsA=SimpleNamespace(raw=a.out/'raw/A',out=a.out/'finished/A',groups=['walk_javelin'])
argsB=SimpleNamespace(raw=a.out/'raw/B',out=a.out/'finished/B',groups=['walk_javelin'])
oldA=directory(provider.read_text(),argsA);oldB=directory(provider.read_text(),argsB)
newA=directory(finish_isolated.adapted(),argsA);newB=directory(finish_isolated.adapted(),argsB)
assert oldA==oldB and newA!=newB and newA.is_relative_to(argsA.out) and newB.is_relative_to(argsB.out)
points=np.array([[1.,1.],[7.,1.],[4.,7.]],dtype=np.float64);tris=np.array([[0,1,2]],dtype=np.int32)
reference=cached(points,tris,(8,8),3,oldA)
png=next(oldA.glob('*.png'));original_meta=next(oldA.glob('*.json'));meta_bytes=original_meta.read_bytes();original_meta.unlink()
api=ctypes.windll.kernel32
api.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_void_p,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_void_p]
api.CreateFileW.restype=ctypes.c_void_p;api.CloseHandle.argtypes=[ctypes.c_void_p]
handle=api.CreateFileW(str(png.resolve()),0x80000000,1,None,3,128,None)
assert handle!=ctypes.c_void_p(-1).value
try:
    red=False
    try:cached(points,tris,(8,8),3,oldB)
    except PermissionError as exc:red=True;error=str(exc)
    assert red,'Original shared writer must reproduce observed Windows replacement failure'
    first=cached(points,tris,(8,8),3,newA);second=cached(points,tris,(8,8),3,newB)
    assert reference.tobytes()==first.tobytes()==second.tobytes()
    original_meta.write_bytes(meta_bytes)
    argsC=SimpleNamespace(raw=a.out/'raw/C',out=a.out/'finished/C',groups=['walk_javelin'])
    newC=directory(finish_isolated.adapted(),argsC)
    finish_isolated.seed(newC/png.name,newC/original_meta.name,oldA)
    third=cached(points,tris,(8,8),3,newC)
    assert reference.tobytes()==third.tobytes()
finally:api.CloseHandle(handle)
record={'passed':True,'originalSharedWriterRejected':red,'retainedWindowsError':error,
        'twoIsolatedWritersPassed':True,'coverageBytesIdentical':True,'readonlySeedUnderLockPassed':True,
        'providerSHA256':hashlib.sha256(provider.read_bytes()).hexdigest(),
        'wrapperSHA256':hashlib.sha256(Path(finish_isolated.__file__).read_bytes()).hexdigest(),
        'limits':'Actual original cached rasterizer and actual directory expressions under controlled Windows reader lock; native full-bank pixel comparison separate.'}
(a.out/'cache_red_green.json').write_text(json.dumps(record,indent=2)+'\n')
print('PASS original shared-cache Windows-lock RED; two bank-private writers GREEN; identical raster bytes.')
