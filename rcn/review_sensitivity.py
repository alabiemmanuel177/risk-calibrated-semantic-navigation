"""Exact finite distributions for paired-label and empirical map-bootstrap checks."""
from collections import Counter
from fractions import Fraction


def integer_distribution(weights, draws):
    """Counts of ordered draws of integer values, with integer multiplicities."""
    if draws < 0 or not weights or any(int(k) != k or int(v) != v or v <= 0 for k, v in weights.items()):
        raise ValueError('Nonnegative draw count and positive integer weights required')
    distribution = {0: 1}
    for _ in range(draws):
        updated = Counter()
        for total, ways in distribution.items():
            for value, count in weights.items():
                updated[total + value] += ways * count
        distribution = dict(updated)
    assert sum(distribution.values()) == sum(weights.values()) ** draws
    return distribution


def exact_sign_flip(values):
    """Inclusive two-sided absolute-sum tail; sign exchangeability is an assumption."""
    values = list(values)
    if any(int(v) != v for v in values):
        raise ValueError('Integer differences required')
    distribution = {0: 1}
    nonzero = [abs(int(v)) for v in values if v]
    for value in nonzero:
        updated = Counter()
        for total, ways in distribution.items():
            updated[total + value] += ways
            updated[total - value] += ways
        distribution = dict(updated)
    denominator = 2 ** len(nonzero)
    assert sum(distribution.values()) == denominator
    observed = abs(sum(values))
    numerator = sum(ways for total, ways in distribution.items() if abs(total) >= observed)
    return {'p_two_sided': float(Fraction(numerator, denominator)),
            'tail_assignments': str(numerator), 'assignments': str(denominator),
            'nonzero_units': len(nonzero), 'zero_units': len(values) - len(nonzero)}


def exact_map_bootstrap(map_counts, scenarios_per_map):
    """Percentile interval from resampling entire equally weighted maps, exactly."""
    values = list(map_counts)
    if not values or scenarios_per_map <= 0 or any(int(v) != v for v in values):
        raise ValueError('Nonempty integer map counts and positive scenario count required')
    distribution = integer_distribution(Counter(values), len(values))
    denominator = len(values) ** len(values)
    def quantile(probability):
        cumulative = 0
        for total, ways in sorted(distribution.items()):
            cumulative += ways
            if cumulative * probability.denominator >= probability.numerator * denominator:
                return total / (len(values) * scenarios_per_map)
        raise AssertionError('Unreachable quantile')
    return {'interval': [quantile(Fraction(1, 40)), quantile(Fraction(39, 40))],
            'method': 'Whole-map empirical percentile bootstrap, exact integer convolution; inverse-CDF quantiles',
            'ordered_resamples': str(denominator), 'support_points': len(distribution),
            'maps': len(values), 'scenarios_per_map': scenarios_per_map,
            'monte_carlo_error': False,
            'population_coverage_exact': False}
