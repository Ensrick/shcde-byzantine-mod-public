"""Synthetic check of attribute.py's PERF-02c frame-phase parsing and gap report (no game data needed).

    py -3 test_attribute.py
One 120 ms placement-window frame: 0-60 ms a driver-ticks phase (frame-phase row), 60-90 ms an upload (art row),
a GC between frames, a hook-covered total; 30 ms (90-120) is left unexplained.
"""
import json, os, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
run = tempfile.mkdtemp(prefix='attr-test-')
start = '2026-11-27T21:00:00.000000'
def utc(ms):
    import datetime
    t = datetime.datetime.fromisoformat(start) + datetime.timedelta(milliseconds=ms)
    return t.strftime('%Y-%m-%dT%H:%M:%S.%f') + '0Z'
log = [
    f"[Info   :Byzantine units] BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc={utc(0)} event=frame-phase stage=driver-ticks frame=100 elapsed_ms=60.0",
    f"[Warning:Byzantine units] BZSTAT schema=1 kind=counter plugin=ByzantineUnits ver=x sha256=y tick=unknown utc={utc(60)} phase=preinit "
    "event=art-phase stage=upload asset=ByzantineUnits_Test_page0 operation_id=5 parent_id=0 result=ok elapsed_ms=30.0 clock_valid=1 slow=0 bytes=0 payload_bytes=16 reason=-",
    f"[Info   :Byzantine units] BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc={utc(125)} event=frame-phase stage=gc frame=101 elapsed_ms=0 gen0=+1 gen1=+0 gen2=+0 heap_bytes=123",
    f"[Info   :Byzantine units] BZSTAT schema=1 kind=counter plugin=ByzantineUnits utc={utc(61)} event=frame-phase stage=hook-covered frame=101 elapsed_ms=31.0 paints=12 paint_frame=100",
]
open(os.path.join(run, 'LogOutput.log'), 'w', encoding='utf-8').write('\n'.join(log) + '\n')
rows = [{"type": "bzstat", "topic": "frame", "frame": 100, "frame_utc": utc(120), "dt_ms": 120.0, "script_ms": 119.0, "window": 7, "label": "Test"},
        {"type": "placement", "i": 7, "label": "Test", "key": "byzantine:test", "group": "units", "start_utc": utc(-5)}]
open(os.path.join(run, 'result.jsonl'), 'w', encoding='utf-8').write('\n'.join(json.dumps(r) for r in rows) + '\n')
out = subprocess.run([sys.executable, os.path.join(here, 'attribute.py'), run], capture_output=True, text=True).stdout
print(out)
line = [l for l in out.splitlines() if l.startswith('#7 Test')]
ok = (len(line) == 1 and '1 art-phase rows; 3 frame-phase rows' in out and 'frame-phase    Units driver-ticks' in out
      and 'gc gen0=+1' in line[0] and 'hook-covered 31.0' in line[0])
if ok:
    f = line[0].split()
    # window frame-ms no-art pre-row by-phases unexplained
    ok = f[2] == '120.0' and f[3] == '90.0' and f[4] == '60.0' and f[5] == '60.0' and f[6] == '30.0'
print('PASS attribute.py frame-phase gap report' if ok else 'FAIL attribute.py frame-phase gap report')
sys.exit(0 if ok else 1)
