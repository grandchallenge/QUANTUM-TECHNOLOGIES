"""Small exact structural controls: C18 source construction, no C90 data."""
from collections import defaultdict
from itertools import product
from math import prod
from random import Random


def parity(x): return x.bit_count() & 1

def span(cols):
    out={0}
    for c in cols: out |= {x^c for x in out}
    return out

def rank(cols):
    piv={}
    for c in cols:
        while c:
            b=c.bit_length()-1
            if b in piv: c^=piv[b]
            else: piv[b]=c; break
    return len(piv)

def solve(eqs):
    piv={}
    for c,b in eqs:
        while c:
            j=c.bit_length()-1
            if j in piv:
                v,d=piv[j]; c^=v; b^=d
            else: piv[j]=(c,b); break
        if not c and b: return None
    ans=0
    for j,(c,b) in sorted(piv.items()):
        if parity(c&ans)!=b: ans|=1<<j
    return ans

def c18():
    # Reconstruct reference/tcm_qdec_004.py construct_code at protected base.
    rows=[]
    for a,b in product(range(3),repeat=2):
        A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3]
        B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b]
        rows.append(sum(1<<j for j in A)+sum(1<<(9+j) for j in B))
    L=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]]
    lr=[sum(1<<j for j in row) for row in L]
    H=[sum(parity((1<<j)&row)<<i for i,row in enumerate(rows)) for j in range(18)]
    L=[sum(parity((1<<j)&row)<<i for i,row in enumerate(lr)) for j in range(18)]
    assert rank(H)==7 and rank([h|(l<<9) for h,l in zip(H,L)])==11
    return H,L

def region(H,L,ix,k,weights):
    f={0:[1]+[0]*((1<<k)-1)}
    for j in ix:
        g=defaultdict(lambda:[0]*(1<<k))
        for h,arr in f.items():
            for x,v in enumerate(arr):
                if v:
                    g[h][x]+=v*weights[j][0]
                    g[h^H[j]][x^L[j]]+=v*weights[j][1]
        f=dict(g)
    return f

def conv(regs,k):
    f={0:[1]+[0]*((1<<k)-1)}
    for reg in regs:
        g=defaultdict(lambda:[0]*(1<<k))
        for h,a in f.items():
            for t,b in reg.items():
                for x,u in enumerate(a):
                    if u:
                        for y,v in enumerate(b):
                            if v: g[h^t][x^y]+=u*v
        f=dict(g)
    return f

def spectra(reg,k):
    return {h:[sum((-1 if parity(q&x) else 1)*v for x,v in enumerate(arr)) for q in range(1<<k)] for h,arr in reg.items()}

def gauge(spec,s,k,d):
    # unknowns a_i (k each) and common T (k rows, d bits each)
    m=len(spec); eq=[]
    for i,reg in enumerate(spec):
        other=span([h for j,r in enumerate(spec) if j!=i for h in r])
        for h,hat in reg.items():
            if (h^s) not in other: continue
            for q,v in enumerate(hat):
                if not v: continue
                mask=q<<(i*k)
                for l in range(k):
                    if q>>l&1: mask |= h<<(m*k+l*d)
                eq.append((mask,int(v<0)))
    sol=solve(eq)
    if sol is None: return None
    a=0
    for i in range(m): a^=(sol>>(i*k))&((1<<k)-1)
    for l in range(k): a^=parity((sol>>(m*k+l*d))&s)<<l
    return a

def metrics(H,L,parts,d):
    full=rank(H); r=[]; b=[]
    for ix in parts:
        hs=[H[i] for i in ix]; other=[H[i] for i in range(len(H)) if i not in ix]
        rh=rank(hs)
        b.append(rh+rank(other)-full)
        r.append(rank([H[i]|(L[i]<<d) for i in ix])-rh)
    return b,r,sum(rank([H[i] for i in ix]) for ix in parts)-full

def main():
    H,L=c18(); k=4; d=9; n=18
    partitions={'halves':[list(range(9)),list(range(9,18))], 'three_contiguous':[list(range(i,i+6)) for i in range(0,18,6)], 'paired_cells':[list(range(i,i+3))+list(range(9+i,12+i)) for i in range(0,9,3)], 'singletons':[[i] for i in range(n)], 'unsplit':[list(range(n))]}
    # Fixed reference BSC p=.1 integer weights. Small protected C18 control only.
    w=[(9,1)]*n
    oracle=region(H,L,list(range(n)),k,w)
    for name,parts in partitions.items():
        regs=[region(H,L,ix,k,w) for ix in parts]
        spec=[spectra(f,k) for f in regs]
        count=ties=0
        for s,arr in oracle.items():
            a=gauge(spec,s,k,d)
            if a is not None:
                assert arr[a]==max(arr)
                count+=1; ties+=arr.count(arr[a])>1
        b,r,D=metrics(H,L,parts,d)
        print(name,'boundary',b,'fiber',r,'branch_log2',D,'gauge',count,'/',len(oracle),'ties',ties)
    # Positive coupled synthetic case: H shared parity, local logical independent
    H=[1,0,1,0]; L=[1,2,1,4]; k=3; d=1
    regs=[region(H,L,ix,k,[(9,1)]*4) for ix in [[0,1],[2,3]]]
    oracle=conv(regs,k)
    for s,arr in oracle.items():
        a=gauge([spectra(r,k) for r in regs],s,k,d)
        assert a is not None and arr[a]==max(arr)
    print('coupled positive fixture: 2/2 syndromes')

if __name__=='__main__': main()
