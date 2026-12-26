// Exact fixed-syndrome full logical comparator, same C18 order.
function jointControl(){
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a},assert=x=>{if(!x)throw Error("failed")};
 let rows=[];for(let a=0;a<3;a++)for(let b=0;b<3;b++){let A=[3*((a+1)%3)+b,3*a+b,3*a+(b+2)%3],B=[3*a+(b+1)%3,3*a+b,3*((a+2)%3)+b];rows.push(A.reduce((v,j)=>v|(1<<j),0)|B.reduce((v,j)=>v|(1<<(9+j)),0))}
 let lr=[[0,2,3,4,8,9],[0,2,4,5,6,7],[1,2,7,10],[0,1,6,9]].map(r=>r.reduce((v,j)=>v|(1<<j),0));
 let col=(r,j)=>r.reduce((v,x,i)=>v|(parity(x&(1<<j))<<i),0),H=Array.from({length:18},(_,j)=>col(rows,j)),L=Array.from({length:18},(_,j)=>col(lr,j)),order=[0,1,2,3,4,12,5,13,14,15,16,17,6,7,8,9,10,11];
 let span=cols=>{let S=new Set([0]);for(let h of cols)for(let t of [...S])S.add(t^h);return S};
 const suffix=Array.from({length:19},(_,i)=>span(order.slice(i).map(j=>H[j])));
 // oracle over all syndrome and logical labels.
 let F=new Map([[0,1n]]);for(let j=0;j<18;j++){let G=new Map(),h=H[j]|(L[j]<<9);for(let [x,w] of F){G.set(x,(G.get(x)||0n)+9n*w);G.set(x^h,(G.get(x^h)||0n)+w)}F=G}
 let counts=new Set(),peaks=new Set(),checks=0;for(let s of span(H)){
  let f=new Map([[0,1n]]),updates=0,peak=1;
  for(let i=0;i<18;i++){let j=order[i],g=new Map(),h=H[j]|(L[j]<<9);for(let [x,w] of f)for(let b=0;b<2;b++){let y=x^(b?h:0);if(!suffix[i+1].has((y&511)^s))continue;g.set(y,(g.get(y)||0n)+w*(b?1n:9n));updates++}f=g;peak=Math.max(peak,f.size)}
  for(let q=0;q<16;q++){let key=s|(q<<9);assert(f.get(key)===F.get(key));checks++}counts.add(updates);peaks.add(peak);
 }
 const hist={0:19,1:9,2:9,3:58,4:6,5:24,6:3},scalarCost=636,allCount=128,allRequests=1003;
 return {jointUpdates:[...counts],jointPeak:[...peaks],checks,scalarCost,queriesBeforeJoint:[...counts].map(v=>v/scalarCost),strictCertificateCosts:[5,6,7].map(n=>n*scalarCost),allLocalUpdates:allRequests*scalarCost,allJointUpdates:allCount*[...counts][0],hist};
}
console.log(JSON.stringify(jointControl(),null,2));
