import os
from pathlib import Path

import pytest

from main import create_parser, main


@pytest.fixture(scope="session")
def session_temp_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp(".tmp_test_dir")


def test_main_function_generates_target_tsv(
    session_temp_dir: Path, nikl_tsv: Path, topik_dir: Path
) -> None:
    # Act
    tmp_results_tsv: str = os.path.join(session_temp_dir, "results.tsv")
    main(
        results_tsv=tmp_results_tsv,
        nikl_tsv=str(nikl_tsv),
        topik_dir=str(topik_dir),
    )

    # Assert
    with open(tmp_results_tsv, "r", encoding="utf-8") as f:
        content: list[str] = f.read().splitlines()
    assert (
        content[0]
        == "rank\tword\tpart_of_speech\thanja\texplanation\tnikl_level\ttopik_level"
    )
    assert len(content) == 7498

    # Levels must be attributed to the right source column
    nikl_levels: list[str] = [line.split("\t")[5] for line in content[1:]]
    topik_levels: list[str] = [line.split("\t")[6] for line in content[1:]]
    assert set(nikl_levels) <= {"", "A", "B", "C"}
    assert set(topik_levels) <= {"", "초급", "중급"}
    # Every NIKL (5965) and TOPIK (1963 + 4029) entry keeps its level
    assert sum(1 for level in nikl_levels if level) == 5965
    assert sum(1 for level in topik_levels if level) == 5992


def test_create_parser() -> None:
    args = create_parser().parse_args(["-n", "nikl.tsv", "-t", "topik/"])
    assert args.results_tsv == "./results.tsv"  # default
    assert args.nikl_tsv == "nikl.tsv"
    assert args.topik_dir == "topik/"


def test_create_parser_requires_nikl_tsv_and_topik_dir() -> None:
    with pytest.raises(SystemExit):
        create_parser().parse_args([])


def test_committed_results_tsv_invariants() -> None:
    """The published seed must stay consistent even without the raw data."""
    repo_root: Path = Path(__file__).resolve().parents[1]
    content: list[str] = (repo_root / "results.tsv").read_text(encoding="utf-8").splitlines()
    assert (
        content[0]
        == "rank\tword\tpart_of_speech\thanja\texplanation\tnikl_level\ttopik_level"
    )
    rows: list[list[str]] = [line.split("\t") for line in content[1:]]
    assert len(rows) == 7497
    assert all(len(row) == 7 for row in rows)
    assert {row[5] for row in rows} <= {"", "A", "B", "C"}
    assert {row[6] for row in rows} <= {"", "초급", "중급"}
    assert sum(1 for row in rows if row[5]) == 5965
    assert sum(1 for row in rows if row[6]) == 5992
    # no word may appear twice with the same part of speech
    keys: set[tuple[str, str]] = {(row[1], row[2]) for row in rows}
    assert len(keys) == len(rows)
