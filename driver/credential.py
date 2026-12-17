"""Where the API key comes from, and how it is kept out of every record.

The driver never reads a key from a file it names: a ``KeySource`` hands it over at run time.
``EnvKeySource`` reads it from the driver's own environment. The key then reaches the container
only as an environment variable of the one ``exec`` that starts Claude Code (see
``runtime.DockerCliRuntime``), and everything the driver writes passes through a ``Redactor``.
What this does and does not prove is in driver/README.md, "The credential".
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

REDACTED = "[REDACTED]"


class KeySource(ABC):
    @abstractmethod
    def get_key(self) -> str:
        """Return the API key. Called once per run."""


class EnvKeySource(KeySource):
    """The key from a variable in the driver's own environment, named by the operator."""

    def __init__(self, variable: str) -> None:
        self.variable = variable

    def get_key(self) -> str:
        # Stripped: a key with a trailing newline or space would otherwise be redacted only in
        # that form, and the bare key, as an unquoted ``echo $VAR`` prints it, would pass.
        v = os.environ.get(self.variable, "").strip()
        if not v:
            raise RuntimeError(f"the driver's environment has no value in {self.variable}")
        return v


class Redactor:
    """Replaces each secret with a marker in text, and finds secrets in bytes."""

    def __init__(self, secrets: list[str]) -> None:
        self._secrets = [s for s in secrets if s]
        if any(len(s) < 8 for s in self._secrets):
            raise ValueError("a secret shorter than 8 characters cannot be redacted safely")

    def redact(self, text: str) -> str:
        for s in self._secrets:
            text = text.replace(s, REDACTED)
        return text

    def found_in(self, data: bytes) -> bool:
        return any(s.encode("utf-8") in data for s in self._secrets)
