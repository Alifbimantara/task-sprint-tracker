"""Entry point for `python -m task_tracker`."""

from __future__ import annotations

import sys

from task_tracker.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
