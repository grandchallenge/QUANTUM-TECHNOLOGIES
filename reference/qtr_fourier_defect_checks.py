"""Exact signed-defect envelopes on finite XOR-convolution controls."""
from itertools import product
from random import Random
from qtr_fourier_contract import character, transform, convolution, local


def verify():
    rng = Random(375003)
    contrasts = cases = tightened = 0
    for trial in range(300):
        k = rng.randrange(1, 7)
        N = 1 << k
        m = rng.randrange(2, 5)
        blocks = []
        a = 0
        # Center choices are arbitrary, not selected by exact global answer.
        for _ in range(m):
            r = rng.randrange(1, min(k, 3) + 1)
            gs = [1 << i for i in rng.sample(range(k), r)]
            center = rng.randrange(N)
            w = [rng.randrange(1, 8) for _ in range(1 << r)]
            blocks.append(local(0, gs, w))
            a ^= center
        tables = [[transform(f,q) for q in range(N)] for f in blocks]
        masses = [t[0] for t in tables]
        from math import prod
        C = [prod(t[q] for t in tables) for q in range(N)]
        D = sum(-v for v in C if v < 0)
        # Full tables used ONLY as a finite verification oracle. Production
        # uses local/joint projected character tables, with rank multiplicity.
        U1 = sum(sum(-v for v in t if v < 0)*prod(masses[j] for j in range(m) if j!=i) for i,t in enumerate(tables))
        U2 = sum(min([sum(-v*abs(tables[j][q]) for q,v in enumerate(tables[i]) if v<0)*prod(masses[h] for h in range(m) if h not in (i,j)) for j in range(m) if j!=i]) for i in range(m))
        assert D <= U2 <= U1
        tightened += U2 < U1
        full = {0:1}
        for f in blocks:
            full = convolution(full, f)
        for b in range(1,N):
            positive = sum(C[1<<j] for j in range(k) if C[1<<j] > 0 and (b>>j)&1)
            assert N*(full.get(0,0)-full.get(b,0)) >= 2*(positive-U2)
            contrasts += 1
        cases += 1
    print(f'cases={cases} contrast_checks={contrasts} strict_pair_tightening={tightened} failures=0')

if __name__=='__main__':
    verify()
