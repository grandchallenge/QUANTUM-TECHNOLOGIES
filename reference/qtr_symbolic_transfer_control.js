// QTR WP01 model-parametric probability and continuum decision laws. Run with node.
function transferControl(){
 const assert=(v,m)=>{if(!v)throw Error(m)}, parity=x=>{let p=0;while(x){p^=1;x&=x-1}return p};
 let rows=[];for(let a=0;a<3;a++)for(let b=0;b<3;b++){let A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3],B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b];rows.push(A.reduce((v,j)=>v|(1<<j),0)|B.reduce((v,j)=>v|(1<<(9+j)),0))}
 let lr=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]].map(r=>r.reduce((v,j)=>v|(1<<j),0));
 let col=(r,j)=>r.reduce((v,x,i)=>v|(parity(x&(1<<j))<<i),0),H=Array.from({length:18},(_,j)=>col(rows,j)),L=Array.from({length:18},(_,j)=>col(lr,j)),cols=H.map((h,j)=>h|(L[j]<<9));
 let syndromes=new Set([0]);for(let h of H)for(let t of [...syndromes])syndromes.add(t^h);let ss=[...syndromes].sort((a,b)=>a-b);assert(ss.length===128,"syndrome count");
 // Formal coefficient DP, independent of channel. (i,j) indexes group weights.
 let f=new Map([[0,Int32Array.from({length:100},(_,i)=>i===0?1:0)]]),coefUpdates=0,coefPeak=1;
 for(let p=0;p<18;p++){
  let g=new Map(),shift=p<9?10:1;
  const get=t=>{if(!g.has(t))g.set(t,new Int32Array(100));return g.get(t)};
  for(let [t,a] of f){let z=get(t),o=get(t^cols[p]);for(let i=0;i<100;i++)if(a[i]){assert(i+shift<100,"degree");z[i]+=a[i];o[i+shift]+=a[i];coefUpdates+=2}}
  f=g;coefPeak=Math.max(coefPeak,[...f.values()].reduce((v,a)=>v+a.reduce((s,x)=>s+Number(x!==0),0),0))
 }
 let terms=[...f.values()].reduce((v,a)=>v+a.reduce((s,x)=>s+Number(x!==0),0),0);
 assert(f.size===2048&&[...f.values()].reduce((s,a)=>s+a.reduce((v,x)=>v+x,0),0)===2**18,"enumerator");
 let evalLedger={powerMuls:0,monomialMuls:0,termMuls:0,termAdds:0,models:0},numLedger={updates:0,models:0};
 function powers(a,n,ledger){let p=[1n];for(let i=1;i<=n;i++){p.push(p[i-1]*BigInt(a));ledger.powerMuls++}return p}
 function evaluate(a,b,ledger){
  ledger.models++;let x=powers(a,9,ledger),y=powers(b,9,ledger),d=powers(60,18,ledger),mon=[];
  for(let i=0;i<10;i++)for(let j=0;j<10;j++){mon.push(x[i]*y[j]*d[18-i-j]);ledger.monomialMuls+=2}
  let g=new Map();for(let [t,c] of f){let v=0n;for(let i=0;i<100;i++)if(c[i]){v+=BigInt(c[i])*mon[i];ledger.termMuls++;ledger.termAdds++}g.set(t,v)}return g
 }
 function fresh(a,b,ledger){
  let g=new Map([[0,1n]]);ledger.models++;
  for(let j=0;j<18;j++){let d=new Map(),w=BigInt(j<9?a:b);for(let [t,v] of g){d.set(t,(d.get(t)||0n)+60n*v);d.set(t^cols[j],(d.get(t^cols[j])||0n)+w*v);ledger.updates+=2}g=d}return g
 }
 let exactChecks=0;for(let [a,b] of [[3,3],[3,15],[15,3],[15,15],[7,11],[11,7]]){let u=evaluate(a,b,evalLedger),v=fresh(a,b,numLedger);for(let [t,m] of u){assert(m===v.get(t),"model transfer");exactChecks++}}
 let transformLedger={basisMuls:0,basisAdds:0,transformMuls:0,transformAdds:0,contrastChecks:0},midpointLedger={powerMuls:0,monomialMuls:0,termMuls:0,termAdds:0,models:0},midpointOracle={models:0,updates:0};
 function basisTransform(a,b){
  let T=[];for(let j=0;j<10;j++){
   let p=[1n];for(let i=0;i<9;i++){let A=i<j?BigInt(a):60n,B=i<j?BigInt(b):60n,n=Array(p.length+1).fill(0n);for(let k=0;k<p.length;k++){n[k]+=p[k]*A;n[k+1]+=p[k]*B;transformLedger.basisMuls+=2;transformLedger.basisAdds+=2}p=n}T.push(p)
  }return T
 }
 function transform(c,X,Y){
  let u=Array(100).fill(0n),v=Array(100).fill(0n);
  for(let i=0;i<10;i++)for(let j=0;j<10;j++)if(c[10*i+j])for(let m=0;m<10;m++){u[10*m+j]+=BigInt(c[10*i+j])*X[i][m];transformLedger.transformMuls++;transformLedger.transformAdds++}
  for(let m=0;m<10;m++)for(let j=0;j<10;j++)if(u[10*m+j])for(let n=0;n<10;n++){v[10*m+n]+=u[10*m+j]*Y[j][n];transformLedger.transformMuls++;transformLedger.transformAdds++}return v
 }
 let boxes=[],gridLedger={updates:0,models:0};const corners=[0,9,90,99];
 for(let [name,a,b,c,d] of [["broad",3,15,3,15],["narrow",5,9,5,9],["asymmetric",3,7,10,14]]){
  let mid=evaluate((a+b)/2,(c+d)/2,midpointLedger),midFresh=fresh((a+b)/2,(c+d)/2,midpointOracle);for(let [t,m] of mid)assert(m===midFresh.get(t),"midpoint");
  let X=basisTransform(a,b),Y=basisTransform(c,d),proof=[],weak=0,strict=0,canonical=0,nonzeroWeak=0;
  for(let s of ss){
   let candidate=0;for(let q=1;q<16;q++)if(mid.get(s|(q<<9))>mid.get(s|(candidate<<9)))candidate=q;
   let A=transform(f.get(s|(candidate<<9)),X,Y),ok=true,strong=true,canonicalOK=true;
   for(let q=0;q<16;q++)if(q!==candidate){
    let B=transform(f.get(s|(q<<9)),X,Y),nn=A.every((v,i)=>v>=B[i]),pos=corners.every(i=>A[i]>B[i]);transformLedger.contrastChecks+=100;
    ok&&=nn;strong&&=nn&&pos;canonicalOK&&=nn&&(q>candidate||pos)
   }
   weak+=Number(ok);strict+=Number(strong);canonical+=Number(canonicalOK);nonzeroWeak+=Number(ok&&s!==0);
   proof.push({s,candidate,ok,strong,canonicalOK,stable:true,stableStrict:true})
  }
  let gridChecks=0,certChecks=0,strictChecks=0,canonicalChecks=0,gridPoints=0;
  for(let i=a;i<=b;i++)for(let j=c;j<=d;j++){
   let g=fresh(i,j,gridLedger);gridPoints++;
   for(let r of proof){
    let masses=Array.from({length:16},(_,q)=>g.get(r.s|(q<<9))),best=masses.reduce((v,w)=>v>w?v:w),m=masses[r.candidate],unique=masses.filter(x=>x===best).length===1;
    r.stable&&=m===best;r.stableStrict&&=m===best&&unique;gridChecks++;
    if(r.ok){assert(m===best,"continuum certificate");certChecks++}
    if(r.strong){assert(m===best&&unique,"strict certificate");strictChecks++}
    if(r.canonicalOK){assert(r.candidate===masses.indexOf(best),"canonical logical label");canonicalChecks++}
   }
  }
  boxes.push({name,bounds:[a,b,c,d],weak,strict,canonical,nonzeroWeak,gridStable:proof.filter(r=>r.stable).length,gridStableStrict:proof.filter(r=>r.stableStrict).length,gridPoints,gridChecks,certChecks,strictChecks,canonicalChecks,examples:proof.filter(r=>r.strong).slice(0,3).map(({s,candidate})=>({s,candidate})),weakOnlyExample:proof.find(r=>r.ok&&!r.strong)?.s??null,failedExample:proof.find(r=>!r.ok)?.s??null})
 }
 return {compile:{coefUpdates,coefPeak,terms,classes:f.size},evalLedger,numLedger,exactChecks,boxes,transformLedger,midpointLedger,midpointOracle,gridLedger,criterion:boxes.some(b=>["broad","asymmetric"].includes(b.name)&&b.nonzeroWeak>0)};
}
console.log(JSON.stringify(transferControl(),null,2));
