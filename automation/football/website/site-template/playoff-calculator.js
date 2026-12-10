'use strict';
(()=>{
 const $=id=>document.getElementById(id),pct=p=>p===0?'<0.1%':p===1?'>99.9%':(100*p).toFixed(1)+'%',fixed=p=>p.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
 let data,worker,job=0,activeMode='league',picks={},working=false;
 function el(tag,text,parent){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(parent)parent.appendChild(e);return e}
 function option(parent,value,label){const e=el('option',label,parent);e.value=value}
 function season(){return data.seasons[$('season').value]}
 function snapshot(){return season().snapshots.find(s=>s.throughWeek===Number($('week').value))}
 function games(){return season().schedule.filter(g=>g.week>snapshot().throughWeek)}
 function mode(which){activeMode=which;job++;if(worker){worker.terminate();worker=null}working=false;$('league-progress').textContent='';$('example-progress').textContent='';$('run-league').disabled=false;$('example-form').querySelector('button').disabled=false;$('league-panel').hidden=which!=='league';$('example-panel').hidden=which!=='example';$('league-mode').setAttribute('aria-pressed',which==='league');$('example-mode').setAttribute('aria-pressed',which==='example');}
 function run(kind,input){
  if(worker)worker.terminate();worker=new Worker('./playoff-worker.js');const id=++job;working=true;
  if(kind==='example'){$('example-result').replaceChildren();$('example-rows').replaceChildren()}else $('odds').replaceChildren();
  const progress=kind==='example'?$('example-progress'):$('league-progress');progress.className='';progress.textContent='Calculating on your device…';$('run-league').disabled=true;$('example-form').querySelector('button').disabled=true;
  const fail=message=>{if(id!==job)return;working=false;progress.className='error';progress.textContent=message;$('run-league').disabled=false;$('example-form').querySelector('button').disabled=false};
  worker.onerror=()=>fail('The calculation could not finish. Try again; your saved league data has not changed.');
  worker.onmessage=({data:r})=>{if(r.id!==job)return;if(r.error){fail(r.error);return}working=false;$('run-league').disabled=false;$('example-form').querySelector('button').disabled=false;progress.textContent='';if(kind==='example')showExample(r.result);else showLeague(r.result)};
  worker.postMessage({id,kind,input});
 }
 function modelNote(){$('model-note').textContent=$('model').value==='equal'?'Equal Strength: every team has the same future scoring distribution. This is a neutral baseline, not Sleeper’s projected odds.':'Scoring Form: future scoring means blend each team’s saved scoring average 50/50 with the league average. This is a simple model, not a player-level forecast.'}
 function renderPicks(){
  $('picks').replaceChildren();const names=Object.fromEntries(season().teams.map(t=>[t.managerId,t.manager]));
  for(const g of games()){
   const row=el('div','',$('picks'));row.className='pick-row';el('h4',`Week ${g.week} · ${names[g.a]} vs. ${names[g.b]}`,row);
   const lab=el('label','Assumed Result',row),sel=el('select',undefined,lab);sel.dataset.key=g.key;option(sel,'','Simulate');option(sel,'A',names[g.a]+' Wins');option(sel,'B',names[g.b]+' Wins');option(sel,'T','Tie');
   const inputs=[];for(const side of['a','b']){const l=el('label',`${names[g[side]]} Score (Optional)`,row),inp=el('input',undefined,l);inp.type='number';inp.min='0';inp.max='1000';inp.step='0.01';inp.placeholder='Not Set';inputs.push(inp)}
   const change=()=>{job++;if(worker){worker.terminate();worker=null}working=false;$('run-league').disabled=false;$('odds').replaceChildren();$('league-progress').textContent='Picks changed. Calculate to update the outlook.';const[a,b]=inputs.map(x=>x.value);if(a!==''||b!==''){if(a===''||b===''||!inputs.every(x=>x.checkValidity())){row.dataset.invalid='true';return}picks[g.key]={a:Number(a),b:Number(b)};sel.disabled=true}else{delete row.dataset.invalid;sel.disabled=false;if(sel.value)picks[g.key]=sel.value;else delete picks[g.key]}delete row.dataset.invalid;};sel.addEventListener('change',change);for(const inp of inputs)inp.addEventListener('input',change);
  }
 }
 function refresh(){
  const s=season(),snap=snapshot();picks={};renderPicks();modelNote();$('rules').textContent=`${s.season} · ${s.rules.teamCount} Teams · ${s.rules.weeks} Regular-Season Weeks · ${s.rules.playoffTeams} Playoff Places · ${s.rules.byes} First-Round Byes · Standings Through Week ${snap.throughWeek}`;
  $('current-paths').hidden=true;$('odds').replaceChildren();calculate();loadPaths();
 }
 function calculate(){if(document.querySelector('.pick-row[data-invalid]')){$('league-progress').textContent='Enter both nonnegative team scores, or clear both, before calculating.';return}const snap=snapshot();modelNote();run('league',{teams:snap.teams,games:games(),rules:season().rules,picks,model:$('model').value,mean:snap.mean,sd:snap.sd,trials:20000,seed:202613})}
 function showLeague(result){
  const body=$('odds');body.replaceChildren();const bounds=Object.fromEntries(result.guarantees.teams.map(t=>[t.managerId,t]));
  const rows=result.teams.sort((a,b)=>b.playoffs-a.playoffs||b.bye-a.bye||a.averageSeed-b.averageSeed);
  for(const t of rows){const row=el('tr','',body);el('td',t.manager,row);el('td',`${t.wins}–${t.losses}${t.ties?'–'+t.ties:''}`,row);el('td',fixed(t.pointsFor),row);const customRow=Object.keys(picks).length>0,label=bounds[t.managerId].playoffs;const status=el('td',customRow?(label==='Clinched'?'Qualifies (What If)':label==='Eliminated'?'Out (What If)':'Unresolved'):label,row);status.className=label==='Clinched'?'status-clinched':label==='Eliminated'?'status-out':'';
   const custom=Object.keys(picks).length>0,target=result.safeWins[t.managerId];el('td',custom?'See Scenario Status':bounds[t.managerId].playoffs==='Clinched'?'Already Clinched':bounds[t.managerId].playoffs==='Eliminated'?'Eliminated':target===null?'Needs Help / Tiebreak':`${target} More Win${target===1?'':'s'} (Sufficient)`,row);
   const proven=bounds[t.managerId].playoffs,cell=el('td',proven==='Clinched'?'100%':proven==='Eliminated'?'0%':pct(t.playoffs),row);cell.title=proven==='Unresolved'?`95% simulation interval: ${(100*t.playoffInterval[0]).toFixed(1)}–${(100*t.playoffInterval[1]).toFixed(1)}%`:'Established separately by record bounds';const bar=el('span','',cell);bar.className='chance';const fill=el('span','',bar);fill.style.width=(100*t.playoffs)+'%';
   el('td',season().rules.byes?(bounds[t.managerId].bye==='Clinched'?'100%':bounds[t.managerId].bye==='Unavailable'?'0%':pct(t.bye)):'No Byes',row);
  }
  const custom=Object.keys(picks).length>0;$('odds-caption').textContent=custom?'Hypothetical Picks Applied — Saved Standings Unchanged':`Saved ${season().season} League Playoff Outlook`;
  $('bounds-note').textContent=`${result.guarantees.method}. “Unresolved” can mean record ties still need final points. The safe win target is a conservative sufficient total, not necessarily the minimum: help from other teams can clinch sooner. ${custom?'Status reflects your hypothetical picks, not official clinches.':'Status uses the saved snapshot, not the simulation frequency.'}`;
  $('uncertainty').textContent=`${result.trials.toLocaleString()} simulations · Repeatable seed · Hover a playoff estimate for its sampling interval. Model assumptions matter more than the decimal place. Percentages near 0% or 100% are not mathematical proof.`;
 }
 async function loadPaths(){
  const key=$('season').value+'-'+$('week').value;try{const r=await fetch('./recap-clinch-scenarios.json');if(!r.ok)return;const d=(await r.json())[key];if(!d?.calculatorPaths||key!==$('season').value+'-'+$('week').value)return;
   const section=$('current-paths');section.replaceChildren();el('h2',`Week ${Number($('week').value)+1}: Paths to a Place or a Bye`,section);el('p','These are sufficient paths for the saved final-week situation. Other paths, including ties and multi-team PF finishes, are handled by the calculator; this list is not exhaustive.',section).className='subtext';const grid=el('div','',section);grid.className='path-cards';
   for(const card of d.calculatorPaths){const a=el('article','',grid);a.className='path-card';el('h3',card.name+' · '+card.goal,a);for(const line of card.paths)el('p',line,a)}
   el('p','Exact PF ties proceed to higher PA. “Outscore by” compares the managers’ team scores this week, not matchup winning margins. No result is assumed final.',section).className='subtext';section.hidden=false;
  }catch{}
 }
 function example(){const input={wins:Number($('start-wins').value),losses:Number($('start-losses').value),teamCount:Number($('team-count').value),weeks:Number($('season-weeks').value),playoffTeams:Number($('playoff-places').value),byes:0,trialsPerRow:2000,seed:72731};if(input.wins+input.losses>input.weeks){$('example-progress').textContent='The starting record cannot exceed the regular-season length.';return}run('example',input)}
 function showExample(r){$('example-result').replaceChildren();el('p',`${r.wins}–${r.losses} Start · ${r.left} Games Left`,$('example-result'));el('p',pct(r.probability)+' Estimated Playoff Chance',$('example-result')).className='example-number';el('p',`Equal-strength fictional league · ${r.trials.toLocaleString()} simulated seasons across the rows. Every remaining game starts at 50/50.`,$('example-result')).className='subtext';$('example-rows').replaceChildren();for(const x of r.rows){const row=el('tr','',$('example-rows'));el('td',String(x.additionalWins),row);el('td',`${x.finalWins}–${x.finalLosses}`,row);el('td',pct(x.probability),row);el('td',`${(100*x.interval[0]).toFixed(1)}–${(100*x.interval[1]).toFixed(1)}%`,row)}}
 $('league-mode').onclick=()=>mode('league');$('example-mode').onclick=()=>mode('example');$('run-league').onclick=calculate;$('model').onchange=calculate;$('clear-picks').onclick=()=>{picks={};renderPicks();calculate()};$('week').onchange=refresh;
 $('season').onchange=()=>{fillWeeks();refresh()};function fillWeeks(){const s=season();$('week').replaceChildren();for(const snap of [...s.snapshots].sort((a,b)=>b.throughWeek-a.throughWeek))option($('week'),snap.throughWeek,snap.throughWeek?'Through Week '+snap.throughWeek:'Before Week 1')}
 $('example-form').onsubmit=e=>{e.preventDefault();example()};for(const[id,w,l]of[['start-05',0,5],['start-70',7,0]])$(id).onclick=()=>{$('start-wins').value=w;$('start-losses').value=l;example()};
 fetch('./playoff-data.json').then(r=>{if(!r.ok)throw Error('Saved inputs unavailable');return r.json()}).then(d=>{data=d;if(d.schemaVersion!==1)throw Error('Unsupported saved data');$('source').textContent=`Saved ${d.sourceUpdatedAt}. No live refresh. Picks stay on this device and reset when you reload.`;for(const y of Object.keys(d.seasons).sort().reverse())option($('season'),y,y);$('season').value=String(d.latestSeason);fillWeeks();refresh()}).catch(()=>{$('source').textContent='Saved calculator data could not be loaded. Current standings and recaps remain available.';$('source').className='error';$('run-league').disabled=true});
})();
