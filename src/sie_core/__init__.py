"""sie_core: TEP ingestion, synthetic instrument-fault injection, and
per-sensor health checks. First of this engine's two capped packages."""

from sie_core.health import DETECTORS  # noqa: F401
from sie_core.injection import INJECTORS  # noqa: F401
from sie_core.paths import Paths, paths  # noqa: F401

__version__ = "0.1.0"
