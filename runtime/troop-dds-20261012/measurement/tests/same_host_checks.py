"""Tiny actual decoder/runtime/storage checks against an already built committed export.

This runner never builds, fits, encodes an atlas, starts the game, or changes an input.
"""
import argparse, ctypes, hashlib, json, os, re, stat, struct, subprocess, sys, types, zlib
from pathlib import Path

def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def png(w,h,rgba):
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
 rows=b''.join(b'\0'+rgba[y*w*4:(y+1)*w*4] for y in range(h))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--build-receipt',type=Path,required=True)
 ap.add_argument('--worker',type=Path,required=True);ap.add_argument('--png-checks',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--dotnet',default='dotnet')
 a=ap.parse_args();source=a.source.absolute();out=a.out.absolute();build=json.loads(a.build_receipt.read_bytes())
 if build.get('schema')!='troop_dds_measurement_worker_build/1' or build.get('passed') is not True or not re.fullmatch('[0-9a-f]{40}',build.get('sourceCommit','')):
  raise ValueError('Exact committed measurement build receipt required')
 if Path(__file__).absolute()!=source/'tests/same_host_checks.py':raise ValueError('Execute exact exported control source')
 if out.exists() or out.is_relative_to(source) or source.is_relative_to(out):raise ValueError('Fresh disjoint private output required')
 required={p.relative_to(source).as_posix():p for p in source.rglob('*') if p.is_file() and p.suffix in ('.py','.cs','.csproj','.md') and not any(x in ('bin','obj','__pycache__') for x in p.parts)}
 for rel,p in required.items():
  if build['sourceInputs'].get('runtime/troop-dds-20261012/measurement/'+rel)!=sha(p):raise ValueError('Exported source differs from actual build receipt')
 if sha(a.worker)!=build['workerSHA256'] or sha(a.png_checks)!=build['pngChecksSHA256']:raise ValueError('Actual compiled worker/checks differ')
 raw=(source/'measure.py').read_bytes();m=types.ModuleType('actual_measurement_control');m.__file__=str(source/'measure.py')
 exec(compile(raw,m.__file__,'exec'),m.__dict__)
 owner=m.OrdinarySamples();checks=[];first=None;closing=False;out.mkdir(exist_ok=False)
 inputs={**required,'receipt':a.build_receipt,'worker':a.worker,'png-checks':a.png_checks,
         'worker-pfim':a.worker.with_name('Pfim.dll')}
 for binary in (a.worker,a.png_checks):
  for suffix in ('.deps.json','.runtimeconfig.json'):inputs[str(binary)+suffix]=binary.with_suffix(suffix)
 try:
  for p in inputs.values():owner.bind(p)
  before={str(p):sha(p) for p in inputs.values()}
  def child(name,argv,success=True):
   r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=60)
   (out/(name+'.stdout')).write_text(r.stdout,encoding='utf-8');(out/(name+'.stderr')).write_text(r.stderr,encoding='utf-8')
   if (r.returncode==0)!=success:raise ValueError('Unexpected actual child exit:'+name)
   checks.append(name)
   return json.loads(r.stdout.splitlines()[-1]) if success else r
  parity=child('actual-tiny-png-parity-stride-cleanup',[a.dotnet,str(a.png_checks)])
  if parity.get('passed') is not True or type(parity.get('count')) is not int or parity['count']<20:raise ValueError('Actual PNG parity checks incomplete')
  pixels=bytes([19,31,211,0,213,12,77,1,2,250,63,77,198,4,33,128,17,156,230,254,248,222,9,255])
  pngfile=out/'sample.png';pngfile.write_bytes(png(3,2,pixels));m.uncompressed_ntfs(pngfile)
  header=bytearray(148);header[:4]=b'DDS '
  for offset,value in {4:124,8:0xA1007,12:4,16:4,20:16,24:1,28:1,76:32,80:4,84:0x30315844,108:0x1000,128:98,132:3,140:1,144:1}.items():struct.pack_into('<I',header,offset,value)
  ddsfile=out/'sample.dds';ddsfile.write_bytes(header+b'\x40'+bytes(15));m.uncompressed_ntfs(ddsfile)
  pg=child('png-same-worker',[a.dotnet,str(a.worker),'png',str(pngfile),sha(pngfile)])
  dd=child('dds-same-worker',[a.dotnet,str(a.worker),'parse-uncompressed',str(ddsfile),sha(ddsfile)])
  if pg.get('rgba_sha256')!=hashlib.sha256(pixels).hexdigest() or pg.get('rgba_buffer_bytes')!=24:raise ValueError('Actual worker PNG parity differs')
  for field in ('runtime','worker_sha256','runtime_host_sha256','corelib_sha256','process_architecture'):
   if pg.get(field)!=dd.get(field) or pg.get(field) is None:raise ValueError('Same-host identity mismatch:'+field)
  if any(r.get('ordinary_uncompressed_ntfs_sample') is not True or r.get('final_serialization_peak_observed') is not False for r in (pg,dd)):raise ValueError('Storage/peak boundary missing')
  for r in (pg,dd):
   values=r.get('memory_after_disposal_before_serialization',{})
   if any(type(values.get(k)) is not int or values[k]<=0 for k in ('working_set_bytes','peak_working_set_bytes','private_commit_bytes','peak_commit_bytes')):raise ValueError('Actual common OS counters missing')
  checks.append('common-worker-runtime-architecture-telemetry-and-uncompressed-storage')
  # Actual compressed NTFS admission refusal; modify only this newly owned fixture.
  compressed=out/'compressed.png';compressed.write_bytes(pngfile.read_bytes())
  k=owner.kernel;k.DeviceIoControl.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32),ctypes.c_void_p];k.DeviceIoControl.restype=ctypes.c_int
  h=k.CreateFileW(str(compressed),0xC0000000,0,None,3,0x80,None)
  if h in (None,ctypes.c_void_p(-1).value):raise ValueError('Owned compression fixture handle failed')
  try:
   mode=ctypes.c_ushort(1);returned=ctypes.c_uint32()
   if not k.DeviceIoControl(h,0x9c040,ctypes.byref(mode),2,None,0,ctypes.byref(returned),None):raise ctypes.WinError(ctypes.get_last_error())
  finally:
   if k.CloseHandle(h)!=1:raise ValueError('Owned compression fixture close failed')
  if not compressed.stat().st_file_attributes&0x800:raise ValueError('Actual compression flag not established')
  try:m.uncompressed_ntfs(compressed)
  except ValueError:checks.append('actual-Python-compressed-NTFS-refusal')
  else:raise ValueError('Compressed sample admitted by orchestrator')
  red=child('actual-worker-compressed-NTFS-refusal',[a.dotnet,str(a.worker),'png',str(compressed),sha(compressed)],False)
  if 'Ordinary noncompressed' not in red.stderr:raise ValueError('Worker compressed refusal did not precede PNG decode')
  copied=owner.copy(pngfile,sha(pngfile),out/'copied.png');checks.append('actual-selected-copy-uncompressed-byte-identity')
  owner.close();closing=True
  after={str(p):sha(p) for p in inputs.values()}
  if after!=before:raise ValueError('Declared actual source/binary inputs changed')
  with copied.open('wb') as f:f.write(b'closed-owned-handle-proof')
  checks.append('actual-source-and-sample-read-handles-released')
  write(out/'RECEIPT.json',{'schema':'troop_same_host_measurement_checks/1','passed':True,'checks':checks,
   'sourceCommit':build['sourceCommit'],'inputsBefore':before,'inputsAfter':after,'allOwnedReadHandlesClosed':closing,
   'actualPngChecks':parity,'pngWorker':pg,'ddsWorker':dd,'gameStartedOrControlled':False,
   'limits':'Actual tiny Windows PNG decode/Pfim compressed parse and owned NTFS sample/storage/lifetime checks. No atlas, fitter, shader/GPU, Unity or game. Committed-build receipt supplied by root; interpreter/stdlib/OS are trusted.'})
 except BaseException as error:
  first=error;raise
 finally:
  try:owner.close()
  except BaseException as cleanup:
   if first is None:raise
   first.add_note('Control read closure:'+str(cleanup))
  if first is not None:
   try:write(out/'RECEIPT.json',{'schema':'troop_same_host_measurement_checks/1','passed':False,'checks':checks,'error':type(first).__name__+': '+str(first),'allOwnedReadHandlesClosed':not owner.handles and all(v==1 for v in owner.close_returns),'closeReturns':owner.close_returns,'gameStartedOrControlled':False})
   except BaseException as writer:first.add_note('Failed control receipt writer:'+str(writer))
if __name__=='__main__':main()
