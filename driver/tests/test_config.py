import json
import unittest

from driver.config import ConfigError, parse_config


def base(**over) -> dict:
    d = {
        "run_id": "smoke-001", "task_id": "task-x", "image": "bench/task-x:frozen",
        "arm": "plain", "model": "sonnet", "prompt": "Solve the task.", "repo_dir": "/work/repo",
        "permission_mode": "bypassPermissions", "wall_clock_limit_s": 3600,
        "token_safety_stop": 5000000, "max_budget_usd": 20, "container_user": "agent",
    }
    d.update(over)
    return d


def raw(d: dict) -> bytes:
    return json.dumps(d, indent=1).encode("utf-8")


class ConfigTest(unittest.TestCase):
    def test_valid_config_and_raw_bytes_kept(self):
        b = raw(base())
        c = parse_config(b)
        self.assertEqual((c.run_id, c.model, c.token_safety_stop), ("smoke-001", "sonnet", 5000000))
        self.assertEqual(c.raw, b)
        self.assertEqual(c.config_dir, "/tmp/atrio-bench-cc-config/smoke-001")

    def test_missing_value_refused(self):
        d = base()
        del d["image"]
        with self.assertRaises(ConfigError):
            parse_config(raw(d))

    def test_safety_stop_must_be_given(self):
        d = base()
        del d["token_safety_stop"]
        with self.assertRaises(ConfigError):
            parse_config(raw(d))

    def test_unset_safety_stop_only_for_the_smoke_run(self):
        with self.assertRaises(ConfigError):
            parse_config(raw(base(token_safety_stop=None)))
        c = parse_config(raw(base(token_safety_stop=None, smoke_run=True)))
        self.assertIsNone(c.token_safety_stop)

    def test_wrong_values_refused(self):
        for over in ({"permission_mode": "yolo"}, {"run_id": "a/b"}, {"repo_dir": "work"},
                     {"max_budget_usd": 0}, {"wall_clock_limit_s": True},
                     {"token_safety_stop": 1.5}, {"smoke_run": "yes"}):
            with self.subTest(over=over), self.assertRaises(ConfigError):
                parse_config(raw(base(**over)))

    def test_the_agent_user_must_be_given_and_not_root(self):
        d = base()
        del d["container_user"]
        with self.assertRaises(ConfigError):
            parse_config(raw(d))
        for user in ("root", "0", "0:0", "root:agent", "", " "):
            with self.subTest(user=user), self.assertRaises(ConfigError):
                parse_config(raw(base(container_user=user)))
        self.assertEqual(parse_config(raw(base(container_user="1000:1000"))).container_user,
                         "1000:1000")

    def test_not_json_refused(self):
        with self.assertRaises(ConfigError):
            parse_config(b"{not json")


if __name__ == "__main__":
    unittest.main()
