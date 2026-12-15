"""Nexa Compressor - Windows desktop application entry point.

Launches the application via the shared bootstrap in ``app.core.application``.
"""

import sys

from app.core.application import main

if __name__ == "__main__":
    sys.exit(main())
