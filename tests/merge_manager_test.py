from pathlib import Path

import pytest

from managers import data_manager, merge_manager


# function scope as we do not carry the instance across all tests
@pytest.fixture(scope="function")
def merge_manager_instance_pre_loaded(
    nikl_tsv: Path, topik_dir: Path
) -> merge_manager.MergeManager:
    # Data Managers
    nikl_data_manager = data_manager.DataManager(source="nikl")
    nikl_data_manager.load_from_tsv_file(file_path=str(nikl_tsv))
    nikl_data: list[dict[str, str]] = nikl_data_manager.get_entries()

    topik_data_manager = data_manager.DataManager(source="topik")
    topik_data_manager.load_from_tsv_dir(directory=str(topik_dir))
    topik_data: list[dict[str, str]] = topik_data_manager.get_entries()

    # Merge Manager Instance
    merge_manager_instance = merge_manager.MergeManager()
    merge_manager_instance.load_entries(entries=nikl_data)
    merge_manager_instance.load_entries(entries=topik_data)

    return merge_manager_instance


@pytest.fixture(scope="function")
def merge_manager_instance() -> merge_manager.MergeManager:
    return merge_manager.MergeManager()


original_list: list[dict[str, str]] = [
    {
        "source": "nikl",
        "rank": "500",
        "level": "A",
        "word": "사과",
        "part_of_speech": "명사",
        "explanation": "apple",
        "hanja": "沙果",
    },
    {
        "source": "topik",
        "rank": "1200",
        "level": "초급",
        "word": "바나나",
        "part_of_speech": "명사",
        "explanation": "banana",
        "hanja": "",
    },
    {
        "source": "nikl",
        "rank": "300",
        "level": "B",
        "word": "고양이",
        "part_of_speech": "명사",
        "explanation": "cat",
        "hanja": "猫",
    },
]


