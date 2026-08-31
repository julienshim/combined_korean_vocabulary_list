from pathlib import Path

import pytest

from managers import data_manager


@pytest.fixture(scope="function")
def data_manager_instance() -> data_manager.DataManager:
    # function scope as we do not carry the instance across all tests
    return data_manager.DataManager(source="nikl")


class TestDataManager:
    def test_initialization(
        self, data_manager_instance: data_manager.DataManager
    ) -> None:
        assert isinstance(data_manager_instance, data_manager.DataManager)
        assert data_manager_instance.entries == []

    def test_load_from_tsv_dir(
        self,
        data_manager_instance: data_manager.DataManager,
        topik_dir: Path,
    ) -> None:
        cls: data_manager.DataManager = data_manager_instance
        cls.load_from_tsv_dir(directory=str(topik_dir))

        # count: 1963 초, 4029 중 as calc: (num_entries, num_·, num_/)
        count: int = (1847 + 93 + 23) + (3873 + 73 + 83)
        result: int = len(cls.entries)
        assert result == count

    @pytest.mark.parametrize(
        "file, expected",
        [
            ("nikl", 5965),
            ("1,847", 1963),
            ("3,873", 4029),
        ],
    )
    def test_load_from_tsv_file(
        self,
        data_manager_instance: data_manager.DataManager,
        nikl_tsv: Path,
        topik_dir: Path,
        file: str,
        expected: int,
    ) -> None:
        if file == "nikl":
            file_path: Path = nikl_tsv
        else:
            candidates = [f for f in topik_dir.glob("*.tsv") if file in f.name]
            assert len(candidates) == 1, f"Expected one tsv matching {file!r}"
            file_path = candidates[0]

        cls: data_manager.DataManager = data_manager_instance
        cls.load_from_tsv_file(file_path=str(file_path))
        result: int = len(cls.entries)
        assert result == expected

    def test_load_from_tsv_dir_ignores_non_tsv(
        self,
        data_manager_instance: data_manager.DataManager,
        tmp_path: Path,
    ) -> None:
        (tmp_path / "notes.txt").write_text("not a tsv", encoding="utf-8")
        (tmp_path / "sub.tsv").mkdir()  # directory ending in .tsv must be skipped
        (tmp_path / "data.tsv").write_text(
            "순위\t단어\t품사\t풀이\t등급\n1\t가게\t명\t에 가다\tA\n",
            encoding="utf-8",
        )

        data_manager_instance.load_from_tsv_dir(directory=str(tmp_path))
        assert [entry["word"] for entry in data_manager_instance.entries] == ["가게"]

    def test_load_from_tsv_file_synthetic(
        self, tmp_path: Path
    ) -> None:
        nikl_file: Path = tmp_path / "nikl.tsv"
        nikl_file.write_text(
            "순위\t단어\t품사\t풀이\t등급\n"
            "1\t가게\t명\t에 가다\tA\n"  # normal row
            "2\t바나나\t명\n",  # short row: missing cells arrive as None
            encoding="utf-8",
        )
        cm: data_manager.DataManager = data_manager.DataManager(source="nikl")
        cm.load_from_tsv_file(file_path=str(nikl_file))
        by_word: dict[str, dict[str, str]] = {
            entry["word"]: entry for entry in cm.entries
        }
        assert by_word["가게"]["explanation"] == "에 가다"
        assert by_word["바나나"]["explanation"] == ""  # None handled via `or ""`
        assert by_word["바나나"]["level"] == ""

        topik_file: Path = tmp_path / "topik.tsv"
        topik_file.write_text(
            "수준\t어휘\t길잡이말\t품사\t\n"  # trailing empty column like the real files
            "초급\t글쎄요\t글쎄요\t감탄사\t\n"
            "초급\t일곱\t\t수사/관형사\t\n",  # multi part of speech -> fan-out
            encoding="utf-8",
        )
        cm = data_manager.DataManager(source="topik")
        cm.load_from_tsv_file(file_path=str(topik_file))
        assert len(cm.entries) == 3  # 1 + 2 (fan-out)
        assert [
            entry["part_of_speech"] for entry in cm.entries if entry["word"] == "일곱"
        ] == ["수사", "관형사"]
        assert all(entry["source"] == "topik" for entry in cm.entries)

    def test_entries_are_tagged_with_source(
        self, data_manager_instance: data_manager.DataManager
    ) -> None:
        result: list[dict[str, str]] = data_manager_instance._process_entry(  # type: ignore
            {"단어": "가게", "품사": "명", "풀이": "에 가다", "등급": "A", "순위": "1"}
        )
        assert [entry["source"] for entry in result] == ["nikl"]

    def test_unknown_part_of_speech_raises(self) -> None:
        cm: data_manager.DataManager = data_manager.DataManager()
        with pytest.raises(ValueError, match="Unknown part of speech"):
            cm._process_part_of_speech(part_of_speech="??")  # type: ignore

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
            ("를 g다", "를 하다"),
            ("에서 연습핟", "에서 연습하다"),
            ("경찰 수가", "경찰 수사"),
            ("대적할 만함", "대적할 만한"),
        ],
    )
    def test__process_explanation_error_corrections(
        self,
        data_manager_instance: data_manager.DataManager,
        explanation: str,
        expected: str,
    ) -> None:
        cm: data_manager.DataManager = data_manager_instance
        result: dict[str, str] = cm._process_explanation(explanation=explanation)  # type: ignore
        assert result["explanation"] == expected

    def test__process_entry_expands_multiple_parts_of_speech(
        self, data_manager_instance: data_manager.DataManager
    ) -> None:
        result: list[dict[str, str]] = data_manager_instance._process_entry(  # type: ignore
            {
                "어휘": "일곱",
                "품사": "수사·관형사/명사",
                "길잡이말": "일곱",
                "수준": "초급",
            }
        )
        assert [entry["part_of_speech"] for entry in result] == [
            "수사",
            "관형사",
            "명사",
        ]
        assert all(entry["word"] == "일곱" and entry["level"] == "초급" for entry in result)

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
            # multiple periods must not crash the split
            (
                "漢. 첫. 두번째",
                {"explanation": "첫. 두번째", "hanja": "漢"},
            ),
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
