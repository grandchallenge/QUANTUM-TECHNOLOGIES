"""Exact integer verification of local Fourier-mode composition. No QTR outcome data."""
from itertools import product
from random import Random


def character(q, x):
    return 1 - 2 * ((q & x).bit_count() % 2)


def transform(f, q):
    return sum(w * character(q, x) for x, w in f.items())


def convolution(f, g):
    h = {}
    for x, a in f.items():
        for y, b in g.items():
            h[x ^ y] = h.get(x ^ y, 0) + a * b
    return h


def local(center, generators, weights):
    # Independent basis required, verified for this fixture by distinct images.
    f = {}
    for t, w in enumerate(weights):
        x = center
        for j, g in enumerate(generators):
            if t >> j & 1:
                x ^= g
        assert x not in f
        f[x] = w
    return f


def positive_local_weights(r, rng):
    # Autocorrelation gives nonnegative Walsh coefficients; add identity mass
    # for strict positivity. This is a controlled sufficient-condition fixture.
    a = {i: rng.randrange(6) for i in range(1 << r)}
    b = convolution(a, a)
    b[0] += 1
    return [b[i] for i in range(1 << r)]


def verify():
    rng = Random(375002)
    modes = contrasts = mixtures = 0
    for trial in range(240):
        k = rng.randrange(1, 7)
        N = 1 << k
        blocks = []
        a = 0
        for j in range(rng.randrange(2, 6)):
            r = rng.randrange(1, min(3, k) + 1)
            # Random coordinate subspace with nontrivial overlap allowed.
            gs = [1 << i for i in rng.sample(range(k), r)]
            center = rng.randrange(N)
            ws = positive_local_weights(r, rng)
            assert all(transform(dict(enumerate(ws)), q) > 0 for q in range(1 << r))
            blocks.append(local(center, gs, ws))
            a ^= center
        full = {0: 1}
        for f in blocks:
            full = convolution(full, f)
        # Candidate centered Fourier coefficients at selected independent characters.
        cs = []
        for j in range(k):
            q = 1 << j
            v = character(q, a)
            for f in blocks:
                v *= transform(f, q)
            assert v > 0
            cs.append(v)
        gap_numerator = 2 * min(cs)
        for b in range(N):
            if b != a:
                assert N * (full.get(a, 0) - full.get(b, 0)) >= gap_numerator
                contrasts += 1
        modes += 1
        # Adverse branch represented only by total mass R. Candidate stays
        # globally optimal if the unnormalized certified gap exceeds R.
        R = (gap_numerator - 1) // N
        b = a ^ rng.randrange(1, N)
        full[b] = full.get(b, 0) + R
        assert all(full[a] > full.get(x, 0) for x in range(N) if x != a)
        mixtures += 1
    # Local strict modes alone do NOT compose under XOR.
    bad = None
    for xs in product(range(1, 5), repeat=4):
        if xs[0] <= max(xs[1:]):
            continue
        for ys in product(range(1, 5), repeat=4):
            if ys[0] <= max(ys[1:]):
                continue
            h = convolution(dict(enumerate(xs)), dict(enumerate(ys)))
            if h[0] < max(h.values()):
                bad = (xs, ys, tuple(h[i] for i in range(4)))
                break
        if bad:
            break
    assert bad is not None
    # Exponential structured family: 2^k labels, k local two-entry tables;
    # no global enumeration. Each centered block has weights (3,1).
    k = 128
    # Each selected Fourier coefficient = 2*4^(k-1), hence gap >=1
    # in unnormalized mass units. Actual runner-up gap is 2*3^(k-1).
    assert (2 * 2 * 4 ** (k - 1)) // (1 << k) <= 2 * 3 ** (k - 1)
    print(f'modes={modes} contrasts={contrasts} mixtures={mixtures} failures=0')
    print('local-mode counterexample:', bad)
    print('structured k=128: 256 local entries; 2^128 global labels; no enumeration')


if __name__ == '__main__':
    verify()