class TestMergeManager:
    @staticmethod
    def _entry(
        source: str,
        rank: str,
        level: str,
        word: str,
        part_of_speech: str,
        explanation: str,
        hanja: str = "",
    ) -> dict[str, str]:
        return {
            "source": source,
            "rank": rank,
            "level": level,
            "word": word,
            "part_of_speech": part_of_speech,
            "explanation": explanation,
            "hanja": hanja,
        }

    def test_initialization(
        self, merge_manager_instance: merge_manager.MergeManager
    ) -> None:
        assert isinstance(merge_manager_instance, merge_manager.MergeManager)
        assert merge_manager_instance.entries == []

    def test_load_entries(
        self, merge_manager_instance_pre_loaded: merge_manager.MergeManager
    ) -> None:
        # expected: 1963 초, 4029 중 as calc: (num_entries, num_·, num_/)  + nikl
        expected: int = (1847 + 93 + 23) + (3873 + 73 + 83) + 5965
        assert len(merge_manager_instance_pre_loaded.entries) == expected

    @pytest.mark.parametrize(
        "sorting_keys, expected",
        [
            (["rank"], False),
            (["level"], False),
            (["word"], False),
            (["part_of_speech"], True),
            (["explanation"], True),
            (["hanja"], False),
            (["rank", "level"], False),
            (["level", "word"], False),
            (["part_of_speech", "word"], False),
            (["rank", "level", "word"], False),
            (["level", "part_of_speech", "word"], False),
            (["word", "part_of_speech", "explanation"], False),
            (["rank", "level", "word", "part_of_speech"], False),
            (["level", "word", "part_of_speech", "explanation"], False),
            (
                ["rank", "level", "word", "part_of_speech", "explanation"],
                False,
            ),
            (
                ["rank", "level", "word", "part_of_speech", "explanation", "hanja"],
                False,
            ),
        ],
    )
    def test_sort_entries_by_keys(
        self,
        merge_manager_instance: merge_manager.MergeManager,
        sorting_keys: list[str],
        expected: bool,
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(entries=original_list)
        cls.sort_entries_by_keys(sorting_keys=sorting_keys)

        # not mutated
        assert original_list == [
            {
                "source": "nikl",
                "rank": "500",
                "level": "A",
                "word": "사과",
                "part_of_speech": "명사",
                "explanation": "apple",
                "hanja": "沙果",
            },
            {
                "source": "topik",
                "rank": "1200",
                "level": "초급",
                "word": "바나나",
                "part_of_speech": "명사",
                "explanation": "banana",
                "hanja": "",
            },
            {
                "source": "nikl",
                "rank": "300",
                "level": "B",
                "word": "고양이",
                "part_of_speech": "명사",
                "explanation": "cat",
                "hanja": "猫",
            },
        ]

        assert (original_list == cls.entries) == expected

    def test_get_entries(
        self, merge_manager_instance: merge_manager.MergeManager
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(entries=original_list)
        assert original_list == cls.entries

    @pytest.mark.parametrize(
        "entries, expected",
        [
            ([], []),
            (["교육 프로그램", "program"], ["교육 프로그램", "program"]),
            (["~를 흘리다", "를 흘리다"], ["~를 흘리다"]),
            (["", "에 지치다"], ["에 지치다"]),
        ],
    )
    def test__compare_and_return_longest(
        self,
        merge_manager_instance: merge_manager.MergeManager,
        entries: list[str],
        expected: list[str],
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        # ignoring type to be able to test private method
        result: list[str] = cls._compare_and_return_longest(entries=entries)  # type: ignore
        assert result == expected

    def test__expand_entries(self, merge_manager_instance: merge_manager.MergeManager) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        entries: list[dict[str, str]] = [
            {
                "source": "nikl",
                "rank": "898",
                "level": "B",
                "word": "가격",
                "part_of_speech": "명사",
                "explanation": "이 비싸다",
                "hanja": "價格",
            },
            {
                "source": "topik",
                "rank": "",
                "level": "중급",
                "word": "바나나",
                "part_of_speech": "명사",
                "explanation": "banana",
                "hanja": "",
            },
        ]
        # ignoring type to be able to test private method
        result: list[dict[str, str]] = cls._expand_entries(entries=entries)  # type: ignore
        assert result[0]["nikl_level"] == "B"
        assert result[0]["topik_level"] == ""
        assert result[1]["nikl_level"] == ""
        assert result[1]["topik_level"] == "중급"

    def test__merge_entry_values(self, merge_manager_instance: merge_manager.MergeManager) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        # ignoring type to be able to test private method
        merged: dict[str, str] = cls._merge_entry_values(  # type: ignore
            nikl=self._entry("nikl", "1195", "A", "게임", "명사", "game"),
            topik=self._entry("topik", "", "초급", "게임", "명사", "컴퓨터 게임"),
        )
        # distinct explanations are joined with "; " and sorted
        assert merged["explanation"] == "game; 컴퓨터 게임"
        # NIKL provides the rank and levels stay in their own columns
        assert merged["rank"] == "1195"
        assert merged["nikl_level"] == "A"
        assert merged["topik_level"] == "초급"
        assert merged["hanja"] == ""

    def test__merge_entry_values_hanja_and_dedupe(
        self, merge_manager_instance: merge_manager.MergeManager
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        # ignoring type to be able to test private method
        merged: dict[str, str] = cls._merge_entry_values(  # type: ignore
            nikl=self._entry("nikl", "", "B", "가격", "명사", "", "價格"),
            topik=self._entry("topik", "", "중급", "가격", "명사", "이 비싸다"),
        )
        # empty explanation is dropped, hanja falls back across sources
        assert merged["explanation"] == "이 비싸다"
        assert merged["hanja"] == "價格"

        merged: dict[str, str] = cls._merge_entry_values(  # type: ignore
            nikl=self._entry("nikl", "", "B", "사과", "명사", "apple"),
            topik=self._entry("topik", "", "초급", "사과", "명사", "apple"),
        )
        # identical explanations are deduped, no stray "; "
        assert merged["explanation"] == "apple"

    def test_merge_entries_same_source_not_merged(
        self, merge_manager_instance: merge_manager.MergeManager
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(
            entries=[
                self._entry("nikl", "1", "A", "사과", "명사", "apple"),
                self._entry("nikl", "2", "B", "사과", "명사", "red fruit"),
            ]
        )
        cls.merge_entries()

        entries: list[dict[str, str]] = cls.get_entries()
        # two NIKL entries are kept, each attributed to NIKL
        assert len(entries) == 2
        assert {entry["nikl_level"] for entry in entries} == {"A", "B"}
        assert all(entry["topik_level"] == "" for entry in entries)

    def test_merge_entries_more_than_two(
        self, merge_manager_instance: merge_manager.MergeManager
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(
            entries=[
                self._entry("nikl", "1", "A", "사과", "명사", "apple"),
                self._entry("topik", "", "초급", "사과", "명사", "apple"),
                self._entry("nikl", "2", "B", "사과", "명사", "red fruit"),
            ]
        )
        cls.merge_entries()

        # not a clean 1 NIKL + 1 TOPIK pair, so all entries are kept
        assert len(cls.get_entries()) == 3

    def test_merge_entries(self, merge_manager_instance: merge_manager.MergeManager) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(
            entries=[
                {
                    "source": "nikl",
                    "rank": "1195",
                    "level": "A",
                    "word": "가게",
                    "part_of_speech": "명사",
                    "explanation": "에 가다",
                    "hanja": "",
                },
                {
                    "source": "topik",
                    "rank": "",
                    "level": "초급",
                    "word": "가게",
                    "part_of_speech": "명사",
                    "explanation": "가다",
                    "hanja": "",
                },
                {
                    "source": "nikl",
                    "rank": "898",
                    "level": "B",
                    "word": "가격",
                    "part_of_speech": "명사",
                    "explanation": "이 비싸다",
                    "hanja": "價格",
                },
            ]
        )
        cls.merge_entries()

        by_word: dict[str, dict[str, str]] = {
            entry["word"]: entry for entry in cls.get_entries()
        }
        # paired NIKL + TOPIK entry is merged, levels stay in the right columns
        assert by_word["가게"]["nikl_level"] == "A"
        assert by_word["가게"]["topik_level"] == "초급"
        assert by_word["가게"]["rank"] == "1195"
        # unpaired entry is kept and attributed to its own source
        assert by_word["가격"]["nikl_level"] == "B"
        assert by_word["가격"]["topik_level"] == ""

    def test_create_tsv(
        self,
        merge_manager_instance: merge_manager.MergeManager,
        tmp_path: Path,
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(entries=original_list)
        cls.merge_entries()

        file_path: Path = tmp_path / "results.tsv"
        cls.create_tsv(file_path=str(file_path))

        content: list[str] = file_path.read_text(encoding="utf-8").splitlines()
        assert (
            content[0]
            == "rank\tword\tpart_of_speech\thanja\texplanation\tnikl_level\ttopik_level"
        )
        assert len(content) == 4
        assert "1200\t바나나\t명사\t\tbanana\t\t초급" in content
        assert "500\t사과\t명사\t沙果\tapple\tA\t" in content

    def test_create_tsv_sorts_and_is_repeatable(
        self,
        merge_manager_instance: merge_manager.MergeManager,
        tmp_path: Path,
    ) -> None:
        cls: merge_manager.MergeManager = merge_manager_instance
        cls.load_entries(
            entries=[
                self._entry("nikl", "", "A", "사과", "명사", "apple"),
                self._entry("topik", "", "초급", "banana", "명사", "banana"),
                self._entry("nikl", "", "B", "가게", "명사", "store"),
            ]
        )
        cls.merge_entries()

        file_path: Path = tmp_path / "results.tsv"
        cls.create_tsv(file_path=str(file_path))
        # words sort by their hangul characters; hangul-free words come first
        words: list[str] = [line.split("\t")[1] for line in file_path.read_text(encoding="utf-8").splitlines()[1:]]
        assert words == ["banana", "가게", "사과"]

        # a second call must not crash (source/level already consumed)
        cls.create_tsv(file_path=str(file_path))
        words: list[str] = [line.split("\t")[1] for line in file_path.read_text(encoding="utf-8").splitlines()[1:]]
        assert words == ["banana", "가게", "사과"]
