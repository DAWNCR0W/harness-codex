#!/usr/bin/env python3
"""Wrapper for `harness-codex validate`."""

import sys

from harness_codex.cli import main


if __name__ == "__main__":
    sys.argv.insert(1, "validate")
    raise SystemExit(main())
