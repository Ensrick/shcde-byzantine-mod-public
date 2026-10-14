"""Narrow released-arm rigid bracer floor residual on the existing full chain.
This helper does not assert skinned hand/scale or native floor acceptance.
"""
import numpy as np
from death_batch_v4 import DeathBatchV4

class FloorArmBatch(DeathBatchV4):
    def __init__(self,model,relative,worlds,palm_targets,directions,rigid_clouds,floor,margin=.001):
        super().__init__(model,relative,worlds,palm_targets,directions)
        self.clouds=rigid_clouds;self.floor=float(floor);self.margin=float(margin)

    def bracer_minima(self,values,index):
        frames=self.batch.fk_many(values,full=False);world=self.worlds[index]
        result={}
        for side in ('l','r'):
            lower=world@frames['lowerarm_'+side]
            # Every preserved actual rigid-bracer vertex is checked. No radius,
            # guessed wrist anchor, changed hierarchy or glove deformation.
            height=lower[:,2,:3]@self.clouds[side].T+lower[:,2,3,None]
            result[side]=height.min(axis=1)
        return result

    def residual(self,values,index,seed):
        original=super().residual(values,index,seed)
        if index<=48:return original
        minima=self.bracer_minima(values,index)
        parts=[original]
        for side in ('l','r'):
            parts.append((100000*np.maximum(self.floor+self.margin-minima[side],0))[:,None])
        return np.concatenate(parts,axis=1)
