"""Compressed Fourier defect computation; full tables only in finite oracle."""
from math import prod
from random import Random
from qtr_fourier_contract import local, transform


def fwht(weights):
    a = list(weights)
    assert a and len(a) & (len(a)-1) == 0
    h = 1
    while h < len(a):
        for j in range(0, len(a), 2*h):
            for i in range(j,j+h):
                x,y = a[i],a[i+h]
                a[i],a[i+h] = x+y,x-y
        h *= 2
    return a


def image_basis(cols):
    piv = {}
    for c in cols:
        while c:
            h = c.bit_length()-1
            if h in piv:
                c ^= piv[h]
            else:
                piv[h] = c
                break
    return list(piv.values())


def image_points(basis):
    out = [0]
    for b in basis:
        out += [x^b for x in out]
    return out


def project(q, basis):
    return sum(((q&b).bit_count()%2)<<j for j,b in enumerate(basis))


def pair_sum(k, bi, bj, ci, cj):
    ri = len(bi)
    cols = [project(1<<j,bi) | (project(1<<j,bj)<<ri) for j in range(k)]
    basis = image_basis(cols)
    mask = (1<<ri)-1
    return (1<<(k-len(basis)))*sum(max(0,-ci[t&mask])*abs(cj[t>>ri]) for t in image_points(basis))


def defects(k, bases, tables):
    m = len(bases)
    masses = [t[0] for t in tables]
    u1 = sum((1<<(k-len(bases[i])))*sum(max(0,-v) for v in tables[i])*prod(masses[j] for j in range(m) if j!=i) for i in range(m))
    if m==1:
        return u1,u1
    u2 = sum(min(pair_sum(k,bases[i],bases[j],tables[i],tables[j])*prod(masses[h] for h in range(m) if h not in (i,j)) for j in range(m) if j!=i) for i in range(m))
    return u1,u2


def verify():
    rng = Random(375004)
    pairs = cases = 0
    for _ in range(300):
        k = rng.randrange(1,8)
        m = rng.randrange(1,5)
        bases = [image_basis([rng.randrange(1,1<<k) for _ in range(rng.randrange(1,min(k,3)+1))]) for _ in range(m)]
        weights = [[rng.randrange(8) for _ in range(1<<len(b))] for b in bases]
        tables = [fwht(w) for w in weights]
        full = [[transform(local(0,b,w),q) for q in range(1<<k)] for b,w in zip(bases,weights)]
        masses = [t[0] for t in full]
        for i in range(m):
            assert all(full[i][q]==tables[i][project(q,bases[i])] for q in range(1<<k))
            for j in range(m):
                if i!=j:
                    oracle = sum(max(0,-a)*abs(b) for a,b in zip(full[i],full[j]))
                    assert pair_sum(k,bases[i],bases[j],tables[i],tables[j])==oracle
                    pairs+=1
        U1,U2 = defects(k,bases,tables)
        D = sum(max(0,-prod(t[q] for t in full)) for q in range(1<<k))
        assert D<=U2<=U1
        cases+=1
    # Actual compressed calculation in 128 logical dimensions, overlapping
    # rank-one supports, mixed sign spectra. No global enumeration.
    k=128
    bases=[[1<<i] for i in range(k)]+[[1]]
    tables=[fwht([3,1]) for _ in range(k)]+[fwht([1,3])]
    U1,U2=defects(k,bases,tables)
    assert 0<U2<U1
    print(f'cases={cases} exact_pair_image_checks={pairs} failures=0')
    print('128-bit compressed calculation: 129 local rank-one tables, max pair rank 2, U2/U1=',U2//(U1//2),'/2')


if __name__=='__main__':
    verify()
