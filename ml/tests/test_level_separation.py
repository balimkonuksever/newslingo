import numpy as np

from newslingo_ml.article_eval_separation import APP, NEW, PLAIN, adopted
from newslingo_ml.level_separation import choose, higher_chance, separation
from newslingo_ml.level_signals import ANCHORED, RULE, SHARE, readings


def _main(new: tuple[float, float], app: tuple[float, float], plain: tuple[float, float]) -> dict:
    return {
        "scores": {
            name: {"agreement": {"exact": exact, "within_one": within}}
            for name, (exact, within) in ((NEW, new), (APP, app), (PLAIN, plain))
        }
    }


def test_adoption_needs_more_exact_than_both_and_no_less_within_one_than_rounding() -> None:
    assert adopted(_main((0.40, 0.80), (0.19, 0.62), (0.32, 0.80)))
    assert not adopted(_main((0.32, 0.90), (0.19, 0.62), (0.32, 0.80)))  # a tie with rounding
    assert not adopted(_main((0.40, 0.79), (0.19, 0.62), (0.32, 0.80)))  # fewer within one
    assert not adopted(_main((0.30, 0.90), (0.35, 0.62), (0.20, 0.80)))  # below the app's lines


def test_the_fixed_rule_is_an_anchored_reading() -> None:
    assert RULE in ANCHORED
    assert RULE in readings(SHARE)


def test_higher_chance_counts_ties_as_half() -> None:
    assert higher_chance(np.array([1.0, 2.0]), np.array([2.0, 3.0])) == 0.875


def test_separation_counts_stories_whose_rounded_levels_rise() -> None:
    values = np.array([2.0, 2.2, 3.0, 3.0, 3.1, 2.9])
    levels = np.array([1, 2, 3, 1, 2, 3])
    result = separation(values, levels, ["a", "a", "a", "b", "b", "b"])
    assert result["stories_levels_rising"] == 0.5
    assert result["stories_in_order"] == 0.5


def test_choose_skips_a_reading_that_separates_worse_than_the_mean() -> None:
    candidates = {name: {"stories_levels_rising": 0.5} for name in ANCHORED}
    candidates[ANCHORED[0]]["stories_levels_rising"] = 0.9
    differences = {name: {"separation": {"high": 0.01}} for name in ANCHORED}
    assert choose(candidates, differences) == ANCHORED[0]
    differences[ANCHORED[0]]["separation"]["high"] = -0.001
    assert choose(candidates, differences) == ANCHORED[1]
