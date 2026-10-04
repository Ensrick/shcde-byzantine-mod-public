"""Two distinct horse head idles; unchanged rider and horse body clocks."""
import math
PERIOD=3.6
HORSE_PERIOD=1.8
FPS=20
COUNT=72
START=.7
ONSET=.2
RECOVERY=.4
SHAKE_GAIN=2.65

def clocks(seconds,kind):
    t=seconds%PERIOD
    rider=12*t/PERIOD
    body=30*(.5-.5*math.cos(2*math.pi*t/HORSE_PERIOD))
    if kind=='head_turn':
        head=30*(.5-.5*math.cos(2*math.pi*t/PERIOD))
        gain=1.0
    elif kind=='head_shake':
        elapsed=t-START
        if 0<=elapsed<ONSET:
            u=elapsed/ONSET
            head=20*(.5-.5*math.cos(math.pi*u))
        elif ONSET<=elapsed<ONSET+RECOVERY:
            u=(elapsed-ONSET)/RECOVERY
            # Reverse the same monotonic onset. The rest of the donor clip
            # contains another directional excursion and is deliberately absent.
            head=20*(.5+.5*math.cos(math.pi*u))
        else:head=0.0
        gain=SHAKE_GAIN
    else:raise ValueError(kind)
    return rider,body,head,gain

def review_phases(kind):
    return sorted(set(range(0,COUNT,3)) | (set(range(14,27)) if kind=='head_shake' else set()))

def durations(kind):
    phases=review_phases(kind)
    return [(b-a)*50 for a,b in zip(phases,phases[1:]+[COUNT])]
