"""Expose the pure report helpers without running the GUI plugin initializer.

Only used when this directory is explicitly placed on PYTHONPATH for Rust
Anything's recorder. No application imports or production paths are changed.
"""

import headless_bootstrap
