"""sie_core: TEP ingestion, synthetic instrument-fault injection,
per-sensor health checks, and sensor-fault/process-fault disambiguation.
First of this engine's two capped packages."""

from sie_core.decision import decision_delta, window_features  # noqa: F401
from sie_core.disambiguation import classify, concurrent_anomaly_count  # noqa: F401
from sie_core.health import DETECTORS  # noqa: F401
from sie_core.injection import INJECTORS  # noqa: F401
from sie_core.paths import Paths, paths  # noqa: F401

__version__ = "0.3.0"
