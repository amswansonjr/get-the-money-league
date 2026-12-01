// Display-only helpers. Category ranks never change official standings or tiebreakers.
function categoryRank(teams,team,key){
  const score=Math.round(team[key]*100);
  return 1+teams.filter(other=>key==='pointsAgainst'?Math.round(other[key]*100)<score:Math.round(other[key]*100)>score).length;
}
function rankedPoints(teams,team,key){return `${team[key].toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})} (${categoryRank(teams,team,key)})`;}
function movementBadge(delta){const badge=document.createElement('span');badge.className=delta>0?'movement-up':delta<0?'movement-down':'movement-flat';badge.textContent=delta>0?`↑ ${delta}`:delta<0?`↓ ${-delta}`:'—';return badge;}
function leagueTitleCase(text){
  const minor=new Set(['a','an','and','as','at','but','by','for','from','in','into','nor','of','on','or','per','the','to','via','vs','with']);
  const acronyms=new Set(['PF','PA','ID','NFL','ESPN','H2H','QB','RB','WR','TE','DEF','FAAB','API','JSON','TD','W','L','T','W–L–T','GET']);
  const words=[...text.matchAll(/[A-Za-zÀ-ÿ]+(?:[’'][A-Za-z]+)*/g)];let index=0;
  return text.replace(/[A-Za-zÀ-ÿ]+(?:[’'][A-Za-z]+)*/g,(word,offset)=>{const i=index++,low=word.toLowerCase();if(acronyms.has(word))return word;if(word==='i')return 'I';return i!==0&&i!==words.length-1&&!/[:|·—]\s*$/.test(text.slice(0,offset))&&minor.has(low)?low:word.charAt(0).toUpperCase()+word.slice(1).toLowerCase();});
}
function titleCaseCategoryHeaders(){
  const selectors='h1,h2,h3,th,label,summary,caption,button,.league-nav a';
  const dynamicNames=new Set(['headline','manager-name','score-a-heading','score-b-heading','name-a','name-b']);
  document.querySelectorAll(selectors).forEach(element=>{
    if(element.closest('#weekly-banter')||element.closest('.banter article')||element.hasAttribute('data-headline')||dynamicNames.has(element.id)||element.textContent.includes('GET THE $$$$'))return;
    // Names and dynamic matchup captions are not category headers.
    if(element.closest('#matrix-head')||element.closest('#matrix-body')||element.tagName==='TH'&&element.scope==='row')return;
    for(const node of element.childNodes)if(node.nodeType===Node.TEXT_NODE)node.textContent=leagueTitleCase(node.textContent).replace(/\bPoints for\b/g,'Points For').replace(/\bManager a ID\b/g,'Manager A ID');
  });
}
document.addEventListener('DOMContentLoaded',()=>{
  titleCaseCategoryHeaders();
  // Async renderers can populate category headings after the initial page load.
  const observer=new MutationObserver(records=>{
    const meaningful=records.some(record=>record.type==='childList'&&record.addedNodes.length);
    if(meaningful){observer.disconnect();titleCaseCategoryHeaders();observer.observe(document.body,{childList:true,subtree:true});}
  });
  observer.observe(document.body,{childList:true,subtree:true});
});

// Conservative record-based guarantees: treat every unresolved record tie
// against the team, so unknown future Points For cannot create a false clinch.
function postseasonStatus(teams,team,throughWeek){
  if(!Number.isInteger(throughWeek)||throughWeek<1||throughWeek>14||teams.length!==12||teams.some(t=>!['wins','losses','ties'].every(k=>Number.isInteger(t[k])&&t[k]>=0)||t.wins+t.losses+t.ties!==throughWeek))return [];
  const remaining=14-throughWeek,units=t=>2*t.wins+t.ties,others=teams.filter(t=>t.managerId!==team.managerId);
  const canCatch=others.filter(t=>units(t)+2*remaining>=units(team)).length;
  const certainlyAbove=others.filter(t=>units(t)>units(team)+2*remaining).length;
  const final=remaining===0&&Number.isInteger(team.rank),rank=team.rank;
  const flags=[];
  if(final?rank<=6:canCatch<6)flags.push('playoffs');
  if(final?rank<=2:canCatch<2)flags.push('bye');
  if(final?rank===1:canCatch===0)flags.push('first');
  if(final?rank>=11:certainlyAbove>=10)flags.push('loser-bye');
  if(final?rank>6:certainlyAbove>=6)flags.push('eliminated');
  return flags;
}
const postseasonLabels={playoffs:['P','Clinched Playoffs'],bye:['B','Clinched Playoff Bye'],first:['1','Clinched No. 1 Seed'],'loser-bye':['LB',"Clinched Loser's Bracket Bye"],eliminated:['OUT',"Eliminated From Winners' Bracket"]};
function appendPostseasonBadges(cell,teams,team,week){
  for(const key of postseasonStatus(teams,team,week)){const badge=document.createElement('span');badge.className='postseason-badge postseason-'+key;badge.textContent=postseasonLabels[key][0];badge.title=postseasonLabels[key][1];badge.setAttribute('aria-label',postseasonLabels[key][1]);cell.appendChild(document.createTextNode(' '));cell.appendChild(badge)}
}
function showPostseasonLegend(after,id){
  if(document.getElementById(id))return;
  const legend=document.createElement('p');legend.id=id;legend.className='subtext postseason-legend';
  for(const [key,[short,label]] of Object.entries(postseasonLabels)){const span=document.createElement('span'),badge=document.createElement('span');badge.className='postseason-badge postseason-'+key;badge.textContent=short;span.appendChild(badge);span.appendChild(document.createTextNode(' '+label+'  '));legend.appendChild(span)}
  legend.appendChild(document.createTextNode('Indicators reflect secured positions from this saved week; unmarked teams are not declared eliminated.'));
  after.insertAdjacentElement('afterend',legend);
}
