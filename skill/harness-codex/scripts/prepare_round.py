#!/usr/bin/env python3
"""Wrapper for `harness-codex prepare-round`."""

import sys

from harness_codex.cli import main


if __name__ == "__main__":
    sys.argv.insert(1, "prepare-round")
    raise SystemExit(main())
