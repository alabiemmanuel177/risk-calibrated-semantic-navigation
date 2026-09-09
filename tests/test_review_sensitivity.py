from collections import Counter
from itertools import product

import pytest

from rcn.review_sensitivity import exact_sign_flip, exact_map_bootstrap, integer_distribution


def test_sign_flip_matches_exhaustive_assignments_with_ties_and_zeros():
    values = [-2, 0, 1, 3]
    sums = [sum(a*b for a,b in zip(values, signs)) for signs in product([-1,1], repeat=4)]
    expected = sum(abs(s) >= abs(sum(values)) for s in sums)/len(sums)
    assert exact_sign_flip(values)['p_two_sided'] == expected
    assert exact_sign_flip([0,0])['p_two_sided'] == 1
    assert exact_sign_flip([-v for v in values])['p_two_sided'] == expected


def test_bootstrap_distribution_matches_all_ordered_cluster_resamples():
    population = [-2, 0, 0, 1]
    expected = Counter(sum(v) for v in product(population, repeat=4))
    assert integer_distribution(Counter(population), 4) == dict(expected)
    draws = sorted(sum(v)/8 for v in product(population, repeat=4))
    from math import ceil
    interval = [draws[ceil(len(draws)*q)-1] for q in [.025,.975]]
    result = exact_map_bootstrap(population, 2)
    assert result['interval'] == interval
    assert result['ordered_resamples'] == str(4**4)
    assert not result['population_coverage_exact']


def test_rejects_noninteger_differences_and_empty_bootstrap():
    with pytest.raises(ValueError): exact_sign_flip([.5])
    with pytest.raises(ValueError): exact_map_bootstrap([], 18)
