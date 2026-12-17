"""Command line: ``python3 -m driver run --config RUN.json --runs-dir runs --key-env VARIABLE``,
and ``python3 -m driver chainswe run|score-command|read-scores`` for ChainSWE (driver/README.md).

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
    c = sub.add_parser("chainswe", help="ChainSWE: run one sequence, or score it")
    csub = c.add_subparsers(dest="chainswe_cmd", required=True)
    cr = csub.add_parser("run", help="run one sequence on one arm on one model tier")
    cr.add_argument("--config", required=True, help="the chain's JSON configuration")
    cr.add_argument("--runs-dir", required=True)
    cr.add_argument("--key-env", required=True)
    cr.add_argument("--docker", default="docker")
    cc = csub.add_parser("score-command", help="print the scorer's command line, as JSON")
    cc.add_argument("--chain-dir", required=True)
    cc.add_argument("--harness-dir", required=True,
                    help="a checkout of C-lister/SWE-Edit at the pinned commit")
    cc.add_argument("--python", required=True, help="the Python that runs the scorer")
    cc.add_argument("--output", required=True, help="a new file for the scorer's rows")
    cc.add_argument("--audit-dir", required=True)
    cs_ = csub.add_parser("read-scores", help="read the scorer's rows into the chain's record")
    cs_.add_argument("--chain-dir", required=True)
    cs_.add_argument("--output", required=True, help="the scorer's rows")
    a = ap.parse_args(argv)
    if a.cmd == "chainswe":
        return _chainswe(a)
    cfg = load_config(a.config)
    summary = Run(cfg, DockerCliRuntime(a.docker), EnvKeySource(a.key_env), a.runs_dir).execute()
    json.dump({"run_id": summary["run_id"], "stop": summary["stop"],
               "total_tokens": summary["tokens"]["total_tokens"]}, sys.stdout)
    sys.stdout.write("\n")
    return 0


def _chainswe(a) -> int:
    from pathlib import Path

    from .benchmarks import chainswe as cs
    if a.chainswe_cmd == "run":
        cfg = cs.parse_chain_config(Path(a.config).read_bytes())
        seq = cs.load_sequence(cfg.dataset_file, cfg.continuous_id)
        s = cs.ChainRun(cfg, seq, DockerCliRuntime(a.docker), EnvKeySource(a.key_env),
                        a.runs_dir).execute()
        out = {"chain_id": s["chain_id"], "stop": s["stop"], "total_tokens": s["total_tokens"]}
    elif a.chainswe_cmd == "score-command":
        d = Path(a.chain_dir)
        summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        out = cs.scorer_argv(a.python, a.harness_dir, str(d / "predictions.jsonl"), a.output,
                             a.audit_dir, summary["continuous_id"])
    else:
        d = Path(a.chain_dir)
        out = cs.attach_scores(d, cs.read_scores(a.output, d / "predictions.jsonl"))["score"]
    json.dump(out, sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
