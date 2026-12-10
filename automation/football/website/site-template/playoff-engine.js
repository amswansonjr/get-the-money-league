(function(root){
'use strict';
const units=t=>2*t.wins+t.ties;
function rng(seed=73191){let x=seed>>>0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function normal(r){return Math.sqrt(-2*Math.log(Math.max(r(),1e-12)))*Math.cos(2*Math.PI*r())}
function interval(h,n){const z=1.96,p=h/n,a=1+z*z/n,c=(p+z*z/(2*n))/a,d=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/a;return[Math.max(0,c-d),Math.min(1,c+d)]}
function validate(teams,games,rules){
 if(!Array.isArray(teams)||teams.length<2||new Set(teams.map(t=>t.managerId)).size!==teams.length)throw Error('Invalid team directory');
 if(!Number.isInteger(rules.weeks)||rules.weeks<1||!Number.isInteger(rules.playoffTeams)||rules.playoffTeams<1||rules.playoffTeams>=teams.length||!Number.isInteger(rules.byes)||rules.byes<0||rules.byes>rules.playoffTeams)throw Error('Invalid season rules');
 const ids=new Set(teams.map(t=>t.managerId));
 if(teams.some(t=>!['wins','losses','ties'].every(k=>Number.isInteger(t[k])&&t[k]>=0)||!Number.isFinite(t.pointsFor)||!Number.isFinite(t.pointsAgainst)))throw Error('Invalid standings');
 const weeks=new Set();for(const t of teams)weeks.add(t.wins+t.losses+t.ties);if(weeks.size!==1)throw Error('Mixed completed weeks');
 const seen=new Set(),counts=Object.fromEntries(teams.map(t=>[t.managerId,0]));for(const g of games){if(!Number.isInteger(g.week)||g.week<1||g.week>rules.weeks||!ids.has(g.a)||!ids.has(g.b)||g.a===g.b)throw Error('Invalid schedule');for(const id of[g.a,g.b]){const key=g.week+':'+id;if(seen.has(key))throw Error('Duplicate weekly team');seen.add(key);counts[id]++}}
 const played=[...weeks][0];if(teams.some(t=>played+counts[t.managerId]!==rules.weeks))throw Error('Incomplete remaining schedule');
}
function outcomes(teams,g,a,b){const x=teams.find(t=>t.managerId===g.a),y=teams.find(t=>t.managerId===g.b);if(a>b){x.wins++;y.losses++}else if(a<b){x.losses++;y.wins++}else{x.ties++;y.ties++}x.pointsFor+=a;x.pointsAgainst+=b;y.pointsFor+=b;y.pointsAgainst+=a}
function cmp(a,b){return units(b)-units(a)||b.pointsFor-a.pointsFor||b.pointsAgainst-a.pointsAgainst||a.lot-b.lot}
function scorePair(g,means,sd,r,pick){
 if(pick&&typeof pick==='object'){if(!Number.isFinite(pick.a)||!Number.isFinite(pick.b)||pick.a<0||pick.b<0)throw Error('Invalid hypothetical score');return[Math.round(pick.a*100),Math.round(pick.b*100)]}
 for(let attempt=0;attempt<10000;attempt++){
  let a=Math.max(0,Math.round((means[g.a]+sd*normal(r))*100)),b=Math.max(0,Math.round((means[g.b]+sd*normal(r))*100));
  if(pick==='T'){const s=Math.round((a+b)/2);return[s,s]}
  if(!pick||(pick==='A'&&a>b)||(pick==='B'&&b>a))return[a,b];
 }throw Error('Selected result is too unlikely under this model');
}
function simulate(input){
 const {teams,games,rules,picks={},model='equal',trials=20000,seed=73191}=input;validate(teams,games,rules);
 if(!Number.isInteger(trials)||trials<100||trials>100000)throw Error('Invalid trial count');
 const r=rng(seed),mean=input.mean||100,sd=input.sd||25,means={};if(!(sd>0&&sd<200&&mean>0&&mean<500))throw Error('Invalid score model');
 for(const t of teams){const played=t.wins+t.losses+t.ties;means[t.managerId]=model==='form'&&played?0.5*mean+0.5*t.pointsFor/played:mean}
 const hits=Object.fromEntries(teams.map(t=>[t.managerId,{playoffs:0,bye:0,first:0,seedSum:0}]));
 for(let n=0;n<trials;n++){
  const copy=teams.map(t=>({...t,pointsFor:Math.round(t.pointsFor*100),pointsAgainst:Math.round(t.pointsAgainst*100),lot:r()}));
  for(const g of games){const[a,b]=scorePair(g,means,sd,r,picks[g.key]);outcomes(copy,g,a,b)}
  copy.sort(cmp);copy.forEach((t,i)=>{const h=hits[t.managerId];h.playoffs+=i<rules.playoffTeams;h.bye+=i<rules.byes;h.first+=i===0;h.seedSum+=i+1});
 }
 return{trials,model,seed,teams:teams.map(t=>({...t,...Object.fromEntries(['playoffs','bye','first'].map(k=>[k,hits[t.managerId][k]/trials])),playoffInterval:interval(hits[t.managerId].playoffs,trials),averageSeed:hits[t.managerId].seedSum/trials}))};
}
function guarantees(teams,games,rules,picks={}){
 validate(teams,games,rules);let copy=teams.map(t=>({...t,pointsFor:Math.round(t.pointsFor*100),pointsAgainst:Math.round(t.pointsAgainst*100)})),open=[];
 for(const g of games){const p=picks[g.key];if(p&&typeof p==='object')outcomes(copy,g,Math.round(p.a*100),Math.round(p.b*100));else if(p){outcomes(copy,g,p==='A'?1:0,p==='B'?1:0)}else open.push(g)}
 const limits=Object.fromEntries(copy.map(t=>[t.managerId,{best:Infinity,worst:0}]));
 if(open.length<=8){
  const visit=(i,list)=>{if(i===open.length){for(const t of list){const above=list.filter(x=>units(x)>units(t)).length,tied=list.filter(x=>units(x)===units(t)).length;limits[t.managerId].best=Math.min(limits[t.managerId].best,above+1);limits[t.managerId].worst=Math.max(limits[t.managerId].worst,above+tied)}return}
   for(const[a,b]of[[1,0],[0,1],[0,0]]){const c=list.map(t=>({...t}));outcomes(c,open[i],a,b);visit(i+1,c)}
  };visit(0,copy);
 }else{
  const remaining=Object.fromEntries(copy.map(t=>[t.managerId,open.filter(g=>g.a===t.managerId||g.b===t.managerId).length]));
  for(const t of copy){const others=copy.filter(x=>x.managerId!==t.managerId);limits[t.managerId]={best:1+others.filter(x=>units(x)>units(t)+2*remaining[t.managerId]).length,worst:1+others.filter(x=>units(x)+2*remaining[x.managerId]>=units(t)).length}}
 }
 // Completed/pinned scores make PF/PA known; do not leave final record ties unresolved.
 if(!open.length&&games.every(g=>picks[g.key]&&typeof picks[g.key]==='object')){
  copy.forEach(t=>t.lot=0);copy.sort(cmp);copy.forEach((t,i)=>{const eq=copy.filter(x=>units(x)===units(t)&&x.pointsFor===t.pointsFor&&x.pointsAgainst===t.pointsAgainst);limits[t.managerId]={best:i+1-eq.findIndex(x=>x.managerId===t.managerId),worst:i+eq.length-eq.findIndex(x=>x.managerId===t.managerId)}})
 }
 return{method:open.length<=8?'Schedule-aware record bounds':'Conservative record bounds',teams:teams.map(t=>{const x=limits[t.managerId];return{managerId:t.managerId,...x,playoffs:x.worst<=rules.playoffTeams?'Clinched':x.best>rules.playoffTeams?'Eliminated':'Unresolved',bye:x.worst<=rules.byes?'Clinched':x.best>rules.byes?'Unavailable':'Unresolved'}})};
}
function safeWins(teams,games,cutoff){
 const count=Object.fromEntries(teams.map(t=>[t.managerId,games.filter(g=>g.a===t.managerId||g.b===t.managerId).length]));
 return Object.fromEntries(teams.map(t=>{let target=null;for(let w=0;w<=count[t.managerId];w++){const final=units(t)+2*w,canCatch=teams.filter(x=>x.managerId!==t.managerId&&units(x)+2*count[x.managerId]>=final).length;if(canCatch<cutoff){target=w;break}}return[t.managerId,target]}));
}
function schedule(ids,weeks){const ring=[...ids],rounds=[];for(let w=0;w<weeks;w++){const pairs=[];for(let i=0;i<ring.length/2;i++)pairs.push({key:`${w+1}-${i}`,week:w+1,a:ring[i],b:ring[ring.length-1-i]});rounds.push(...pairs);ring.splice(1,0,ring.pop())}return rounds}
function startExplorer({wins=0,losses=5,teamCount=12,weeks=14,playoffTeams=6,byes=2,trialsPerRow=2000,seed=93621}){
 if(![wins,losses,teamCount,weeks,playoffTeams,byes,trialsPerRow].every(Number.isInteger)||wins<0||losses<0||wins+losses>weeks||teamCount<4||teamCount>20||teamCount%2||weeks<1||weeks>20||playoffTeams<1||playoffTeams>=teamCount||byes<0||byes>playoffTeams||trialsPerRow<100||trialsPerRow>10000)throw Error('Invalid example rules');
 const ids=Array.from({length:teamCount},(_,i)=>'T'+i),all=schedule(ids,weeks),played=wins+losses,left=weeks-played,r=rng(seed),means=Object.fromEntries(ids.map(id=>[id,100])),rows=[];
 function choose(n,k){let v=1;for(let i=1;i<=k;i++)v=v*(n-i+1)/i;return v}
 for(let more=0;more<=left;more++){
  let hits=0;for(let n=0;n<trialsPerRow;n++){
   const teams=ids.map(managerId=>({managerId,wins:0,losses:0,ties:0,pointsFor:0,pointsAgainst:0,lot:r()}));
   const futureOrder=Array.from({length:left},(_,i)=>i);for(let i=left-1;i>0;i--){const j=Math.floor(r()*(i+1));[futureOrder[i],futureOrder[j]]=[futureOrder[j],futureOrder[i]]}const winningWeeks=new Set(futureOrder.slice(0,more));
   let early=0;for(const g of all){let pick;if(g.a==='T0'||g.b==='T0'){const win=g.week<=played?early++<wins:winningWeeks.has(g.week-played-1);pick=(g.a==='T0')===win?'A':'B'}const[a,b]=scorePair(g,means,25,r,pick);outcomes(teams,g,a,b)}
   teams.sort(cmp);hits+=teams.findIndex(t=>t.managerId==='T0')<playoffTeams;
  }rows.push({additionalWins:more,finalWins:wins+more,finalLosses:losses+left-more,probability:hits/trialsPerRow,interval:interval(hits,trialsPerRow),trials:trialsPerRow,weight:choose(left,more)/2**left});
 }
 return{wins,losses,left,rows,probability:rows.reduce((s,r)=>s+r.weight*r.probability,0),trials:rows.length*trialsPerRow};
}
const api={simulate,guarantees,safeWins,startExplorer,schedule,interval,validate};root.PlayoffMath=api;if(typeof module!=='undefined')module.exports=api;
})(typeof self!=='undefined'?self:globalThis);
