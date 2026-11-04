"""One full pose through the maintained runner and explicit constructor injection.

Requires its reviewed optional capture_factory hook. No class swaps, instance
patching, bootstrap duplication or historical archive compatibility relaxation.
"""
import inspect
import argparse
import json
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
    from hybrid_batch_probe import main as shared_main, pin_sources
    from pool_readback import DirectPoolReadback
    from source_file_hashes import SourceFileHashScope
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--out",required=True,type=Path)
    args,_=parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    root=HERE.parents[1]
    source_path=root/"art/cataphract/review/relaxed_idle_r109/native.py"
    scope=SourceFileHashScope(source_path)
    def capture_factory(*positional,**options):
        # The maintained runner has already passed START and imported the exact
        # frozen recipe. The scope remains live through all its cleanup paths.
        import loadout
        pinned=pin_sources(args.source_ref,paths=[source_path])
        scope.bind(loadout.n,expected_sha256=pinned[source_path.relative_to(root).as_posix()]["sha256"])
        return resident_capture_factory(*positional,**options)
    helpers=("resident_full_probe.py","resident_pool.py","camera_geometry_keeper.py",
             "pool_readback.py","cycles_readback.py","shield_pool.py","shield_library_cache.py",
             "source_file_hashes.py")
    try:
        with scope:
            return shared_main(capture_factory=capture_factory,backend_scope_factory=DirectPoolReadback,
                extra_sources=tuple(HERE/name for name in helpers))
    finally:
        # No output before START/actual binding. Preserve the shared-runner
        # error if publishing its additional, bounded cleanup evidence fails.
        if scope.bound:
            primary=sys.exc_info()[1]
            try:
                report=dict(scope.report(),source_ref=args.source_ref)
                raw=(json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
                if len(raw)>16384: raise RuntimeError("Source SHA receipt exceeds16KiB")
                target=args.out/"SOURCE_FILE_HASHES.json"
                if target.exists(): raise RuntimeError("Preserve previous source SHA receipt")
                with target.open("xb") as stream: stream.write(raw)
            except BaseException as error:
                if primary is not None: primary.add_note("Source SHA receipt: "+repr(error))
                else: raise


if __name__=="__main__":
    main()
