"""The driver's own log: one JSON object per line, each with a UTC timestamp.

Events: ``container_started``, ``agent_user``, ``settings_written``, ``cli_version``, ``launch``,
``signal``, ``session_end``, ``answer``, ``stop``, ``collect``, ``secret_found``,
``container_removed``, ``error``, ``secret_check``.

An ``answer`` event carries the per-question fields of method/scripted-ceo-records-draft.md,
"What the driver logs per question" (``run``, ``arm``, ``task``, ``step``, ``records_hash``,
``session``, ``n``, ``at``, ``question``, ``matched``, ``reply`` and the rest). This lane writes no
answer itself; the scripted CEO (a later lane) supplies the fields through ``run.Turn.answer``.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .credential import Redactor


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class DriverLog:
    def __init__(self, path: Path, redactor: Redactor,
                 now: Callable[[], str] = utc_now_iso) -> None:
        self.path = path
        self._redactor = redactor
        self._now = now

    def event(self, kind: str, **fields) -> dict:
        record = {"ts": self._now(), "event": kind, **fields}
        line = self._redactor.redact(json.dumps(record, ensure_ascii=False, sort_keys=False))
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
        return record

    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l]
