import os
from pathlib import Path

import pytest

from main import main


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
