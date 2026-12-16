// Exact cumulative WP01 controls; run with node.
function cumulative(){
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a},assert=(x,m="check")=>{if(!x)throw Error(m)},min=(a,b)=>a<b?a:b,max=(a,b)=>a>b?a:b,abs=a=>a<0n?-a:a;
 let rows=[];for(let a=0;a<3;a++)for(let b=0;b<3;b++){let A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3],B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b];rows.push(A.reduce((v,j)=>v|(1<<j),0)|B.reduce((v,j)=>v|(1<<(9+j)),0))}
 let lr=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]].map(r=>r.reduce((v,j)=>v|(1<<j),0));
 let col=(r,j)=>r.reduce((v,x,i)=>v|(parity(x&(1<<j))<<i),0),order=[0,1,2,3,4,12,5,13,14,15,16,17,6,7,8,9,10,11],n=18,k=4,h=order.map(j=>col(rows,j)),l=order.map(j=>col(lr,j));
 function lin(cols){let p=new Map();for(let [i,v] of cols.entries()){let x=v,z=1<<i;while(x){let b=31-Math.clz32(x);if(p.has(b)){let [y,w]=p.get(b);x^=y;z^=w}else{p.set(b,[x,z]);break}}}return p}
 function solve(p,x){let z=0;while(x){let b=31-Math.clz32(x);if(!p.has(b))return null;let [y,w]=p.get(b);x^=y;z^=w}return z}
 let suffix=Array.from({length:n+1},(_,i)=>lin(h.slice(i))),rowbases=Array.from({length:n+1},(_,i)=>lin(Array.from({length:9},(_,r)=>h.slice(i).reduce((v,c,j)=>v|(((c>>r)&1)<<j),0))));
 function signature(i,q){let x=l.slice(i).reduce((v,c,j)=>v|(parity(q&c)<<j),0);for(let b of [...rowbases[i].keys()].sort((a,b)=>b-a))if(x>>b&1)x^=rowbases[i].get(b)[0];return x}
 function loglabel(i,mask){let v=0;for(let j=i;j<n;j++)if(mask>>(j-i)&1)v^=l[j];return v}
 const basis=[1,2,4,8],pairs=[[0,1,3],[0,2,5],[0,3,9],[1,2,6],[1,3,10],[2,3,12]];
 function tree(ws){let p=[0,1,2,3],root=x=>{while(p[x]!==x)x=p[x];return x};let v=0n;for(let [i,j,w] of ws.sort((a,b)=>a[2]>b[2]?-1:a[2]<b[2]?1:0)){let a=root(i),b=root(j);if(a!==b){p[a]=b;v+=w}}return v}
 function upper(m){let p=new Map();for(let [q,v] of [...m].sort((a,b)=>a[1]<b[1]?-1:a[1]>b[1]?1:a[0]-b[0])){let x=q;while(x){let b=31-Math.clz32(x);if(p.has(b))x^=p.get(b);else{p.set(b,x);break}}if(p.size===k)return v}throw Error("rank")}
 function policy(query){let z=query(0),v=basis.map(query),a=basis.reduce((x,q,i)=>x|(v[i]<0n?q:0),0),m=new Map(basis.map((q,i)=>[q,(z-(parity(q&a)?-v[i]:v[i]))/2n])),initial=[...m.values()].reduce((a,b)=>a+b,0n),used=[0,...basis],trace=[];
 function lower(over=null){return max(0n,z-initial+tree(pairs.map(([i,j,q])=>{let u=m.get(1<<i),v=m.get(1<<j);return [i,j,m.has(q)?(u+v-m.get(q))/2n:(over==="all"||q===over)?min(u,v):max(0n,u+v-z)]})))}
 while(true){let lo=lower(),up=upper(m);trace.push([lo,up]);if(lo>up)return {a,cert:true,used,trace};let rem=pairs.filter(e=>!m.has(e[2]));if(!rem.length)return {a,cert:false,used,trace};let opt=new Map(m);for(let [i,j,q] of rem)opt.set(q,abs(m.get(1<<i)-m.get(1<<j)));if(lower("all")<=upper(opt))return {a,cert:false,used,trace};let pick=rem[0],score=null;for(let e of rem){let [i,j,q]=e,mm=new Map(m);mm.set(q,abs(m.get(1<<i)-m.get(1<<j)));let gain=lower(q)-lo+up-upper(mm);if(score===null||gain>score){score=gain;pick=e}}let q=pick[2],x=query(q);m.set(q,(z-(parity(q&a)?-x:x))/2n);used.push(q)}
 }
 // Exact reference computed separately; no data from it enter policy.
 let F=new Map([[0,1n]]);for(let j=0;j<n;j++){let G=new Map(),v=h[j]|(l[j]<<9);for(let [x,w] of F){G.set(x,(G.get(x)||0n)+9n*w);G.set(x^v,(G.get(x^v)||0n)+w)}F=G}
 // Syndrome set generated from H alone, not outcome oracle.
 let S=new Set([0]);for(let c of h)for(let t of [...S])S.add(t^c);let all=[...S].sort((a,b)=>a-b);
 function stream(seed){let a=[...all],x=seed>>>0;for(let i=a.length-1;i>0;i--){x^=x<<13;x^=x>>>17;x^=x<<5;x>>>=0;let j=x%(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
 function run(seed,cap,persist){
 let cache=new Map(), sigcache=new Map(),witness=new Map(),ever=new Set(),tot={updates:0,hits:0,priorHits:0,misses:0,recomputed:0,evictions:0,peak:0,lookups:0,phaseChecks:0,phaseFlips:0,signatureComputations:0,witnessSolves:0,feasibilityTests:0,requests:0,cert:0,fallback:0,inverseAdds:0,oracleChecks:0,boundChecks:0},per=[];
 function sig(i,q){let key=i*16+q;if(!sigcache.has(key)){sigcache.set(key,signature(i,q));tot.signatureComputations++}return sigcache.get(key)}
 function wit(i,t){let key=i*512+t;if(!witness.has(key)){let z=solve(suffix[i],t);witness.set(key,z===null?null:loglabel(i,z));tot.witnessSolves++}return witness.get(key)}
 for(let [arrival,s] of stream(seed).entries()){
  if(!persist)cache.clear();
  let start=tot.updates,prior=tot.priorHits;
  function f(i,t,q){
   tot.feasibilityTests++;let label=wit(i,t);if(label===null)return 0n;
   if(i===n)return 1n;
   // Root values never retained. Numerical canonical value is scoped to
   // actual suffix residual, quotient signature and fixed local weights.
   let key=(i*512+t)*262144+sig(i,q),phase=parity(q&label);
   if(i!==0){tot.lookups++;if(cache.has(key)){let rec=cache.get(key);cache.delete(key);cache.set(key,rec);tot.hits++;tot.priorHits+=Number(rec.arrival!==arrival);tot.phaseChecks++;tot.phaseFlips+=phase;return phase?-rec.v:rec.v}
    tot.misses++;if(ever.has(key))tot.recomputed++;ever.add(key)}
   let v=0n;
   for(let b=0;b<2;b++){let u=t^(b?h[i]:0);tot.feasibilityTests++;if(wit(i+1,u)===null)continue;v+=f(i+1,u,q)*(b?1n:9n)*(b&&parity(q&l[i])?-1n:1n);tot.updates++}
   if(i!==0){tot.phaseChecks++;tot.phaseFlips+=phase;cache.set(key,{v:phase?-v:v,arrival});if(cache.size>cap){cache.delete(cache.keys().next().value);tot.evictions++}tot.peak=Math.max(tot.peak,cache.size)}
   return v
  }
  let acquired=new Map();function query(q){if(!acquired.has(q)){acquired.set(q,f(0,s,q));tot.requests++}return acquired.get(q)}
  let r=policy(query),a=r.a,dist=null;tot.cert+=Number(r.cert);tot.fallback+=Number(!r.cert);
  if(!r.cert){
   let v=Array.from({length:16},(_,q)=>query(q));
   for(let step=1;step<16;step*=2)for(let i=0;i<16;i+=2*step)for(let j=i;j<i+step;j++){let u=v[j],w=v[j+step];v[j]=u+w;v[j+step]=u-w;tot.inverseAdds+=2}
   dist=v.map(x=>{assert(x>=0n&&x%16n===0n,"inverse");return x/16n});a=dist.indexOf(dist.reduce(max))
  }
  // All policy/fallback computation for this arrival is finished.
  let o=Array.from({length:16},(_,x)=>F.get(s|(x<<9))||0n);
  for(let [q,v] of acquired){assert(v===o.reduce((z,x,i)=>z+(parity(q&i)?-x:x),0n),"query");tot.oracleChecks++}
  if(dist)for(let i=0;i<16;i++){assert(dist[i]===o[i],"distribution");tot.oracleChecks++}
  let rival=o.reduce((v,x,i)=>i===r.a?v:max(v,x),0n);for(let [lo,up] of r.trace){assert(lo<=o[r.a]&&up>=rival,"bound");tot.boundChecks++}
  assert(o[a]===o.reduce(max)&&(!r.cert||o[r.a]>rival),"mode");
  per.push({updates:tot.updates-start,priorHits:tot.priorHits-prior})
 }
 assert(tot.cert===37&&tot.fallback===91);
 let avg=a=>a.reduce((v,x)=>v+x.updates,0)/a.length;
 return {seed,cap,persist,...tot,first32:avg(per.slice(0,32)),last32:avg(per.slice(-32)),uniqueKeys:ever.size,structuralWitnessEntries:witness.size,signatureEntries:sigcache.size}
 }
 let results=[];for(let seed of [375008,375009,375010])for(let cap of [512,1024,2048,4096])for(let persist of [false,true])results.push(run(seed,cap,persist));
 return {results,baseline:{localJoint:128*3550,globalJoint:32766},criterion:results.filter(x=>x.cap===2048&&x.persist).every(x=>x.updates<results.find(y=>y.seed===x.seed&&y.cap===x.cap&&!y.persist).updates)};
}
console.log(JSON.stringify(cumulative(),null,2));
