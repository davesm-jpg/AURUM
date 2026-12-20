"""Measure CSV decoding/import allocations using invented prices and windows.

Measure time and traced Python allocations separately. Fixture creation, result
hashing and SQLite persistence are outside the measured preparation phase.
"""

import argparse
import platform
import tracemalloc
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import TypeVar

from synthetic_pipeline import CONTRACT, _csv

from aurum.market_data import (
    DataKind,
    ImportConfig,
    TimestampLabel,
    canonical_json,
    csv_rows,
    prepare_csv,
)

_T = TypeVar("_T")


def _measure(operation: Callable[[], _T], repeats: int) -> dict[str, float]:
    elapsed: list[float] = []
    peaks: list[int] = []
    warmup = operation()
    del warmup
    for _ in range(repeats):
        started = perf_counter()
        result = operation()
        elapsed.append(perf_counter() - started)
        del result

        tracemalloc.start()
        try:
            result = operation()
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
        del result
    return {
        "median_seconds": round(median(elapsed), 6),
        "median_peak_python_bytes": median(peaks),
    }


def run(directory: Path, sessions: int, minutes: int, repeats: int) -> dict[str, object]:
    source = directory / "synthetic.csv"
    calendar = _csv(source, sessions, minutes)
    raw = source.read_bytes()
    config = ImportConfig(
        "synthetic benchmark", CONTRACT, "UTC", TimestampLabel.OPEN, DataKind.SYNTHETIC
    )

    def read_rows() -> int:
        return sum(1 for _ in csv_rows(raw))

    decoding = _measure(read_rows, repeats)
    preparation = _measure(lambda: prepare_csv(source, config, calendar), repeats)
    row_count = read_rows()
    prepared = prepare_csv(source, config, calendar)
    source_digest = sha256(raw).hexdigest()
    if (
        row_count != sessions * minutes
        or len(prepared.candles) != row_count
        or prepared.issues
        or prepared.raw != raw
        or prepared.source_sha256 != source_digest
    ):
        raise RuntimeError("synthetic import failed source preservation or completeness checks")
    digest = sha256()
    for candle in prepared.candles:
        digest.update(canonical_json(candle.as_dict()).encode() + b"\n")
    return {
        "data_kind": "synthetic_benchmark",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "sessions": sessions,
        "minutes_per_session": minutes,
        "rows": row_count,
        "repetitions": repeats,
        "source_bytes": len(raw),
        "source_sha256": source_digest,
        "dataset_id": prepared.dataset_id,
        "candles_sha256": digest.hexdigest(),
        "csv_decoding": decoding,
        "dataset_preparation": preparation,
        "memory_scope": "tracemalloc Python allocations within each measured call",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=int, default=60)
    parser.add_argument("--minutes", type=int, default=600)
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.sessions <= 250 or not 120 <= args.minutes <= 600:
        parser.error("use 1–250 sessions and 120–600 minutes")
    if not 1 <= args.repetitions <= 10:
        parser.error("use 1–10 repetitions")
    with TemporaryDirectory(prefix="aurum-synthetic-import-") as temporary:
        print(canonical_json(run(Path(temporary), args.sessions, args.minutes, args.repetitions)))


if __name__ == "__main__":
    main()
