from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
import unicodedata
from typing import Sequence


NORMALIZATION_VERSION = "asr-text-v1"
_NUMBER_RE = re.compile(r"(?<!\w)[+-]?(?:[$€£])?\d[\d,]*(?:\.\d+)?%?(?!\w)")


@dataclass(frozen=True)
class ErrorStats:
    substitutions: int
    deletions: int
    insertions: int
    reference_units: int

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def rate(self) -> float:
        if self.reference_units == 0:
            return float(self.errors)
        return self.errors / self.reference_units

    def as_dict(self) -> dict[str, int | float]:
        return {
            "substitutions": self.substitutions,
            "deletions": self.deletions,
            "insertions": self.insertions,
            "errors": self.errors,
            "reference_units": self.reference_units,
            "rate": self.rate,
        }


@dataclass(frozen=True)
class RecallStats:
    matches: int
    total: int
    missing: tuple[str, ...] = ()

    @property
    def rate(self) -> float:
        if self.total == 0:
            return 1.0
        return self.matches / self.total

    def as_dict(self) -> dict[str, object]:
        return {
            "matches": self.matches,
            "total": self.total,
            "rate": self.rate,
            "missing": list(self.missing),
        }


def _is_ascii_digit(value: str) -> bool:
    return len(value) == 1 and "0" <= value <= "9"


def normalize_text(text: str) -> str:
    """Normalize ASR text for benchmark comparison.

    Rules are intentionally small and versioned: NFKC, casefolding, whitespace
    collapse, punctuation/symbol removal, decimal preservation, and thousands
    separator removal. The original evidence is never modified; this function is
    applied only to in-memory scoring copies.
    """

    value = unicodedata.normalize("NFKC", str(text)).casefold()
    chars: list[str] = []

    for index, char in enumerate(value):
        previous = value[index - 1] if index > 0 else ""
        following = value[index + 1] if index + 1 < len(value) else ""

        if char in {"'", "’"} and previous.isalpha() and following.isalpha():
            continue

        if char == "." and _is_ascii_digit(previous) and _is_ascii_digit(following):
            chars.append(char)
            continue

        if char == "," and _is_ascii_digit(previous) and _is_ascii_digit(following):
            # Treat groups of exactly three following digits as thousands separators.
            tail = value[index + 1 : index + 4]
            after_tail = value[index + 4 : index + 5]
            if len(tail) == 3 and tail.isdigit() and not (after_tail and after_tail[0].isdigit()):
                continue
            chars.append(".")
            continue

        category = unicodedata.category(char)
        if category.startswith("P") or category.startswith("S"):
            chars.append(" ")
        else:
            chars.append(char)

    return " ".join("".join(chars).split())


def _choose_state(candidates: Sequence[tuple[int, int, int, int]]) -> tuple[int, int, int, int]:
    # Stable tie-break: fewer total edits, then fewer substitutions, deletions,
    # insertions. Tests use unambiguous cases; the tie-break keeps output stable.
    return min(candidates, key=lambda item: (item[0], item[1], item[2], item[3]))


def _edit_stats(reference: Sequence[str], hypothesis: Sequence[str]) -> ErrorStats:
    # Each DP cell is (cost, substitutions, deletions, insertions). Keeping only
    # two rows avoids O(n*m) memory. Accuracy samples are intentionally short;
    # multi-hour workflow speed is measured separately from transcript WER.
    previous: list[tuple[int, int, int, int]] = [(j, 0, 0, j) for j in range(len(hypothesis) + 1)]

    for i, reference_unit in enumerate(reference, start=1):
        current: list[tuple[int, int, int, int]] = [(i, 0, i, 0)]
        for j, hypothesis_unit in enumerate(hypothesis, start=1):
            if reference_unit == hypothesis_unit:
                current.append(previous[j - 1])
                continue

            sub = previous[j - 1]
            delete = previous[j]
            insert = current[j - 1]
            current.append(
                _choose_state(
                    (
                        (sub[0] + 1, sub[1] + 1, sub[2], sub[3]),
                        (delete[0] + 1, delete[1], delete[2] + 1, delete[3]),
                        (insert[0] + 1, insert[1], insert[2], insert[3] + 1),
                    )
                )
            )
        previous = current

    _, substitutions, deletions, insertions = previous[-1]
    return ErrorStats(
        substitutions=substitutions,
        deletions=deletions,
        insertions=insertions,
        reference_units=len(reference),
    )


def word_error_stats(reference: str, hypothesis: str) -> ErrorStats:
    return _edit_stats(normalize_text(reference).split(), normalize_text(hypothesis).split())


def character_error_stats(reference: str, hypothesis: str) -> ErrorStats:
    reference_chars = list(normalize_text(reference).replace(" ", ""))
    hypothesis_chars = list(normalize_text(hypothesis).replace(" ", ""))
    return _edit_stats(reference_chars, hypothesis_chars)


def critical_term_recall(required_terms: Sequence[str], hypothesis: str) -> RecallStats:
    normalized_hypothesis = f" {normalize_text(hypothesis)} "
    missing: list[str] = []
    matches = 0

    for original_term in required_terms:
        normalized_term = normalize_text(original_term)
        if normalized_term and f" {normalized_term} " in normalized_hypothesis:
            matches += 1
        else:
            missing.append(str(original_term))

    return RecallStats(matches=matches, total=len(required_terms), missing=tuple(missing))


def _canonical_number(token: str) -> str:
    cleaned = token.strip().replace(",", "").replace("%", "")
    cleaned = cleaned.lstrip("$€£")
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return cleaned
    if value == value.to_integral():
        return format(value.quantize(Decimal("1")), "f")
    return format(value.normalize(), "f")


def _number_tokens(text: str) -> list[str]:
    value = unicodedata.normalize("NFKC", str(text))
    return [_canonical_number(match.group(0)) for match in _NUMBER_RE.finditer(value)]


def number_recall(reference: str, hypothesis: str) -> RecallStats:
    reference_numbers = _number_tokens(reference)
    hypothesis_counts = Counter(_number_tokens(hypothesis))
    reference_counts = Counter(reference_numbers)
    matches = sum((reference_counts & hypothesis_counts).values())

    missing_counts = reference_counts - hypothesis_counts
    missing: list[str] = []
    for token in reference_numbers:
        if missing_counts[token] > 0:
            missing.append(token)
            missing_counts[token] -= 1

    return RecallStats(matches=matches, total=len(reference_numbers), missing=tuple(missing))
