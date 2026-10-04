"""Reference per-unit resting-idle selector; integrate at whole-clip seams only."""
from random import Random

class IdleSelector:
    def __init__(self,seed):
        self.rng=Random(seed)
        self.remaining=[]
        self.quiet_since_shake=4

    def next(self):
        if not self.remaining:
            self.remaining=['head_turn']*7+['head_shake']
        eligible=[i for i,k in enumerate(self.remaining)
                  if k!='head_shake' or self.quiet_since_shake>=4]
        # Seven gentle entries always allow the cooldown to clear before the
        # remaining single shake. Never relax the cooldown to empty the bag.
        if not eligible:raise RuntimeError('Idle policy cannot satisfy cooldown')
        clip=self.remaining.pop(self.rng.choice(eligible))
        self.quiet_since_shake=0 if clip=='head_shake' else self.quiet_since_shake+1
        return clip

    def state(self):
        return {'remaining':self.remaining.copy(),'quiet_since_shake':self.quiet_since_shake,
                'random_state':self.rng.getstate()}

    @classmethod
    def restore(cls,state):
        def tuples(x):return tuple(tuples(v) for v in x) if isinstance(x,(tuple,list)) else x
        if any(k not in ['head_turn','head_shake'] for k in state['remaining']):raise ValueError('Unknown idle')
        if state['remaining'].count('head_shake')>1 or state['remaining'].count('head_turn')>7:raise ValueError('Invalid remaining pool')
        if state['quiet_since_shake']<0:raise ValueError('Invalid cooldown')
        result=cls(0);result.remaining=state['remaining'].copy()
        result.quiet_since_shake=state['quiet_since_shake'];result.rng.setstate(tuples(state['random_state']))
        return result
