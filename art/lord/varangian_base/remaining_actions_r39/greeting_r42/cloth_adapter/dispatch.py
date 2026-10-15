"""Existing retained-handle V7 prepare/solve dispatch, with R42 frozen bindings."""
import argparse
from pathlib import Path

from case_common import OWN, PIPE, MONITOR, install, case_from_freeze, load, host_source


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--freeze', type=Path, required=True)
    args, _ = parser.parse_known_args()
    c = install(case_from_freeze(args.freeze))
    load('owned_process', MONITOR)
    path = PIPE / 'dispatch_v7/dispatch_v7.py'
    module = load('_r42_core_prepare_solve_dispatch', path, host_source(path))
    c.require(module.c is c, 'Host lost actual R42 contract')
    module.OWN = OWN; module.R42_MONITOR_PATH = MONITOR
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
