"""One full pose through the maintained runner and explicit constructor injection.

Requires its reviewed optional capture_factory hook. No class swaps, instance
patching, bootstrap duplication or historical archive compatibility relaxation.
"""
import inspect
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def resident_capture_factory(item,scratch,*,enabled=False,full_inventory=False,**kwargs):
    if type(enabled) is not bool or full_inventory is not True or kwargs.get("selected") is not None:
        raise ValueError("Resident prototype requires explicit full inventory and no subset")
    import hybrid_batch as batch
    from resident_pool import ResidentCaptureMixin
    if enabled:
        import shield_pool
        # Named, repository-owned constructor seam, pinned by the runner and
        # directly contract-tested. No third-party/private native introspection.
        if tuple(inspect.signature(shield_pool._capture_class).parameters)!=("batch",):
            raise RuntimeError("Owned pristine capture-class contract changed")
        parent=shield_pool._capture_class(batch)
    else:
        parent=batch.FullHybridFaceBatchCapture
    if not isinstance(parent,type) or not issubclass(parent,batch._Pool) or parent.full_source is not True:
        raise RuntimeError("Expected original full-inventory pool constructor")
    class ResidentFullPool(ResidentCaptureMixin,parent):
        pass
    return ResidentFullPool(item,scratch,**kwargs)


def main():
    from hybrid_batch_probe import main as shared_main
    from pool_readback import DirectPoolReadback
    helpers=("resident_full_probe.py","resident_pool.py","camera_geometry_keeper.py",
             "pool_readback.py","cycles_readback.py","shield_pool.py","shield_library_cache.py")
    return shared_main(capture_factory=resident_capture_factory,backend_scope_factory=DirectPoolReadback,
        extra_sources=tuple(HERE/name for name in helpers))


if __name__=="__main__":
    main()
