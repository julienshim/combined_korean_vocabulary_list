import os
import shutil
from pathlib import Path

import pytest

from managers import data_manager


@pytest.fixture(scope="function")
def session_temp_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp(".tmp_test_dir")


# function scope as we do not carry the instance across all tests
@pytest.fixture(scope="function")
def data_manager_instance() -> data_manager.DataManager:
    return data_manager.DataManager()


class TestDataManager:
    def test_initilization(
        self, data_manager_instance: data_manager.DataManager
    ) -> None:
        assert isinstance(data_manager_instance, data_manager.DataManager)
        assert data_manager_instance.entries == []

    def test_load_from_tsv_dir(
        self,
        data_manager_instance: data_manager.DataManager,
        session_temp_dir: str,
    ) -> None:
        tmp_dir: str = os.path.join(session_temp_dir, "topik")
        shutil.copytree(
            "/path/to/topik_dir",
            tmp_dir,
        )

        cls: data_manager.DataManager = data_manager_instance
        cls.load_from_tsv_dir(directory=tmp_dir)

        # count: 1963 초, 4029 중 as calc: (num_entries, num_·, num_/)
        count: int = (1847 + 93 + 23) + (3873 + 73 + 83)
        result: int = len(cls.entries)
        assert result == count

    @pytest.mark.parametrize(
        "file_path, expected",
        [
            (
                "/path/to/nikl.tsv",
                5965,
            ),
            (
                "/path/to/topik_dir/초급.tsv",
                1963,
            ),
            (
                "/path/to/topik_dir/중급.tsv",
                4029,
            ),
        ],
    )
    def test_load_from_tsv_file(
        self,
        data_manager_instance: data_manager.DataManager,
        session_temp_dir: str,
        file_path: str,
        expected: int,
    ) -> None:
        tmp_tsv: str = os.path.join(session_temp_dir, "nikl.tsv")
        shutil.copy2(
            file_path,
            tmp_tsv,
        )

        cls: data_manager.DataManager = data_manager_instance
        cls.load_from_tsv_file(file_path=tmp_tsv)
        result: int = len(cls.entries)
        assert result == expected

    @pytest.mark.parametrize(
        "part_of_speech, expected",
        [
            ("감", ["감탄사"]),
            ("고", ["고유 명사"]),
            ("관", ["관형사"]),
            ("대", ["대명사"]),
            ("동", ["동사"]),
            ("명", ["명사"]),
            ("보", ["보조 용언"]),
            ("부", ["부사"]),
            ("불", ["줄어든 말"]),
            ("수", ["수사"]),
            ("의", ["의존명사"]),
            ("형", ["형용사"]),
            ("감탄사", ["감탄사"]),
            ("관형사", ["관형사"]),
            ("관형사/수사", ["관형사", "수사"]),
            ("관형사·명사", ["관형사", "명사"]),
            ("관형사/대명사", ["관형사", "대명사"]),
            ("대명사", ["대명사"]),
            ("대명사/부사", ["대명사", "부사"]),
            ("대명사/관형사", ["대명사", "관형사"]),
            ("대명사/명사", ["대명사", "명사"]),
            ("대명사/감탄사", ["대명사", "감탄사"]),
            ("동사", ["동사"]),
            ("동사/형용사", ["동사", "형용사"]),
            ("명사", ["명사"]),
            ("명사/관형사", ["명사", "관형사"]),
            ("명사/대명사", ["명사", "대명사"]),
            ("명사/부사", ["명사", "부사"]),
            ("명사/의존명사", ["명사", "의존명사"]),
            ("명사/감탄사", ["명사", "감탄사"]),
            ("부사", ["부사"]),
            ("부사/감탄사", ["부사", "감탄사"]),
            ("부사/관형사·명사", ["부사", "관형사", "명사"]),
            ("부사/명사", ["부사", "명사"]),
            ("수사", ["수사"]),
            ("수사/명사", ["수사", "명사"]),
            ("수사·관형사", ["수사", "관형사"]),
            ("수사/관형사", ["수사", "관형사"]),
            ("수사·관형사/명사", ["수사", "관형사", "명사"]),
            ("수사·관형사/명사/부사", ["수사", "관형사", "명사", "부사"]),
            ("의존명사", ["의존명사"]),
            ("의존명사/명사", ["의존명사", "명사"]),
            ("접사", ["접사"]),
            ("줄어든 말", ["줄어든 말"]),
            ("형용사", ["형용사"]),
            ("형용사/동사", ["형용사", "동사"]),
            ("조사", ["조사"]),
        ],
    )
    def test__process_part_of_speech(
        self,
        data_manager_instance: data_manager.DataManager,
        part_of_speech: str,
        expected: list[str],
    ) -> None:
        cm: data_manager.DataManager = data_manager_instance
        # ignoring type to be able to test private method
        result: list[str] = cm._process_part_of_speech(part_of_speech=part_of_speech)  # type: ignore
        assert result == expected

    @pytest.mark.parametrize(
        "explanation, expected",
        [
            ("", {"explanation": "", "hanja": ""}),
            (
                "間. 서울과 부산 ~",
                {"explanation": "서울과 부산 ~", "hanja": "間"},
            ),  # has period
            ("金medal", {"explanation": "medal", "hanja": "金"}),  # has english
            (
                "孝道-",
                {"explanation": "", "hanja": "孝道-"},
            ),  # pure hanja (even with symbols)
            ("橫斷步道", {"explanation": "", "hanja": "橫斷步道"}),  # pure hanja
        ],
    )
    def test__process_explanation(
        self,
        data_manager_instance: data_manager.DataManager,
        explanation: str,
        expected: dict[str, str],
    ) -> None:
        cm: data_manager.DataManager = data_manager_instance
        # ignoring type to be able to test private method
        result: dict[str, str] = cm._process_explanation(explanation=explanation)  # type: ignore
        assert result == expected
