"""Synthetic CSV boundaries and full-import validation, without market data."""

import csv
from datetime import timedelta
from pathlib import Path

import pytest
from test_data_pipeline import CONFIG, HEADER, row, schedule, window

from aurum.exchange_calendar import SessionCalendar
from aurum.market_data import csv_rows, prepare_csv
from aurum.storage import DatasetStore
from aurum.timestamps import minute_timestamp


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (b'value\r\n"one,two"\r\n"three""four"', [(2, ["one,two"]), (3, ['three"four'])]),
        (b'value\r"first\rsecond"\rlast\r', [(3, ["first\rsecond"]), (4, ["last"])]),
        (b'\xef\xbb\xbfvalue\n"first\nsecond"\n', [(3, ["first\nsecond"])]),
        (("value\n" + "a" * 8184 + "é🟡" + "\n").encode(), [(2, ["a" * 8184 + "é🟡"])]),
        (b"value\n", []),
    ],
    ids=("quoted-crlf", "quoted-cr", "bom-multiline", "split-utf8", "header-only"),
)
def test_csv_decoding_preserves_fields_and_physical_lines(
    raw: bytes, expected: list[tuple[int, list[str]]]
) -> None:
    assert list(csv_rows(raw, ("value",))) == expected


@pytest.mark.parametrize("raw", [b"value\n\xff", b"value\n" + b"valid\n" * 2000 + b"\xff"])
def test_invalid_utf8_anywhere_is_rejected_on_full_validation(raw: bytes) -> None:
    with pytest.raises(UnicodeDecodeError):
        list(csv_rows(raw, ("value",)))


def test_unterminated_quote_and_wrong_header_rejected() -> None:
    with pytest.raises(csv.Error):
        list(csv_rows(b'value\n"unterminated', ("value",)))
    with pytest.raises(ValueError, match="CSV header"):
        list(csv_rows(b"other\nvalue\n", ("value",)))


def test_full_import_rejects_trailing_decode_failure_before_storage(tmp_path: Path) -> None:
    path = tmp_path / "synthetic-invalid-utf8.csv"
    start = minute_timestamp("2025-03-10T13:00Z")
    valid_rows = "".join(row((start + timedelta(minutes=i)).isoformat()) for i in range(360))
    # Cross multiple decoder chunks without any earlier row or calendar error.
    prefix = (HEADER + valid_rows).encode()
    span = window("13:00", "19:00")
    calendar = SessionCalendar.from_json(schedule(span, coverage=span))
    path.write_bytes(prefix)
    assert len(prepare_csv(path, CONFIG, calendar).candles) == 360
    path.write_bytes(prefix + b"\xff")
    store = DatasetStore(tmp_path / "synthetic.sqlite")
    with pytest.raises(UnicodeDecodeError):
        store.save(prepare_csv(path, CONFIG, calendar))
    assert not store.path.exists()
