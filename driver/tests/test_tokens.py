import json
import unittest

from driver.tokens import LiveEstimate, TokenLedger, model_usage_tokens, result_total
from driver.tests.fakes import fixture_json, fixture_lines


def plain_result() -> dict:
    return json.loads(fixture_lines("stream_plain.jsonl")[-1])


class TokenSumTest(unittest.TestCase):
    def test_per_model_figure_counts_cache_reads_and_writes(self):
        by_model = model_usage_tokens(plain_result())
        self.assertEqual(by_model, {"main-model-id": 30 + 500 + 11000 + 1000,
                                    "subagent-model-id": 40 + 800 + 3000 + 500})

    def test_sub_agents_counted_and_plain_usage_ignored(self):
        r = plain_result()
        usage_only = sum(r["usage"].values())
        self.assertEqual(usage_only, 12530)
        self.assertEqual(result_total(r), 16870)  # the sub-agent's 4340 is in modelUsage only

    def test_thinking_tokens_not_added_twice(self):
        # thinkingTokens is read as part of outputTokens; it is not one of the counted fields.
        self.assertEqual(model_usage_tokens(plain_result())["subagent-model-id"], 4340)

    def test_sessions_are_summed(self):
        a = plain_result()
        b = dict(a, session_id="sess-bbbb")
        ledger = TokenLedger()
        ledger.add_result(a)
        ledger.add_result(b)
        self.assertEqual(ledger.total(), 2 * 16870)

    def test_a_resumed_session_is_not_double_counted(self):
        ledger = TokenLedger()
        ledger.add_result(plain_result())
        ledger.add_result(fixture_json("result_resumed.json"))
        self.assertEqual(ledger.total(), 18975)
        self.assertEqual(ledger.summary()["sessions"]["sess-aaaa"]["tokens"], 18975)

    def test_spend_is_the_latest_cost_per_session_summed(self):
        ledger = TokenLedger()
        ledger.add_result(plain_result())                       # sess-aaaa, 0.05
        ledger.add_result(fixture_json("result_resumed.json"))  # sess-aaaa, 0.08 cumulative
        ledger.add_result(dict(plain_result(), session_id="sess-bbbb", total_cost_usd=0.02))
        self.assertAlmostEqual(ledger.spent_usd(), 0.10)
        self.assertIn("cumulative", ledger.summary()["method"])

    def test_a_lower_later_figure_is_kept_out_and_warned(self):
        ledger = TokenLedger()
        ledger.add_result(plain_result())
        zeroed = dict(plain_result(), subtype="error_during_execution", modelUsage={})
        ledger.add_result(zeroed)
        self.assertEqual(ledger.total(), 16870)
        self.assertTrue(any("below" in w for w in ledger.warnings))

    def test_a_session_with_no_result_is_a_marked_lower_bound(self):
        ledger = TokenLedger()
        ledger.add_lower_bound("sess-cccc", 500)
        s = ledger.summary()["sessions"]["sess-cccc"]
        self.assertEqual(s["tokens"], 500)
        self.assertIn("lower bound", s["source"])
        ledger.add_result(dict(plain_result(), session_id="sess-cccc"))
        self.assertEqual(ledger.total(), 16870)

    def test_a_result_without_session_id_is_not_counted(self):
        ledger = TokenLedger()
        r = plain_result()
        del r["session_id"]
        ledger.add_result(r)
        self.assertEqual(ledger.total(), 0)
        self.assertEqual(len(ledger.warnings), 1)


class LiveEstimateTest(unittest.TestCase):
    def test_each_message_id_counted_once(self):
        live = LiveEstimate()
        for line in fixture_lines("stream_plain.jsonl"):
            ev = json.loads(line)
            if ev["type"] == "assistant":
                live.add_event(ev)
        self.assertEqual(live.total(), 6210 + 6320)
        live.reset()
        self.assertEqual(live.total(), 0)


if __name__ == "__main__":
    unittest.main()
