"""Exact C18 projected logical marginal certificate checks; no C90 outcomes."""
from itertools import combinations,product
from collections import defaultdict
from random import Random
from qtr_separator_alignment_control import c18,region,parity


def acquire(H,L,qs,w):
    # Syndrome + at most two logical parity bits; never all logical labels.
    projected=[sum(parity(q&l)<<j for j,q in enumerate(qs)) for l in L]
    return region(H,projected,list(range(len(H))),len(qs),w)


def tree_lower(S,p,pair,k):
    # Kruskal maximum spanning tree of certified lower intersection masses.
    parent=list(range(k))
    def root(x):
        while parent[x]!=x: x=parent[x]
        return x
    saved=0
    for (i,j),arr in sorted(pair.items(),key=lambda z:-z[1][3]):
        a,b=root(i),root(j)
        if a!=b: parent[a]=b; saved+=arr[3]
    return max(0,S-sum(p)+saved)


def sat(k,unary,pair,threshold,force):
    # A node 2*i+b means bit i=b. Forbidden patterns produce implications.
    g=[[] for _ in range(2*k)]; rg=[[] for _ in g]
    def edge(a,b): g[a].append(b); rg[b].append(a)
    def unit(i,b): edge(2*i+(b^1),2*i+b)
    unit(force,1)
    for i,arr in enumerate(unary):
        for b in (0,1):
            if arr[b]<threshold: unit(i,b^1)
    for (i,j),arr in pair.items():
        for b,c in product((0,1),repeat=2):
            if arr[b+2*c]<threshold:
                edge(2*i+b,2*j+(c^1)); edge(2*j+c,2*i+(b^1))
    seen=set(); order=[]
    def visit(x):
        seen.add(x)
        for y in g[x]:
            if y not in seen: visit(y)
        order.append(x)
    for x in range(2*k):
        if x not in seen: visit(x)
    labels={}
    def assign(x,c):
        labels[x]=c
        for y in rg[x]:
            if y not in labels: assign(y,c)
    for x in reversed(order):
        if x not in labels: assign(x,x)
    return all(labels[2*i]!=labels[2*i+1] for i in range(k))


def cert(S,unary,pair):
    k=len(unary); a=sum((arr[1]>arr[0])<<i for i,arr in enumerate(unary))
    u=[tuple(arr[b^((a>>i)&1)] for b in (0,1)) for i,arr in enumerate(unary)]
    p={(i,j):tuple(arr[b^((a>>i)&1)^(((a>>j)&1)<<1)] for b in range(4)) for (i,j),arr in pair.items()}
    low0=max(0,S-sum(arr[1] for arr in u)); up0=max(arr[1] for arr in u)
    low=tree_lower(S,[arr[1] for arr in u],p,k)
    unique=low>0 and not any(sat(k,u,p,low,i) for i in range(k))
    return a,low0>up0,low>up0,unique,low


def main():
    H,L=c18(); k=4; w=[(9,1)]*len(H)
    s0=acquire(H,L,[],w); us=[acquire(H,L,[1<<i],w) for i in range(k)]
    ps={(i,j):acquire(H,L,[1<<i,1<<j],w) for i,j in combinations(range(k),2)}
    # Full logical oracle only for finite mathematical verification.
    oracle=region(H,L,list(range(len(H))),k,w)
    counts=[0]*4; covered=[0]*4; ties=0
    for s,arr in oracle.items():
        unary=[u[s] for u in us]; pair={ij:p[s] for ij,p in ps.items()}
        for i in range(k): assert unary[i]==[sum(v for x,v in enumerate(arr) if x>>i&1==b) for b in (0,1)]
        for (i,j),v in pair.items(): assert v==[sum(m for x,m in enumerate(arr) if ((x>>i)&1)+2*((x>>j)&1)==b) for b in range(4)]
        a,*out,low=cert(s0[s][0],unary,pair)
        assert low<=arr[a]; assert not any(out) or arr[a]>max(v for x,v in enumerate(arr) if x!=a)
        for i,b in enumerate([arr[a]==max(arr)]+out): counts[i]+=b
        ties+=arr.count(max(arr))>1
    print('C18 128 syndromes: candidate_is_mode, union, tree, tree+2SAT =',counts,'ties=',ties)
    print('projected tables: max states',max(sum(len(v) for v in t.values()) for t in list(ps.values())+us+[s0]),'oracle states',sum(map(len,oracle.values())))
    # Independent controls of the certificate logic, not decoding benchmarks.
    rng=Random(375005); n=0; extras=0
    for _ in range(400):
        k=rng.randrange(2,7); arr=[rng.randrange(1,20) for _ in range(1<<k)]
        # half of fixtures have a concentrated candidate, with ties possible elsewhere
        if _%2: arr[rng.randrange(len(arr))]+=sum(arr)
        u=[[sum(v for x,v in enumerate(arr) if x>>i&1==b) for b in (0,1)] for i in range(k)]
        p={(i,j):[sum(v for x,v in enumerate(arr) if ((x>>i)&1)+2*((x>>j)&1)==b) for b in range(4)] for i,j in combinations(range(k),2)}
        a,b,c,d,lo=cert(sum(arr),u,p)
        assert lo<=arr[a] and (not d or arr[a]>max(v for x,v in enumerate(arr) if x!=a))
        assert not b or c; assert not c or d
        extras+=d and not b; n+=1
    print('finite controls',n,'extra certificates',extras,'failures=0')
if __name__=='__main__': main()
