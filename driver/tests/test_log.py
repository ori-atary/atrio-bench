import json
import shutil
import tempfile
import unittest
from pathlib import Path

from driver.credential import Redactor
from driver.log import DriverLog
from driver.tests.fakes import FAKE_KEY


class DriverLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_one_json_line_per_event_with_timestamp_and_no_key(self):
        log = DriverLog(self.tmp / "d.jsonl", Redactor([FAKE_KEY]), now=lambda: "T0")
        log.event("launch", argv=["x"], note=f"key {FAKE_KEY}")
        log.event("stop", reason="wall_clock")
        lines = (self.tmp / "d.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(l)["event"] for l in lines], ["launch", "stop"])
        self.assertEqual(json.loads(lines[0])["ts"], "T0")
        self.assertNotIn(FAKE_KEY, "".join(lines))
        self.assertIn("[REDACTED]", lines[0])

    def test_short_secret_refused(self):
        with self.assertRaises(ValueError):
            Redactor(["abc"])


if __name__ == "__main__":
    unittest.main()
