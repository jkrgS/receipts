"""One Hypothesis profile for the property tests: repeatable runs that write nothing."""

import atexit
import tempfile

from hypothesis import settings
from hypothesis.configuration import set_hypothesis_home_dir

settings.register_profile(
    "receipts", derandomize=True, database=None, deadline=None, max_examples=100
)
settings.load_profile("receipts")

# `database=None` still leaves a constants cache, which Hypothesis fills while the test modules are
# collected, so its home goes to a temporary folder before any of them is imported.
_HOME = tempfile.TemporaryDirectory(prefix="hypothesis-")
atexit.register(_HOME.cleanup)
set_hypothesis_home_dir(_HOME.name)
