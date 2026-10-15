"""Existing retained-handle V8 streamed saved audit; no R41 actor proof reuse."""
import argparse
from pathlib import Path

from case_common import (OWN, PIPE, MONITOR, install, case_from_freeze, load,
                         host_source, preload_core_dispatch)


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--solve-freeze', type=Path, required=True)
    args, _ = parser.parse_known_args()
    c = install(case_from_freeze(args.solve_freeze))
    preload_core_dispatch()
    load('owned_process', MONITOR)
    path = PIPE / 'saved_audit_v8/run_saved_audit_v8.py'
    module = load('_r42_core_saved_audit_dispatch', path, host_source(path))
    c.require(module.c is c, 'Saved audit host lost actual R42 contract')
    module.OWN = OWN; module.R42_MONITOR_PATH = MONITOR
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
