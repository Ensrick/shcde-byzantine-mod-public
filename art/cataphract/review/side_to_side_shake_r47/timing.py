"""Two distinct horse head idles; unchanged rider and horse body clocks."""
import math
PERIOD=3.6
HORSE_PERIOD=1.8
FPS=20
COUNT=72
START=.7
SHAKE_GAIN=2.65
# One bounded shake burst, with a smaller settling pass rather than more idles.
SHAKE_KNOTS=[(.70,0.0),(.90,1.0),(1.15,-.9),(1.40,.3),(1.65,0.0)]

def shake_amount(t):
    for (a,x),(b,y) in zip(SHAKE_KNOTS,SHAKE_KNOTS[1:]):
        if a<=t<b:
            u=(t-a)/(b-a)
            return x+(y-x)*(.5-.5*math.cos(math.pi*u))
    return 0.0

def clocks(seconds,kind):
    t=seconds%PERIOD
    rider=12*t/PERIOD
    body=30*(.5-.5*math.cos(2*math.pi*t/HORSE_PERIOD))
    if kind=='head_turn':
        head=30*(.5-.5*math.cos(2*math.pi*t/PERIOD))
        gain=1.0
    elif kind=='head_shake':
        head=20.0
        gain=SHAKE_GAIN*shake_amount(t)
    else:raise ValueError(kind)
    return rider,body,head,gain

def review_phases(kind):
    return sorted(set(range(0,COUNT,3)) | (set(range(14,34)) if kind=='head_shake' else set()))

def durations(kind):
    phases=review_phases(kind)
    return [(b-a)*50 for a,b in zip(phases,phases[1:]+[COUNT])]
