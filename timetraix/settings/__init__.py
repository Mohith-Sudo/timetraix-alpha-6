"""Combine Alpha base settings with optional deployment overrides."""

from .base import *

# Import client overrides (if file exists)
try:
    from .addons import *
    from .local_settings import *
except ImportError:
    pass
