"""Explicit finite action-scope worker; qualified phase worker stays unchanged."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def main(*,catalog_factory=None,extra_sources=()):
    from hybrid_batch_probe import main as shared_main
    from action_readback import ActionPoolReadback
    return shared_main(catalog_factory=catalog_factory,backend_scope_factory=ActionPoolReadback,
        backend_scope_lifetime="action",extra_sources=(*extra_sources,Path(__file__).resolve(),
        HERE/"action_readback.py",HERE/"pool_readback.py",HERE/"cycles_readback.py"))


if __name__=="__main__":main()
