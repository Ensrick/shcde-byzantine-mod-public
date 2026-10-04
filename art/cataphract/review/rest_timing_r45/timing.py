"""Independent clocks for this mounted-rest review; seconds, never scene frames."""
import math
PERIOD=3.6
HORSE_PERIOD=1.8
FPS=20
COUNT=72
# Keep the previous 150 ms horse preview cadence, with 50 ms sampling through
# the complete brief accent. This changes review sampling, not motion clocks.
REVIEW_PHASES=sorted(set(range(0,COUNT,3)) | set(range(14,27)))
REVIEW_DURATIONS=[(b-a)*50 for a,b in zip(REVIEW_PHASES,REVIEW_PHASES[1:]+[COUNT])]
JERK_START=.70
JERK_ATTACK=.20
JERK_RECOVERY=.40
JERK_GAIN=1.65

def clocks(seconds):
    t=seconds%PERIOD
    rider_phase=12*t/PERIOD
    horse_frame=30*(.5-.5*math.cos(2*math.pi*t/HORSE_PERIOD))
    elapsed=t-JERK_START
    if 0<=elapsed<JERK_ATTACK:
        u=elapsed/JERK_ATTACK
        head_frame=20*(.5-.5*math.cos(math.pi*u))
    elif JERK_ATTACK<=elapsed<JERK_ATTACK+JERK_RECOVERY:
        u=(elapsed-JERK_ATTACK)/JERK_RECOVERY
        head_frame=20+80*(.5-.5*math.cos(math.pi*u))
    else:
        head_frame=None
    return rider_phase,horse_frame,head_frame
