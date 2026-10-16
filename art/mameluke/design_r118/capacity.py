"""Wait for sustained spare capacity; no process control or UI interaction."""
import ctypes,subprocess,time,csv
class Memory(ctypes.Structure):
 _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),('total',ctypes.c_ulonglong),('available',ctypes.c_ulonglong),('page_total',ctypes.c_ulonglong),('page_available',ctypes.c_ulonglong),('virtual_total',ctypes.c_ulonglong),('virtual_available',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
def wait_for_room():
 stable=None;announced=False
 while True:
  memory=Memory();memory.length=ctypes.sizeof(memory);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory));ram=memory.available/2**30;gpu=subprocess.run(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW);assert gpu.returncode==0,gpu.stderr;free=int(gpu.stdout.strip().splitlines()[0]);now=time.monotonic()
  inventory=subprocess.run(['tasklist.exe','/FI','IMAGENAME eq blender.exe','/FO','CSV','/NH'],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW);assert inventory.returncode==0;native=sum(bool(row) and row[0].lower()=='blender.exe' for row in csv.reader(inventory.stdout.splitlines()))
  if ram>=5.5 and free>=3500 and native<=1:
   if stable is None:stable=now
   if now-stable>=30:return
  else:stable=None
  if not announced:print('Waiting for sustained5.5GiB free RAM /3500MiB free GPU and at most one other Blender before another native scene.',flush=True);announced=True
  time.sleep(5)
if __name__=='__main__':wait_for_room()
