"""Command line: ``python3 -m driver run --config RUN.json --runs-dir runs --key-env VARIABLE``.

The key is read from the driver's own environment variable named by ``--key-env``; no key and no
key file path is ever given on the command line. Not yet run against a real container: see the
lane file, board/lanes/d1-driver-core.md.
"""

from __future__ import annotations

import argparse
import json
import sys

from .config import load_config
from .credential import EnvKeySource
from .run import Run
from .runtime import DockerCliRuntime


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="driver")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run one task on one arm on one model tier")
    r.add_argument("--config", required=True, help="the run's JSON configuration")
    r.add_argument("--runs-dir", required=True, help="where the run folder is written")
    r.add_argument("--key-env", required=True,
                   help="the name of the driver's environment variable that holds the API key")
    r.add_argument("--docker", default="docker", help="the Docker CLI to use")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    summary = Run(cfg, DockerCliRuntime(a.docker), EnvKeySource(a.key_env), a.runs_dir).execute()
    json.dump({"run_id": summary["run_id"], "stop": summary["stop"],
               "total_tokens": summary["tokens"]["total_tokens"]}, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
