// QTR WP01 bounded C18 mathematical replay. Run: node reference/qtr_selective_parity_control.js
function main() {
  "use strict";
  // C18 source construction: reference/tcm_qdec_004.py at c3c0b847...
  const parity=x=>{let r=0;while(x){r^=1;x&=x-1}return r};
  function code(){
    let rows=[];
    for(let a=0;a<3;a++)for(let b=0;b<3;b++){
      const A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3];
      const B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b];
      rows.push(A.reduce((v,j)=>v|(1<<j),0)|B.reduce((v,j)=>v|(1<<(9+j)),0));
    }
    const lr=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]].map(r=>r.reduce((v,j)=>v|(1<<j),0));
    const col=(r,j)=>r.reduce((v,x,i)=>v|(parity(x&(1<<j))<<i),0);
    return [Array.from({length:18},(_,j)=>col(rows,j)),Array.from({length:18},(_,j)=>col(lr,j))];
  }
  const [H,L]=code(), k=4, basis=[1,2,4,8], edges=[];
  for(let i=0;i<k;i++)for(let j=i+1;j<k;j++)edges.push([i,j,(1<<i)^(1<<j)]);
  const min=(a,b)=>a<b?a:b,max=(a,b)=>a>b?a:b,abs=a=>a<0n?-a:a;
  function dp(q,full=false){
    let f=new Map([[0,1n]]),transitions=0,peak=1;
    for(let j=0;j<H.length;j++){
      let g=new Map();
      const h=full?H[j]|(L[j]<<9):H[j],sign=full||!parity(q&L[j])?1n:-1n;
      for(const [s,w] of f){
        g.set(s,(g.get(s)||0n)+9n*w);
        g.set(s^h,(g.get(s^h)||0n)+sign*w);
        transitions+=2;
      }
      f=g;peak=Math.max(peak,g.size);
    }
    return {f,transitions,peak};
  }
  function tree(weights){
    const p=[0,1,2,3],root=x=>{while(p[x]!==x)x=p[x];return x};
    let sum=0n;
    for(const [i,j,w] of [...weights].sort((a,b)=>a[2]>b[2]?-1:a[2]<b[2]?1:0)){
      const a=root(i),b=root(j);if(a!==b){p[a]=b;sum+=w}
    }
    return sum;
  }
  function upper(m){
    const piv={};let r=0;
    for(const [q,v] of [...m].sort((a,b)=>a[1]<b[1]?-1:a[1]>b[1]?1:a[0]-b[0])){
      let x=q;
      while(x){
        const j=31-Math.clz32(x);
        if(piv[j])x^=piv[j];else{piv[j]=x;r++;break}
      }
      if(r===k)return v;
    }
    throw Error("rank");
  }
  function mismatch(z,a,q,v){
    const d=z-(parity(q&a)?-v:v);
    if(d<0n||d%2n)throw Error("invalid signed marginal");
    return d/2n;
  }
  function attempt(s,mode,query){
    const z=query(0).get(s),a=basis.reduce((v,q)=>v|(query(q).get(s)<0n?q:0),0);
    const m=new Map(basis.map(q=>[q,mismatch(z,a,q,query(q).get(s))]));
    const initial=[...m.values()].reduce((a,b)=>a+b,0n),visited=[];
    let cert=false,lo=0n,up=0n,stop="exhausted",trace=[];
    function bounds(over=null){
      const weights=edges.map(([i,j,q])=>{
        const u=m.get(1<<i),v=m.get(1<<j);
        const w=m.has(q)?(u+v-m.get(q))/2n:(over==="all"||q===over)?min(u,v):max(0n,u+v-z);
        return [i,j,w];
      });
      return max(0n,z-initial+tree(weights));
    }
    while(true){
      lo=bounds();up=upper(m);trace.push([lo,up]);
      if(lo>up){cert=true;stop="certified";break}
      const remaining=edges.filter(e=>!m.has(e[2]));
      if(!remaining.length)break;
      if(mode==="optimistic"){
        const optimistic=new Map(m);
        for(const [i,j,q] of remaining)optimistic.set(q,abs(m.get(1<<i)-m.get(1<<j)));
        // Cannot ever satisfy this fixed family of tree/bottleneck tests.
        if(bounds("all")<=upper(optimistic)){stop="family-impossible";break}
      }
      let pick=remaining[0];
      if(mode!=="lex"){
        let score=null;
        for(const e of remaining){
          const [i,j,q]=e,mm=new Map(m);
          mm.set(q,abs(m.get(1<<i)-m.get(1<<j)));
          const gain=bounds(q)-lo+up-upper(mm);
          if(score===null||gain>score){score=gain;pick=e}
        }
      }
      const q=pick[2];m.set(q,mismatch(z,a,q,query(q).get(s)));visited.push(q);
    }
    return {a,cert,lo,up,visited,stop,trace};
  }
  const results={}, records={};
  for(const mode of ["lex","adaptive","optimistic"]){
    const cache=new Map();
    function query(q){if(!cache.has(q))cache.set(q,dp(q));return cache.get(q).f}
    const S=query(0),rows=[];
    for(const s of S.keys())rows.push({s,...attempt(s,mode,query)});
    records[mode]=rows;
    const hist={},certRows={},stops={};
    let covered=0,queries=0,certQueries=0;
    for(const r of rows){
      covered+=Number(r.cert);queries+=r.visited.length;certQueries+=r.cert?r.visited.length:0;
      hist[r.visited.length]=(hist[r.visited.length]||0)+1;
      stops[r.stop]=(stops[r.stop]||0)+1;
      if(r.cert)certRows[r.visited.length]=(certRows[r.visited.length]||0)+1;
    }
    results[mode]={covered,queries,certQueries,hist,stops,distinctTables:cache.size,transitions:[...cache.values()].reduce((v,r)=>v+r.transitions,0),singleTablePeak:128,finalEntries:128*cache.size,certRows};
  }
  // Independent verification oracle, built only after the query policies finish.
  const oracle=dp(0,true),byS=new Map();
  for(const [v,m] of oracle.f){
    const s=v&511,x=v>>9;
    if(!byS.has(s))byS.set(s,Array(16).fill(0n));
    byS.get(s)[x]=m;
  }
  const unique=[...byS.values()].filter(a=>a.filter(x=>x===a.reduce(max)).length===1).length;
  let traceChecks=0;
  for(const rows of Object.values(records))for(const r of rows){
    const o=byS.get(r.s),rival=o.reduce((v,x,i)=>i===r.a?v:max(v,x),0n);
    for(const [lo,up] of r.trace){if(lo>o[r.a]||up<rival)throw Error("invalid bounds");traceChecks++}
    if(r.cert&&!(o[r.a]>rival))throw Error("invalid certificate");
  }
  for(const r of records.optimistic){
    const control=records.adaptive.find(x=>x.s===r.s);
    if(r.cert!==control.cert)throw Error("lost certificate");
  }
  // Separate arbitrary integer-weight finite controls, random candidates.
  let state=375006;
  const rand=n=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n};
  const trials=500;
  for(let t=0;t<trials;t++){
    const z=Array.from({length:16},()=>BigInt(1+rand(97))),s=z.reduce((a,b)=>a+b),a=rand(16),m=new Map();
    for(const q of [...basis,...edges.map(e=>e[2])])m.set(q,z.reduce((v,w,x)=>v+(parity(q&(x^a))?w:0n),0n));
    const ws=edges.map(([i,j,q])=>[i,j,(m.get(1<<i)+m.get(1<<j)-m.get(q))/2n]);
    const lo=max(0n,s-basis.reduce((v,q)=>v+m.get(q),0n)+tree(ws));
    if(lo>z[a]||upper(m)<z.reduce((v,w,x)=>x===a?v:max(v,w),0n))throw Error("random failed");
  }
  return {results,unique,full:{transitions:oracle.transitions,peak:oracle.peak,entries:oracle.f.size},traceChecks,trials};
}
console.log(JSON.stringify(main(),null,2));
