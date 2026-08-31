from pathlib import Path

import pytest

RAW_DATA_DIR: Path = Path(__file__).resolve().parents[1] / "data" / "raw"


@pytest.fixture(scope="session")
def raw_data_dir() -> Path:
    """The repo-local data/raw directory, skipping when the raw data is absent."""
    if not RAW_DATA_DIR.is_dir() or not list(RAW_DATA_DIR.glob("*.tsv")):
        pytest.skip(
            "Raw vocabulary data not found in data/raw. "
            "Download the source files listed in the README first."
        )
    return RAW_DATA_DIR


@pytest.fixture(scope="session")
def nikl_tsv(raw_data_dir: Path) -> Path:
    """The single NIKL TSV file at the top level of data/raw."""
    candidates = sorted(raw_data_dir.glob("*.tsv"))
    assert len(candidates) == 1, f"Expected one NIKL tsv in data/raw, got {candidates}"
    return candidates[0]


@pytest.fixture(scope="session")
def topik_dir(raw_data_dir: Path) -> Path:
    """The single TOPIK subdirectory of data/raw (holds one TSV per level)."""
    candidates = [d for d in raw_data_dir.iterdir() if d.is_dir()]
    assert len(candidates) == 1, f"Expected one TOPIK dir in data/raw, got {candidates}"
    assert list(candidates[0].glob("*.tsv")), "TOPIK dir contains no tsv files"
    return candidates[0]
