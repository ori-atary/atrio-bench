"""The configuration files under ``configs/``: each is valid JSON, the benchmark file agrees with
ChainSWE's adapter, and each run template loads through the driver once its open values are set.

A run template marks every value the design leaves open with ``{"OPEN": "..."}``, which both
loaders refuse, so a template cannot be run as it stands. To check the parts the design fixes, the
test fills those values with the TEST-ONLY values below, in memory, and loads the result through
``parse_chain_config`` and each step's configuration through ``driver/config.py``. Nothing here
starts a container or reads the network.
"""

import json
import re
import unittest
from pathlib import Path

from driver.benchmarks import chainswe as cs
from driver.config import ConfigError, parse_config
from driver.tests.fakes import FIXTURES

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
README = CONFIGS / "README.md"
ROWS = FIXTURES / "chainswe_rows.jsonl"
CID = "owner_proj_20240101_0000000000000000"

# TEST-ONLY values, never a run's: they stand in for the open values so the fixed ones can be loaded.
TEST_ONLY = {
    "chain_id": "test-only-chain", "dataset_file": "test-only-rows.jsonl", "split": "len_3",
    "continuous_id": CID, "model": "test-only-model", "permission_mode": "default",
    "container_user": "test-only-user", "step_wall_clock_limit_s": 1, "max_budget_usd": 1,
}


def is_open(v) -> bool:
    return isinstance(v, dict) and set(v) == {"OPEN"} and isinstance(v["OPEN"], str)


def open_keys(v, key=None) -> list:
    """The key of every ``{"OPEN": ...}`` value at any depth; a list's items take the list's key."""
    if is_open(v):
        return [key]
    if isinstance(v, dict):
        return [k2 for k, x in v.items() for k2 in open_keys(x, k)]
    if isinstance(v, list):
        return [k2 for x in v for k2 in open_keys(x, key)]
    return []


def load(path: Path) -> dict:
    d = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise AssertionError(f"{path.name}: not a JSON object")
    return d


def all_files():
    return sorted(CONFIGS.rglob("*.json"))


def run_templates():
    return sorted((CONFIGS / "chains").glob("*.json"))


class ConfigFilesTest(unittest.TestCase):
    def test_every_file_is_a_json_object(self):
        files = all_files()
        self.assertTrue(files)
        for p in files:
            with self.subTest(file=p.relative_to(CONFIGS).as_posix()):
                load(p)

    def test_no_machine_path_in_any_file(self):
        bad = re.compile(r"[A-Za-z]:[\\/]|/Users/|/home/|\\\\")
        for p in all_files() + [README]:
            with self.subTest(file=p.name):
                self.assertIsNone(bad.search(p.read_text(encoding="utf-8")))

    def test_every_open_field_is_listed_in_the_readme(self):
        text = README.read_text(encoding="utf-8")
        found = 0
        for p in all_files():
            for k in open_keys(load(p)):
                found += 1
                with self.subTest(file=p.name, field=k):
                    self.assertIn(f"`{k}`", text)
        self.assertTrue(found)


class ArmFilesTest(unittest.TestCase):
    def test_three_arms_each_with_a_kind_the_adapter_knows(self):
        arms = {p.stem: load(p) for p in sorted((CONFIGS / "arms").glob("*.json"))}
        self.assertEqual(set(arms), {"plain", "standardized", "atrio"})
        for name, d in arms.items():
            with self.subTest(arm=name):
                self.assertEqual(d["arm"], name)
                self.assertIn(d["arm_kind"], cs.ARM_KINDS)
                self.assertIn("arm", d["sources"])
        self.assertEqual(arms["atrio"]["arm_kind"], "atrio")
        self.assertEqual({arms["plain"]["arm_kind"], arms["standardized"]["arm_kind"]}, {"single"})

    def test_the_rules_for_every_arm_are_the_same_in_each_file(self):
        rules = [load(p)["fixed_for_every_arm"] for p in sorted((CONFIGS / "arms").glob("*.json"))]
        self.assertTrue(all(r == rules[0] for r in rules))


class ChainSWEFileTest(unittest.TestCase):
    def test_the_benchmark_file_agrees_with_the_adapter(self):
        d = load(CONFIGS / "benchmarks" / "chainswe.json")
        self.assertEqual(d["dataset"], cs.DATASET)
        self.assertEqual(d["dataset_revision"], cs.DATASET_REVISION)
        self.assertEqual(tuple(d["splits"]), cs.SPLITS)
        self.assertEqual(d["harness"], cs.HARNESS)
        self.assertEqual(d["harness_commit"], cs.HARNESS_COMMIT)
        self.assertEqual(d["scorer"], cs.SCORER)
        self.assertIn(d["mode"], cs.MODES)
        self.assertEqual(d["scorer_test_timeout_s"], cs.SCORER_TEST_TIMEOUT_S)
        self.assertTrue(is_open(d["split"]))


class RunTemplatesTest(unittest.TestCase):
    def setUp(self):
        self.templates = {p.name: load(p) for p in run_templates()}

    def test_one_template_per_arm(self):
        arms = {load(p)["arm"]: load(p)["arm_kind"] for p in (CONFIGS / "arms").glob("*.json")}
        got = {d["arm"]: d["arm_kind"] for d in self.templates.values()}
        self.assertEqual(got, arms)

    def test_the_templates_differ_only_in_the_arm(self):
        def rest(d):
            return {k: v for k, v in d.items() if k not in ("arm", "arm_kind")}
        first = rest(next(iter(self.templates.values())))
        for name, d in self.templates.items():
            with self.subTest(template=name):
                self.assertEqual(rest(d), first)

    def test_a_template_with_open_values_is_refused(self):
        for name, d in self.templates.items():
            with self.subTest(template=name), self.assertRaises(ConfigError):
                cs.parse_chain_config(json.dumps(d).encode("utf-8"))

    def test_the_open_values_are_exactly_those_the_test_fills(self):
        for name, d in self.templates.items():
            with self.subTest(template=name):
                self.assertEqual({k for k, v in d.items() if is_open(v)}, set(TEST_ONLY))

    def test_filled_in_memory_each_loads_and_each_step_loads_through_config_py(self):
        seq = cs.load_sequence(ROWS, CID)
        for name, d in self.templates.items():
            with self.subTest(template=name):
                filled = {k: (TEST_ONLY[k] if is_open(v) else v) for k, v in d.items()}
                c = cs.parse_chain_config(json.dumps(filled).encode("utf-8"))
                self.assertEqual((c.arm, c.arm_kind, c.mode), (d["arm"], d["arm_kind"],
                                                                "sequential"))
                # The smoke run: no safety stop yet; it is set from what the smoke run measures.
                self.assertTrue(c.smoke_run)
                self.assertIsNone(c.token_safety_stop)
                for bug in seq.bugs:
                    rc = parse_config(cs.step_config(c, seq, bug, "/testbed", None, 1.0))
                    self.assertEqual(rc.arm, d["arm"])
                    self.assertEqual(rc.prompt, bug.problem_statement)
                    self.assertTrue(rc.smoke_run)
                    self.assertIsNone(rc.token_safety_stop)


if __name__ == "__main__":
    unittest.main()
