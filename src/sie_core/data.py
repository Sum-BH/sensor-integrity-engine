"""Tennessee Eastman Process (TEP) ingestion.

Dataset: Rieth et al., Harvard Dataverse DOI 10.7910/DVN/6C3JR1. Verified
via the Dataverse metadata API (not guessed) -- see docs/DATA.md for the
full citation and license wording.

Only the two FaultFree files are downloaded here. The two Faulty files
(TEP's own process faults, IDV1-20) belong to 02_disambiguation, not this
phase -- instrument faults are injected on top of clean signal only.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from sie_core.paths import paths

# file id -> (filename, approx size) -- from the Dataverse metadata API,
# https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/6C3JR1
_FAULT_FREE_FILES = {
    "training": (3031241, "TEP_FaultFree_Training.RData"),
    "testing": (3031240, "TEP_FaultFree_Testing.RData"),
}
_DATAVERSE_BASE = "https://dataverse.harvard.edu/api/access/datafile"

# Each .RData's R dataframe has these columns (faultNumber, simulationRun,
# sample, then 52 process variables XMEAS_1..41 + XMV_1..11 per the
# Dataverse record's own documentation).
_PROCESS_VAR_COLS = [f"xmeas_{i}" for i in range(1, 42)] + [f"xmv_{i}" for i in range(1, 12)]
COLUMNS = ["fault_number", "simulation_run", "sample", *_PROCESS_VAR_COLS]


def download_fault_free(split: str, force: bool = False) -> Path:
    """split: 'training' or 'testing'. Returns the local .RData path."""
    if split not in _FAULT_FREE_FILES:
        raise ValueError(f"split must be 'training' or 'testing', got {split!r}")
    file_id, name = _FAULT_FREE_FILES[split]
    paths.ensure()
    dest = paths.raw / "tep" / name
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"{_DATAVERSE_BASE}/{file_id}"
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            f.writelines(r.iter_content(chunk_size=1 << 20))
    return dest


def load_fault_free(split: str) -> pd.DataFrame:
    """Loads a downloaded FaultFree .RData file into a typed DataFrame.

    pyreadr can't be imported at module scope on every platform (it shells
    out to a bundled librdata parser) -- imported lazily here so importing
    sie_core.data doesn't require it unless this function is actually called.
    """
    import pyreadr

    path = download_fault_free(split)
    result = pyreadr.read_r(str(path))
    # Each file holds exactly one R dataframe; pyreadr keys results by the
    # R variable name ("fault_free_training" / "fault_free_testing").
    (df,) = result.values()
    df.columns = [c.lower() for c in df.columns]
    rename = {"faultnumber": "fault_number", "simulationrun": "simulation_run"}
    df = df.rename(columns=rename)
    return df[["fault_number", "simulation_run", "sample", *_PROCESS_VAR_COLS]]
