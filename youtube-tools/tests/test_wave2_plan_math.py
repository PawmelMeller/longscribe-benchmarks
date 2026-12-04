"""Arithmetic behind amendment 1, section A1.5, of PROSPECTIVE_WAVE2_DESIGN.md. Standard library only."""
from __future__ import annotations

import itertools


def sign_flip_p(d: list[int]) -> float:
    """Exact two-sided sign-flip p-value on the sum of per-video error differences (zeros drop out)."""
    d = [x for x in d if x != 0]
    if not d:
        return 1.0
    observed = abs(sum(d))
    hits = sum(abs(sum(s * x for s, x in zip(signs, d))) >= observed
               for signs in itertools.product((1, -1), repeat=len(d)))
    return hits / 2 ** len(d)


def test_smallest_attainable_p_is_two_over_two_to_the_k():
    for k in range(1, 13):
        assert sign_flip_p([5] * k) == 2 / 2 ** k
    assert sign_flip_p([5, 0, 0, 3]) == 2 / 2 ** 2  # zero differences drop out


def test_sum_of_error_differences_matches_micro_wer_difference():
    errors_a, errors_b, words = [10, 30, 5], [12, 25, 9], [100, 300, 50]
    d = [a - b for a, b in zip(errors_a, errors_b)]
    assert abs(sum(d) / sum(words) - (sum(errors_a) - sum(errors_b)) / sum(words)) < 1e-12


def test_holm_thresholds_in_the_amendment():
    def first_k_that_can_pass(m: int) -> int:
        return next(k for k in range(1, 30) if 2 / 2 ** k <= 0.05 / m)

    assert first_k_that_can_pass(3) == 7  # family F1, three URL products
    assert first_k_that_can_pass(6) == 8  # section 8 original: four products
    assert 2 / 2 ** 9 < 0.004  # F2, LongScribe on 9 videos
    assert 2 / 2 ** 4 > 0.05  # YouTubeTranscript.dev on 4 videos: descriptive only
