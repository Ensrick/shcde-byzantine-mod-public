"""Explicit PBR2x direct-transport worker; loading/loop/controls/cleanup shared."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pool_readback import DirectPoolReadback


def main(*,catalog_factory=None,extra_sources=()):
    from hybrid_batch_probe import main as shared_main
    return shared_main(catalog_factory=catalog_factory,backend_scope_factory=DirectPoolReadback,
        extra_sources=(*extra_sources,Path(__file__).resolve(),HERE/"pool_readback.py",HERE/"cycles_readback.py"))


if __name__=="__main__":main()
