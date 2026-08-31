import csv
import os
import re

import utils.language_utils as language_utils


class DataManager:
    """Loads raw vocabulary TSV files (NIKL or TOPIK) and normalizes their entries."""

    def __init__(self, source: str = "") -> None:
        """Initialize with an empty entry list.

        Args:
            source: Origin of the loaded data, e.g. "nikl" or "topik".
                Tagged onto every entry so downstream merging can tell sources apart.
        """
        self.source: str = source
        self.entries: list[dict[str, str]] = []

    def load_from_tsv_dir(self, directory: str) -> None:
        """Load every .tsv file found in a directory."""
        for filename in os.listdir(directory):
            file_path: str = os.path.join(directory, filename)
            if filename.endswith(".tsv") and os.path.isfile(file_path):
                self.load_from_tsv_file(file_path)

    def load_from_tsv_file(self, file_path: str) -> None:
        """Load and process a single TSV file into self.entries."""
        with open(file_path, "r", newline="", encoding="utf-8") as tsv_file:
            reader = csv.DictReader(tsv_file, delimiter="\t")
            for row in reader:
                self.entries.extend(self._process_entry(row))

    def _process_entry(self, entry: dict[str, str]) -> list[dict[str, str]]:
        """Turn one raw row into one entry per part of speech.

        Column names differ between sources:

        NIKL: 순위 (rank), 등급 (level), 단어 (word), 품사 (pos), 풀이 (explanation)
        TOPIK: 수준 (level), 어휘 (word), 품사 (pos), 길잡이말 (guide phrase)
        """
        results: list[dict[str, str]] = []

        pos_res: list[str] = self._process_part_of_speech(entry.get("품사") or "")
        explanation_res: dict[str, str] = self._process_explanation(
            explanation=entry.get("풀이") or entry.get("길잡이말") or ""
        )
        for pos in pos_res:
            tmp: dict[str, str] = {
                "source": self.source,
                "rank": entry.get("순위") or "",
                "level": entry.get("등급") or entry.get("수준") or "",
                "word": entry.get("단어") or entry.get("어휘") or "",
                "part_of_speech": pos or "",
                "explanation": explanation_res["explanation"],
                "hanja": explanation_res["hanja"],
            }
            results.append(tmp)

        return results

    def _process_part_of_speech(self, part_of_speech: str) -> list[str]:
        """Map a source part-of-speech value onto a normalized, slash-separated list."""
        part_of_speech_reference: dict[str, str] = {
            # NIKL part of speech
            "감": "감탄사",
            "고": "고유 명사",
            "관": "관형사",
            "대": "대명사",
            "동": "동사",
            "명": "명사",
            "보": "보조 용언",
            "부": "부사",
            "불": "줄어든 말",  # corrected from '분석 불능'
            "수": "수사",
            "의": "의존명사",  # corrected from '의존 명사'
            "형": "형용사",
            # TOPIK part of speech
            "감탄사": "감탄사",
            "관형사": "관형사",
            "관형사/수사": "관형사/수사",
            "관형사·명사": "관형사/명사",
            "관형사/대명사": "관형사/대명사",
            "대명사": "대명사",
            "대명사/부사": "대명사/부사",
            "대명사/관형사": "대명사/관형사",
            "대명사/명사": "대명사/명사",
            "대명사/감탄사": "대명사/감탄사",
            "동사": "동사",
            "동사/형용사": "동사/형용사",
            "명사": "명사",
            "명사/관형사": "명사/관형사",
            "명사/대명사": "명사/대명사",
            "명사/부사": "명사/부사",
            "명사/의존명사": "명사/의존명사",
            "명사/감탄사": "명사/감탄사",
            "부사": "부사",
            "부사/감탄사": "부사/감탄사",
            "부사/관형사·명사": "부사/관형사/명사",
            "부사/명사": "부사/명사",
            "수사": "수사",
            "수사/명사": "수사/명사",
            "수사·관형사": "수사/관형사",
            "수사/관형사": "수사/관형사",
            "수사·관형사/명사": "수사/관형사/명사",
            "수사·관형사/명사/부사": "수사/관형사/명사/부사",
            "의존명사": "의존명사",
            "의존명사/명사": "의존명사/명사",
            "접사": "접사",
            "줄어든 말": "줄어든 말",
            "형용사": "형용사",
            "형용사/동사": "형용사/동사",
            "조사": "조사",
        }

        """
        Investigate the following later:
        # - 의존명사 (Dependent Noun)
        # - 접사 (Affix)
        # - "줄어든 말" (Abbreviated Word)
        """

        if part_of_speech not in part_of_speech_reference:
            raise ValueError(f"Unknown part of speech: {part_of_speech!r}")

        return part_of_speech_reference[part_of_speech].split("/")

    def _process_explanation(self, explanation: str) -> dict[str, str]:
        """Split an explanation into explanation/hanja and apply known error corrections."""
        if not explanation:
            return {"explanation": "", "hanja": ""}

        error_reference: dict[str, str] = {
            "를 g다": "를 하다",
            "에서 연습핟": "에서 연습하다",
            "경찰 수가": "경찰 수사",
            "대적할 만함": "대적할 만한",
        }

        # Error Correction (must happen before the result is built)
        explanation = error_reference.get(explanation, explanation)

        result: dict[str, str] = {"explanation": explanation, "hanja": ""}

        # Handle Hanja
        if language_utils.detect_languages(
            text=explanation, languages_to_detect=["hanja"]
        )["hanja"]:
            # Case 1 - Has Period
            if re.search(r"\.", explanation):
                h, e = explanation.split(".", 1)
                result["hanja"] = h.strip()
                result["explanation"] = e.strip()
            else:
                # Case 2 - Has English
                if language_utils.detect_languages(
                    text=explanation, languages_to_detect=["english"]
                )["english"]:
                    split_result: dict[str, str] = language_utils.split_text(
                        text=explanation, split_types=["english", "hanja"]
                    )
                    result["hanja"] = split_result["hanja"].strip()
                    result["explanation"] = split_result["english"].strip()
                # Case 3 - Pure Hanja
                else:
                    result["hanja"] = explanation.strip()
                    result["explanation"] = ""

        return result

    def get_entries(self) -> list[dict[str, str]]:
        """Return the processed entries."""
        return self.entries
