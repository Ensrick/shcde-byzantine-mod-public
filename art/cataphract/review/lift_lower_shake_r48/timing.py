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
LIFT_KNOTS=[(.50,0.0),(.85,1.0),(1.20,-.65),(1.50,-.2),(1.80,0.0)]
LIFT_GAIN=2.2
PITCH_WEIGHTS={'Neck1':.28,'Neck2':.20,'Neck3':.12,'Head':.40}

def eased_knots(t,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if a<=t<b:
            u=(t-a)/(b-a)
            return x+(y-x)*(.5-.5*math.cos(math.pi*u))
    return 0.0

def shake_amount(t):return eased_knots(t,SHAKE_KNOTS)
def lift_amount(t):return eased_knots(t%PERIOD,LIFT_KNOTS)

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
    return sorted(set(range(0,COUNT,3)) | (set(range(14,34))|{10,34} if kind=='head_shake' else set()))

def durations(kind):
    phases=review_phases(kind)
    return [(b-a)*50 for a,b in zip(phases,phases[1:]+[COUNT])]
