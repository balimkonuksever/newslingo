import numpy as np

from newslingo_ml import article_eval_v2
from newslingo_ml.ordinal import apply_cutpoints


def test_more_texts_at_the_users_level_wins():
    plain = {"exact": 0.55, "mae": 0.5}
    assert article_eval_v2.choose_rule(plain, {"exact": 0.60, "mae": 0.6}) == "adjusted"
    assert article_eval_v2.choose_rule(plain, {"exact": 0.50, "mae": 0.3}) == "plain"


def test_a_tie_goes_to_the_lower_error_and_then_to_the_plain_rule():
    plain = {"exact": 0.55, "mae": 0.5}
    assert article_eval_v2.choose_rule(plain, {"exact": 0.55, "mae": 0.45}) == "adjusted"
    assert article_eval_v2.choose_rule(plain, {"exact": 0.55, "mae": 0.5}) == "plain"
    assert article_eval_v2.choose_rule(plain, {"exact": 0.55, "mae": 0.6}) == "plain"


def test_cuts_move_to_where_one_labeller_draws_the_line():
    # Texts the labeller calls A1 (1) score up to 2.45, which rounding calls A2.
    means = np.array([2.38, 2.42, 2.45, 2.48, 2.65, 2.9, 3.2])
    labels = np.array([1, 1, 1, 2, 2, 3, 3])
    cuts = article_eval_v2.fit_cuts(means, labels)
    assert apply_cutpoints(means, cuts).tolist() == labels.tolist()
    assert all(isinstance(cut, float) for cut in cuts)
