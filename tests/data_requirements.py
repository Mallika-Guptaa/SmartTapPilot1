from __future__ import annotations

from core.paths import OPENET_FIELD_INDEX_PARQUET


OPENET_RUNTIME_DATA_AVAILABLE = OPENET_FIELD_INDEX_PARQUET.is_file()
OPENET_RUNTIME_DATA_SKIP_REASON = (
    "OpenET runtime Parquet data is intentionally not tracked. "
    "Set SMARTTAP_DATA_DIR or materialize data/openet before running this integration test."
)

