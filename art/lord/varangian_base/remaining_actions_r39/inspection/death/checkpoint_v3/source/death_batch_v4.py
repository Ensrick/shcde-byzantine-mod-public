"""Fresh numerical held-closure accuracy margin; original V2 helper untouched."""
from death_batch_v2 import DeathBatch,fit_batch

class DeathBatchV4(DeathBatch):
    def residual(self,values,index,seed):
        rows=super().residual(values,index,seed)
        if index<=42:
            rows[:,:3]*=2
            rows[:,3:12]*=6
        return rows
