import csv
import re
from collections import defaultdict


class MergeManager:
    """Merges NIKL and TOPIK entries into a single combined vocabulary list."""

    def __init__(self) -> None:
        self.entries: list[dict[str, str]] = []

    def load_entries(self, entries: list[dict[str, str]]) -> None:
        """Add entries to the internal list."""
        self.entries += entries

    def sort_entries_by_keys(
        self, sorting_keys: list[str], reverse: bool = False
    ) -> None:
        """Sort the internal entries by the given keys in place."""
        self.entries = sorted(
            self.entries,
            key=lambda x: tuple(x.get(k, "") for k in sorting_keys),
            reverse=reverse,
        )

    def get_entries(self) -> list[dict[str, str]]:
        """Return the current entries."""
        return self.entries

    def _compare_and_return_longest(self, entries: list[str]) -> list[str]:
        """Collapse a list down to its longest string when the others are substrings of it."""
        if not entries:
            return []

        longest: str = max(entries, key=len)

        for value in entries:
            if value != longest and value in longest:
                return [longest]

        return entries  # Return original list if no match found

    def _merge_entry_values(
        self, nikl: dict[str, str], topik: dict[str, str]
    ) -> dict[str, str]:
        """Combine one NIKL entry and one TOPIK entry into a single entry."""
        new_entry: dict[str, str] = {}

        new_entry["rank"] = (  # only NIKL provides a rank
            nikl.get("rank") or topik.get("rank") or ""
        )
        # Explanded levels
        new_entry["nikl_level"] = nikl.get("level") or ""
        new_entry["topik_level"] = topik.get("level") or ""
        new_entry["word"] = nikl.get("word") or topik.get("word") or ""
        new_entry["part_of_speech"] = (
            nikl.get("part_of_speech") or topik.get("part_of_speech") or ""
        )
        explanation_filtered = [
            explanation
            for explanation in [nikl.get("explanation"), topik.get("explanation")]
            if explanation is not None
        ]

        # Combine 1:1
        explanation_filtered: list[str] = list(set(explanation_filtered))

        # Return Long if Short in Longest
        explanation_filtered = self._compare_and_return_longest(explanation_filtered)
        explanation_filtered.sort()

        new_entry["explanation"] = (
            f'{"; " if len(explanation_filtered) > 1 else ""}'.join(
                explanation_filtered
            ).strip()
        )
        new_entry["hanja"] = (  # nikl should have it
            nikl.get("hanja") or topik.get("hanja") or ""
        )

        return new_entry

    def _expand_entries(self, entries: list[dict[str, str]]) -> list[dict[str, str]]:
        """Split the generic level of single-source entries into nikl_level/topik_level."""
        expanded_entries: list[dict[str, str]] = []
        for entry in entries:
            expanded_entry: dict[str, str] = entry.copy()
            expanded_entry["nikl_level"] = (
                entry["level"] if entry.get("source") == "nikl" else ""
            )
            expanded_entry["topik_level"] = (
                entry["level"] if entry.get("source") == "topik" else ""
            )
            expanded_entries.append(expanded_entry)
        return expanded_entries

    def merge_entries(self) -> None:
        """Merge entries that appear in both sources, keeping the rest as-is.

        Entries are grouped by word and part of speech. A group holding exactly
        one NIKL entry and one TOPIK entry is merged; anything else is kept
        (with its level attributed to the correct source).
        """
        results: list[dict[str, str]] = []
        # Merge - Step 1: Map Vocabulary Data by Word (Numberless)
        data_map: defaultdict[str, defaultdict[str, list[dict[str, str]]]] = (
            defaultdict(lambda: defaultdict(list))
        )
        for entry in self.entries:
            data_map[entry["word"]][entry["part_of_speech"]].append(entry)

        for _, word_dict in data_map.items():
            for _, entries in word_dict.items():
                # Merge - Step 2: Merge 1 NIKL entry with 1 TOPIK entry
                if (
                    len(entries) == 2
                    and {entry.get("source") for entry in entries} == {"nikl", "topik"}
                ):
                    nikl_entry: dict[str, str] = next(
                        entry for entry in entries if entry.get("source") == "nikl"
                    )
                    topik_entry: dict[str, str] = next(
                        entry for entry in entries if entry.get("source") == "topik"
                    )
                    merged_entry: dict[str, str] = self._merge_entry_values(
                        nikl=nikl_entry, topik=topik_entry
                    )
                    results += [merged_entry]
                else:
                    expanded_entries: list[dict[str, str]] = self._expand_entries(
                        entries
                    )
                    results += expanded_entries
        self.entries = results

    def create_tsv(self, file_path: str) -> None:
        """Write the merged entries to a TSV file, sorted by Korean characters in the word."""
        data: list[dict[str, str]] = sorted(
            self.entries,
            key=lambda x: re.sub(
                r"[^\uAC00-\uD7A3\u1100-\u11FF\u3130-\u318F\uA960-\uA97F\uD7B0-\uD7FF]",
                "",
                x["word"],
            ),
        )
        with open(file_path, "w", encoding="utf-8") as f:
            headers: list[str] = [
                "rank",
                "word",
                "part_of_speech",
                "hanja",
                "explanation",
                "nikl_level",
                "topik_level",
            ]
            tsv_writer = csv.DictWriter(f, fieldnames=headers, delimiter="\t")
            tsv_writer.writeheader()

            for entry in data:
                entry.pop("source", None)
                entry.pop("level", None)
                tsv_writer.writerow(entry)

        print(f"Results written to {file_path}...")
