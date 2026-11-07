"""F1 statistics: the joint bound must be joint, not a per-scenario relabel."""

import numpy as np
import pytest

from fineprint.repetitions import (
    ALPHA,
    SCENARIOS,
    UPPER_BOUND_LIMIT,
    binomial_upper_bound,
    cluster_upper_bound,
    simultaneous_upper_bound,
)


def test_alpha_matches_the_nominal_level():
    assert ALPHA == 0.10
    assert UPPER_BOUND_LIMIT == 0.12


def test_simultaneous_bound_covers_the_worst_scenario():
    rng = np.random.default_rng(3)
    arrays = [rng.beta(2, 18, 400) for _ in range(4)]
    joint = simultaneous_upper_bound(arrays, seed=1)
    per_scenario = [cluster_upper_bound(a, seed=1) for a in arrays]
    assert joint >= max(per_scenario) - 1e-12
    assert joint < 1.0


def test_simultaneous_bound_is_exact_for_constants():
    arrays = [np.full(200, 0.05), np.full(200, 0.07)]
    assert simultaneous_upper_bound(arrays, seed=0) == pytest.approx(0.07)


def test_simultaneous_bound_rejects_ragged_input():
    with pytest.raises(ValueError, match="equal length"):
        simultaneous_upper_bound([np.zeros(10), np.zeros(11)])


def test_binomial_bound_is_conservative():
    # 100/200 successes: the upper 95% bound must exceed the point estimate.
    assert binomial_upper_bound(100, 200) > 0.5


def test_preregistered_scenarios_are_fixed():
    assert set(SCENARIOS) == {
        "linear_n500", "hetero_n500", "nonlinear_n200", "heavytail_n1000",
    }
    assert all(s.n > 0 and s.p > 0 for s in SCENARIOS.values())
