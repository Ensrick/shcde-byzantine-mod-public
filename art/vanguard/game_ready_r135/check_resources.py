"""Exercise the actual resource gate at low-memory/disk and exact reserve boundaries."""
from pathlib import Path
import resources
def case(commit,disk,passes):
    try:resources.require(Path('.'),read=lambda _:dict(availableCommitBytes=commit,availablePhysicalBytes=1,diskFreeBytes=disk))
    except RuntimeError:
        assert not passes;return
    assert passes
for c,d,passed in [(0,20*2**30,False),(8*2**30-1,20*2**30,False),(20*2**30,0,False),(20*2**30,4*2**30-1,False),(8*2**30,4*2**30,True),(20*2**30,20*2**30,True)]:case(c,d,passed)
s=resources.snapshot('.');assert s['availableCommitBytes']>0 and s['diskFreeBytes']>0
print('PASS6 actual production resource-gate boundaries and live read-only Windows snapshot',s)
