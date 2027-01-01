"""Small exact contract checks; no C90 outcome data or decoder benchmark."""
import itertools
import random


def span_basis(columns):
    basis = {}
    pivots = []
    for j, col in columns:
        while col:
            bit = col.bit_length() - 1
            if bit in basis:
                col ^= basis[bit]
            else:
                basis[bit] = col
                pivots.append(j)
                break
    return basis, pivots


def pivot_bound(cols, target, weights, fixed):
    residual, factor = target, 1
    for j, b in fixed.items():
        residual ^= cols[j] if b else 0
        factor *= weights[j][b]
    remaining = [j for j in range(len(cols)) if j not in fixed]
    basis, pivots = span_basis((j, cols[j]) for j in remaining)
    while residual:
        bit = residual.bit_length() - 1
        if bit not in basis:
            return 0
        residual ^= basis[bit]
    for j in remaining:
        factor *= max(weights[j]) if j in pivots else sum(weights[j])
    return factor


def exact_mass(cols, target, weights, fixed):
    total = 0
    for bits in itertools.product((0, 1), repeat=len(cols)):
        if any(bits[j] != b for j, b in fixed.items()):
            continue
        out, w = 0, 1
        for j, b in enumerate(bits):
            out ^= cols[j] if b else 0
            w *= weights[j][b]
        if out == target:
            total += w
    return total


def main():
    rng = random.Random(375001)
    checks = strict = zero = 0
    for _ in range(200):
        n = rng.randrange(1, 9)
        m = rng.randrange(1, 6)
        cols = [rng.randrange(1 << m) for _ in range(n)]
        weights = [tuple(rng.randrange(5) for _ in range(2)) for _ in range(n)]
        fixed = {j: rng.randrange(2) for j in range(n) if rng.randrange(3) == 0}
        for target in range(1 << m):
            z = exact_mass(cols, target, weights, fixed)
            u = pivot_bound(cols, target, weights, fixed)
            assert 0 <= z <= u
            checks += 1
            strict += z < u
            zero += u == 0
    # Exhaust all 3-class accounted/remainder vectors on a small integer grid.
    certificates = regret_checks = 0
    for accounted in itertools.product(range(4), repeat=3):
        for extra in itertools.product(range(4), repeat=3):
            z = tuple(a + e for a, e in zip(accounted, extra))
            r = sum(extra)
            for a in range(3):
                rival = max(accounted[j] for j in range(3) if j != a)
                if accounted[a] > rival + r:
                    assert z[a] > max(z[j] for j in range(3) if j != a)
                    certificates += 1
                if sum(accounted):
                    # Exact cross multiplication of the conditional regret bound.
                    assert (max(z) - z[a]) * sum(accounted) <= max(0, rival + r - accounted[a]) * sum(z)
                    regret_checks += 1
    print(f'pivot={checks} strict={strict} zero_upper={zero} certificates={certificates} regret={regret_checks}')


if __name__ == '__main__':
    main()
