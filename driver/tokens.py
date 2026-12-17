"""The token sum of a run.

The figure is read from ``modelUsage`` in each session's result message, never from ``usage``:
``usage`` covers the main loop only, ``modelUsage`` covers the main loop, sub-agents and internal
calls such as compaction (code.claude.com/docs/en/agent-sdk/typescript, "SDKResultMessage";
agent-sdk/cost-tracking; ATRIO docs/harness-facts.md, the row on ``modelUsage``).

A call's tokens are input + output + cache reads + cache writes (consult atrio-20261217-2, part 4:
"cache reads included"). ``thinkingTokens`` and the 5m/1h cache-write split are not added: the
documented type lists them beside the four counted fields, and they are read here as breakdowns
of output and of cache writes. NOT VERIFIED on a real result; see the lane file.

Resumed sessions: a result of a run that resumes a session already carries the session's earlier
spend, so "read the latest result for the session total; summing results double counts"
(agent-sdk/cost-tracking, "Accumulate costs across multiple calls"). The ledger therefore keeps,
per session id, the largest total seen (which is the latest while totals only grow), and sums
across session ids. A later result whose total is lower is kept as a warning: the docs say a
crashed call can end with a zeroed ``modelUsage`` (cost-tracking, last section).

Which figure is cumulative: every ``modelUsage`` figure a result carries is the session's running
total from its first launch, so a session's final figure is taken once and never added to its
earlier ones. This holds only from Claude Code v2.1.277: "Before v2.1.277, a session that you
resumed through the SDK or ``claude -p`` started its totals at zero", and totals are saved only
"when the process exits normally" (cost-tracking). On an older version, or after a launch that did
not exit normally, a resumed result holds only its own launch's spend and this rule undercounts.
The run warns when the CLI is older than ``CUMULATIVE_SINCE`` and when a resumed launch's figure is
not above the one before it (run.py). NOT VERIFIED on a real run; see the lane file.

Spend in dollars is kept the same way, from each result's ``total_cost_usd``, only to pass what
is left of the run's ``--max-budget-usd`` to the next launch (run.py, ``Run._launch_budget``).
"""

from __future__ import annotations

# The first Claude Code version whose resumed results carry the session's earlier totals.
CUMULATIVE_SINCE = (2, 1, 277)

COUNTED_FIELDS = ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")

# The same four, in the snake_case of the per-message ``usage`` objects on assistant events.
_MESSAGE_FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens",
                   "cache_creation_input_tokens")


def _int(v) -> int:
    return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else 0


def model_usage_tokens(result: dict) -> dict[str, int]:
    """Tokens per model in one result message, from its ``modelUsage``."""
    mu = result.get("modelUsage")
    if not isinstance(mu, dict):
        return {}
    out = {}
    for model, figures in mu.items():
        if isinstance(figures, dict):
            out[model] = sum(_int(figures.get(f)) for f in COUNTED_FIELDS)
    return out


def result_total(result: dict) -> int:
    return sum(model_usage_tokens(result).values())


class TokenLedger:
    """Tokens per session id, and the run's sum over sessions."""

    def __init__(self) -> None:
        self._best: dict[str, dict] = {}      # session id -> the result with the largest total
        self._lower: dict[str, int] = {}      # session id -> live lower bound, when no result came
        self._cost: dict[str, float] = {}     # session id -> the largest total_cost_usd seen
        self.warnings: list[str] = []

    def add_result(self, result: dict) -> None:
        sid = result.get("session_id")
        if not isinstance(sid, str) or not sid:
            self.warnings.append("a result without a session_id was not counted")
            return
        self._lower.pop(sid, None)
        cost = result.get("total_cost_usd")
        if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost > 0:
            self._cost[sid] = max(float(cost), self._cost.get(sid, 0.0))
        prev = self._best.get(sid)
        if prev is None or result_total(result) >= result_total(prev):
            self._best[sid] = result
        else:
            self.warnings.append(
                f"session {sid}: a later result reports {result_total(result)} tokens, below the "
                f"{result_total(prev)} seen before; the larger figure is kept")

    def add_lower_bound(self, session_id: str, tokens: int) -> None:
        """A session that ended with no result: keep the live estimate, marked as a lower bound."""
        if session_id in self._best:
            return
        self._lower[session_id] = max(tokens, self._lower.get(session_id, 0))
        self.warnings.append(
            f"session {session_id}: no result message; {tokens} tokens from assistant messages, "
            "main loop only, a lower bound")

    def has_result(self, session_id: str) -> bool:
        return session_id in self._best

    def session_total(self, session_id: str) -> int:
        if session_id in self._best:
            return result_total(self._best[session_id])
        return self._lower.get(session_id, 0)

    def spent_usd(self) -> float:
        """The run's spend so far: per session id the largest ``total_cost_usd``, summed. A launch
        that ended with no result is not in it: its spend is unknown to the driver."""
        return sum(self._cost.values())

    def total(self) -> int:
        return (sum(result_total(r) for r in self._best.values())
                + sum(self._lower.values()))

    def summary(self) -> dict:
        sessions = {}
        for sid, r in self._best.items():
            sessions[sid] = {"tokens": result_total(r), "by_model": model_usage_tokens(r),
                             "source": "modelUsage of the session's latest result, cumulative"}
        for sid, n in self._lower.items():
            sessions[sid] = {"tokens": n, "by_model": {},
                             "source": "lower bound from assistant messages; no result"}
        return {
            "total_tokens": self.total(),
            "counted": list(COUNTED_FIELDS),
            "method": ("per session id the latest (largest) modelUsage total, which is the "
                       "session's cumulative figure over all its launches, taken once; summed "
                       "over session ids"),
            "spent_usd": round(self.spent_usd(), 6),
            "sessions": sessions,
            "warnings": list(self.warnings),
        }


class LiveEstimate:
    """A running lower bound for the session in progress, from assistant messages.

    It exists only so that the token safety stop can fire inside a long turn, before any result
    arrives. Each assistant message id is counted once. It undercounts, so it is never the
    reported figure (that comes from ``modelUsage``): the per-step ``output_tokens`` on assistant
    messages "is a placeholder" (agent-sdk/cost-tracking), and internal calls such as compaction
    print no assistant message. Sub-agents' assistant messages do appear in stream-json, with
    ``parent_tool_use_id`` set (headless, "Follow subagent messages"), so some sub-agent spend may
    be in it; it is not known to be all of it. That assistant events in stream-json carry
    ``message.id`` and ``message.usage`` is read from the SDK's per-step breakdown
    (agent-sdk/cost-tracking); NOT VERIFIED on the CLI's stream.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, int] = {}

    def add_event(self, event: dict) -> None:
        msg = event.get("message")
        if not isinstance(msg, dict):
            return
        mid, usage = msg.get("id"), msg.get("usage")
        if not isinstance(mid, str) or not isinstance(usage, dict):
            return
        n = sum(_int(usage.get(f)) for f in _MESSAGE_FIELDS)
        self._by_id[mid] = max(n, self._by_id.get(mid, 0))

    def total(self) -> int:
        return sum(self._by_id.values())

    def reset(self) -> None:
        self._by_id.clear()
