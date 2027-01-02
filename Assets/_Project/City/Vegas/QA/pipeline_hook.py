#!/usr/bin/env python3
"""Coordinator hook: run Vegas QA as a pipeline stage.

The shared pipeline should call this file. It does not edit coordinator code.

    python3 Assets/_Project/City/Vegas/QA/pipeline_hook.py --stage validate
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
VALIDATE = Path(__file__).resolve().parent / "Tools" / "validate_vegas.py"
SWEEP = Path(__file__).resolve().parent / "Tools" / "sweep_branches.py"
STATUS = Path(__file__).resolve().parent / "Tools" / "write_status.py"
JSON_OUT = ROOT / "Assets/_Project/City/Data/vegas/qa/last_run.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="validate", choices=("validate", "sweep", "status", "all"))
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    cmds = []
    if args.stage in {"validate", "all"}:
        cmd = [sys.executable, str(VALIDATE), "--json-out", str(JSON_OUT)]
        if args.strict:
            cmd.append("--strict")
        cmds.append(cmd)
    if args.stage in {"sweep", "all"}:
        cmds.append([sys.executable, str(SWEEP), "--include-head"])
    if args.stage in {"status", "all"}:
        cmds.append([sys.executable, str(STATUS)])
    code = 0
    for cmd in cmds:
        proc = subprocess.run(cmd, cwd=str(ROOT))
        code = proc.returncode or code
    return code


if __name__ == "__main__":
    raise SystemExit(main())
