// Exact lazy regional character-gauge reuse and selective acquisition control.
function reuseControl(){
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a},assert=x=>{if(!x)throw Error("failed")};
 let rows=[];for(let a=0;a<3;a++)for(let b=0;b<3;b++){let A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3],B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b];rows.push(A.reduce((v,j)=>v|(1<<j),0)|B.reduce((v,j)=>v|(1<<(9+j)),0))}
 let lr=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]].map(r=>r.reduce((v,j)=>v|(1<<j),0));
 let col=(r,j)=>r.reduce((v,x,i)=>v|(parity(x&(1<<j))<<i),0),H=Array.from({length:18},(_,j)=>col(rows,j)),L=Array.from({length:18},(_,j)=>col(lr,j)),order=[0,1,2,3,4,12,5,13,14,15,16,17,6,7,8,9,10,11],n=18,k=4;
 function lin(cols){let p=new Map();for(let [i,v] of cols.entries()){let x=v,z=1<<i;while(x){let b=31-Math.clz32(x);if(p.has(b)){let [y,w]=p.get(b);x^=y;z^=w}else{p.set(b,[x,z]);break}}}return p}
 function solve(p,x){let z=0;while(x){let b=31-Math.clz32(x);if(!p.has(b))return null;let [y,w]=p.get(b);x^=y;z^=w}return z}
 let h=order.map(j=>H[j]),l=order.map(j=>L[j]),suffix=Array.from({length:n+1},(_,i)=>lin(h.slice(i))),rowbases=Array.from({length:n+1},(_,i)=>lin(Array.from({length:9},(_,r)=>h.slice(i).reduce((v,c,j)=>v|(((c>>r)&1)<<j),0))));
 function signature(i,q){let x=l.slice(i).reduce((v,c,j)=>v|(parity(q&c)<<j),0);for(let b of [...rowbases[i].keys()].sort((a,b)=>b-a))if(x>>b&1)x^=rowbases[i].get(b)[0];return x}
 function loglabel(i,mask){let v=0;for(let j=i;j<n;j++)if(mask>>(j-i)&1)v^=l[j];return v}
 let layers=[[0]],edges=[],suffixLabel=[];for(let i=0;i<n;i++){let next=new Set(),e=new Map();for(let t of layers[i]){let a=[];for(let b=0;b<2;b++){let u=t^(b?h[i]:0);if(solve(suffix[i+1],u)!==null){a.push([u,b]);next.add(u)}}e.set(t,a)}edges.push(e);layers.push([...next])}for(let i=0;i<=n;i++)suffixLabel.push(new Map(layers[i].map(t=>[t,loglabel(i,solve(suffix[i],t))])));
 const queries=[0,1,2,4,8,3,5,9,6,10,12],basis=[1,2,4,8],pairs=[[0,1,3],[0,2,5],[0,3,9],[1,2,6],[1,3,10],[2,3,12]],min=(a,b)=>a<b?a:b,max=(a,b)=>a>b?a:b,abs=a=>a<0n?-a:a;
 // Structural quotient is compiled lazily for only the requested character masks.
 let sigcache=new Map(),signatureRequests=0;function sig(i,q){let key=i*16+q;if(!sigcache.has(key)){sigcache.set(key,signature(i,q));signatureRequests++}return sigcache.get(key)}
 function evaluator(s){
  let z=solve(suffix[0],s);assert(z!==null);
  let zlabels=Array.from({length:n+1},(_,i)=>loglabel(i,z>>i)),cache=new Map(),updates=0,hits=0,calls=0,phaseFlips=0;
  function f(i,t,q){
   calls++;let key=i+":"+t+":"+sig(i,q),found=cache.get(key);
   if(found){hits++;let phase=parity((q^found.q)&(suffixLabel[i].get(t)^zlabels[i]));phaseFlips+=phase;return phase?-found.v:found.v}
   let v=0n;if(i===n){assert(t===0);v=1n}else for(let [u,b] of edges[i].get(t)){let e=b^((z>>i)&1);v+=f(i+1,u,q)*(e?1n:9n)*(e&&parity(q&l[i])?-1n:1n);updates++}
   cache.set(key,{q,v});return v
  }
  return {query:q=>f(0,0,q),stats:()=>({updates,hits,calls,phaseFlips,entries:cache.size})};
 }
 function tree(ws){let p=[0,1,2,3],root=x=>{while(p[x]!==x)x=p[x];return x};let v=0n;for(let [i,j,w] of ws.sort((a,b)=>a[2]>b[2]?-1:a[2]<b[2]?1:0)){let a=root(i),b=root(j);if(a!==b){p[a]=b;v+=w}}return v}
 function upper(m){let p=new Map();for(let [q,v] of [...m].sort((a,b)=>a[1]<b[1]?-1:a[1]>b[1]?1:a[0]-b[0])){let x=q;while(x){let b=31-Math.clz32(x);if(p.has(b))x^=p.get(b);else{p.set(b,x);break}}if(p.size===k)return v}throw Error("rank")}
 function policy(query){let z=query(0),v=basis.map(query),a=basis.reduce((x,q,i)=>x|(v[i]<0n?q:0),0),m=new Map(basis.map((q,i)=>[q,(z-(parity(q&a)?-v[i]:v[i]))/2n])),initial=[...m.values()].reduce((a,b)=>a+b,0n),used=[0,...basis],trace=[];
 function lower(over=null){return max(0n,z-initial+tree(pairs.map(([i,j,q])=>{let u=m.get(1<<i),v=m.get(1<<j);return [i,j,m.has(q)?(u+v-m.get(q))/2n:(over==="all"||q===over)?min(u,v):max(0n,u+v-z)]})))}
 while(true){let lo=lower(),up=upper(m);trace.push([lo,up]);if(lo>up)return {a,cert:true,used,trace};let rem=pairs.filter(e=>!m.has(e[2]));if(!rem.length)return {a,cert:false,used,trace};let opt=new Map(m);for(let [i,j,q] of rem)opt.set(q,abs(m.get(1<<i)-m.get(1<<j)));if(lower("all")<=upper(opt))return {a,cert:false,used,trace};let pick=rem[0],score=null;for(let e of rem){let [i,j,q]=e,mm=new Map(m);mm.set(q,abs(m.get(1<<i)-m.get(1<<j)));let gain=lower(q)-lo+up-upper(mm);if(score===null||gain>score){score=gain;pick=e}}let q=pick[2],x=query(q);m.set(q,(z-(parity(q&a)?-x:x))/2n);used.push(q)}
 }
 let F=new Map([[0,1n]]);for(let j=0;j<n;j++){let G=new Map(),v=h[j]|(l[j]<<9);for(let [x,w] of F){G.set(x,(G.get(x)||0n)+9n*w);G.set(x^v,(G.get(x^v)||0n)+w)}F=G}
 let all=[...new Set([...F.keys()].map(x=>x&511))],tot={updates:0,hits:0,calls:0,phaseFlips:0,entries:0,requests:0,cert:0,certUpdates:0,certRequests:0,lessJoint:0,certLessJoint:0},queryChecks=0,peakCache=0,all11Stats=new Set(),basisStats=new Set(),hist={};
 for(let s of all){let o=Array.from({length:16},(_,x)=>F.get(s|(x<<9))||0n),e=evaluator(s);
 function checked(q){let w=e.query(q),exact=o.reduce((v,z,x)=>v+(parity(q&x)?-z:z),0n);assert(w===exact);queryChecks++;return w}
 let r=policy(checked),st=e.stats(),rival=o.reduce((v,x,i)=>i===r.a?v:max(v,x),0n);for(let [lo,up] of r.trace)assert(lo<=o[r.a]&&up>=rival);assert(!r.cert||o[r.a]>rival);for(let key of ["updates","hits","calls","phaseFlips","entries"])tot[key]+=st[key];tot.requests+=r.used.length;tot.cert+=Number(r.cert);tot.certUpdates+=r.cert?st.updates:0;tot.certRequests+=r.cert?r.used.length:0;tot.lessJoint+=Number(st.updates<3550);tot.certLessJoint+=Number(r.cert&&st.updates<3550);peakCache=Math.max(peakCache,st.entries);hist[r.used.length]=(hist[r.used.length]||0)+1;
 let b=evaluator(s);for(let q of [0,...basis])b.query(q);basisStats.add(b.stats().updates);for(let q of queries.slice(5))b.query(q);all11Stats.add(b.stats().updates)
 }
 assert(tot.requests===1003&&tot.cert===37);
 return {tot,queryChecks,peakCache,basisStats:[...basisStats],all11Stats:[...all11Stats],signatureRequests,hist,independentUpdates:1003*636,fullLocalUpdates:128*3550,globalCachedUpdates:33770};
}
console.log(JSON.stringify(reuseControl(),null,2));
