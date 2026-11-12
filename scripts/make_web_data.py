"""Build (or rebuild) the web interface's structure export in the git-ignored cache.

    python scripts/make_web_data.py            # download if missing, export, check
    python scripts/make_web_data.py --force    # download again and re-export

Same as ``python -m piezo1.web.structure_cache``; kept so the old command still works. The export itself is
``piezo1.web.export``; the cache, downloads and checks are ``piezo1.web.structure_cache``.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from piezo1.web.structure_cache import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
