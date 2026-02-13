"""Module entry point for `python -m ikamva`.

This delegates to the same GUI launcher used by the console scripts.
"""

from .app import main


if __name__ == "__main__":
    raise SystemExit(main())
