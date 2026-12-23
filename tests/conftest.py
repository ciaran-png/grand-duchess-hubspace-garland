"""Collection settings for the test suite."""
from __future__ import annotations

import sys

# tests/test_privacy_audit.py is shared with the sister repositories and needs Python 3.11.
# On Python 3.10 the audit is still tested, with this repository's own settings, by
# tests/test_repository_hygiene.py.
collect_ignore = ["test_privacy_audit.py"] if sys.version_info < (3, 11) else []
