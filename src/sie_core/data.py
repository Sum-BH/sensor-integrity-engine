"""Tennessee Eastman Process (TEP) ingestion.

Dataset: Rieth et al., Harvard Dataverse DOI 10.7910/DVN/6C3JR1. Verified
via the Dataverse metadata API (not guessed) -- see docs/DATA.md for the
full citation and license wording.

Phase 1 (01_instrument_health) uses only the two FaultFree files -- clean
signal to inject synthetic instrument faults onto. Phase 2
(02_disambiguation) adds TEP_Faulty_Testing (real process faults, IDV1-20)
as the real-process-fault side of the disambiguation; TEP_Faulty_Training
is deliberately not downloaded -- its fault onset (~sample 20) is too
early for a trailing baseline window, see plan.md's Phase 2 section.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from sie_core.paths import paths

# file id -> filename -- from the Dataverse metadata API,
# https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/6C3JR1
_FILES = {
    "fault_free_training": (3031241, "TEP_FaultFree_Training.RData"),
    "fault_free_testing": (3031240, "TEP_FaultFree_Testing.RData"),
    "faulty_testing": (3031243, "TEP_Faulty_Testing.RData"),
}
_DATAVERSE_BASE = "https://dataverse.harvard.edu/api/access/datafile"

# Each .RData's R dataframe has these columns (faultNumber, simulationRun,
# sample, then 52 process variables XMEAS_1..41 + XMV_1..11 per the
# Dataverse record's own documentation).
_PROCESS_VAR_COLS = [f"xmeas_{i}" for i in range(1, 42)] + [f"xmv_{i}" for i in range(1, 12)]
COLUMNS = ["fault_number", "simulation_run", "sample", *_PROCESS_VAR_COLS]

# Real process-fault onset, in samples -- documented as 8h for the Testing
# split; confirmed structurally (960 samples/run = 48h at the same 3-min
# sampling interval FaultFree uses, matching the dataset's own "25h/48h
# duration" description) rather than empirically located per-fault.
FAULTY_TESTING_ONSET = 160


def _download(key: str, force: bool = False) -> Path:
    if key not in _FILES:
        raise ValueError(f"unknown TEP file key {key!r}, must be one of {sorted(_FILES)}")
    file_id, name = _FILES[key]
    paths.ensure()
    dest = paths.raw / "tep" / name
    if dest.exists() and not force:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"{_DATAVERSE_BASE}/{file_id}"
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            f.writelines(r.iter_content(chunk_size=1 << 20))
    return dest


def _load(key: str) -> pd.DataFrame:
    """pyreadr can't be imported at module scope on every platform (it
    shells out to a bundled librdata parser) -- imported lazily here so
    importing sie_core.data doesn't require it unless this is called."""
    import pyreadr

    path = _download(key)
    result = pyreadr.read_r(str(path))
    (df,) = result.values()  # each file holds exactly one R dataframe
    df.columns = [c.lower() for c in df.columns]
    df = df.rename(columns={"faultnumber": "fault_number", "simulationrun": "simulation_run"})
    return df[["fault_number", "simulation_run", "sample", *_PROCESS_VAR_COLS]]


def download_fault_free(split: str, force: bool = False) -> Path:
    """split: 'training' or 'testing'."""
    if split not in ("training", "testing"):
        raise ValueError(f"split must be 'training' or 'testing', got {split!r}")
    return _download(f"fault_free_{split}", force=force)


def load_fault_free(split: str) -> pd.DataFrame:
    if split not in ("training", "testing"):
        raise ValueError(f"split must be 'training' or 'testing', got {split!r}")
    return _load(f"fault_free_{split}")


def download_faulty_testing(force: bool = False) -> Path:
    return _download("faulty_testing", force=force)


def load_faulty_testing() -> pd.DataFrame:
    """Real TEP process faults (IDV1-20). fault_number == 0 never appears
    here (that's the FaultFree files) -- every row has a real injected
    process fault active, onset at FAULTY_TESTING_ONSET."""
    return _load("faulty_testing")
