"""Package execution entry point supporting ``python -m perennial``."""

from __future__ import annotations

from perennial.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
