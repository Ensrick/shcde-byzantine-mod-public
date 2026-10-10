"""Queue the reviewed dig export after our own R135 controller exits successfully.

No automatic installation. No desktop/game/process mutation. Holding the
predecessor process handle avoids following an unrelated reused Windows PID.
"""
import argparse, ctypes, json, subprocess, sys, time
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parents[2]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-plan', type=Path, required=True)
    ap.add_argument('--dig-plan', type=Path, required=True)
    ap.add_argument('--predecessor-pid', type=int, required=True)
    ap.add_argument('--blender', required=True)
    a = ap.parse_args()
    base = json.loads(a.base_plan.read_text())
    root = Path(base['output'])
    api = ctypes.windll.kernel32
    api.OpenProcess.argtypes = [ctypes.c_ulong,ctypes.c_bool,ctypes.c_ulong]
    api.OpenProcess.restype = ctypes.c_void_p
    api.GetExitCodeProcess.argtypes = [ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
    api.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = api.OpenProcess(0x1000,False,a.predecessor_pid)
    if not handle: raise ctypes.WinError()
    try:
        print('WAIT owned R135 controller; native digging queued, no install', flush=True)
        while True:
            status = ctypes.c_ulong()
            if not api.GetExitCodeProcess(handle,ctypes.byref(status)): raise ctypes.WinError()
            if status.value != 259:
                assert status.value == 0, ('R135 predecessor failed/stopped',status.value)
                break
            time.sleep(30)
    finally:
        api.CloseHandle(handle)
    # Verify expected receipts before the second existing resource-gated worker.
    for group in base['groups']:
        for pattern in base['patterns']:
            folder = root/'frames'/pattern['key']/group['name']
            record = json.loads((folder/'frames.json').read_text())
            assert record['source'] == group
            assert len(record['frames']) == len(group['samples'])*8
            assert json.loads((folder/'clipping.json').read_text()) == []
    print('R135108 receipts complete; starting serialized approved digging export', flush=True)
    result = subprocess.run([sys.executable,'-X','utf8',str(H/'resume_dig.py'),
                             '--plan',str(a.dig_plan),'--blender',a.blender],cwd=R)
    assert result.returncode == 0, 'dig exporter failed; preserve log and partial frames'
    print('Reviewed original-shape appearance/dig exported; triangle and package review still required. NOT INSTALLED.',flush=True)

if __name__ == '__main__':
    main()
