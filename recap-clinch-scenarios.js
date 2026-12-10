let clinchData;
async function renderClinchScenarios(season,week){
 const section=document.getElementById('clinch-scenarios'),key=`${season}-${week}`;
 section.dataset.edition=key;section.hidden=true;section.replaceChildren();
 try{
  clinchData??=fetch('./recap-clinch-scenarios.json').then(r=>{if(!r.ok)throw new Error('Unavailable');return r.json()});
  const d=(await clinchData)[key];if(!d||section.dataset.edition!==key)return;
  const add=(tag,text,parent=section)=>{const e=document.createElement(tag);e.textContent=text;parent.appendChild(e);return e};
  const h=add('h2','The Playoff Gate: One Week Left');h.id='clinch-heading';
  add('p','Entering Week 14 · Two Places · Four Contenders').className='eyebrow';
  add('p','Terrance faces DJ; Blank faces Swanson; Mike faces Craig; Rhea faces Ryan. Four teams have clinched. Henry, DJ, Ely and Craig are eliminated.').className='subtext';
  const cards=add('div','');cards.className='cards';
  for(const card of d.calculatorPaths||[]){
   const article=add('article','',cards);article.className='card';add('h3',card.name+' · '+card.goal,article);
   for(const line of card.paths)add('p',line,article);
  }
  const tool=add('p',''),toolLink=add('a','Open the Playoff Calculator',tool);toolLink.href='./playoff-calculator.html';
  add('p','If only one of Terrance or Blank loses, one place enters the seven-win tiebreak pool. If both lose, both places do. Mike and Rhea must each win to join that pool. If Terrance and Blank both avoid a loss, Mike and Rhea are out.');
  add('p','Final season Points For decide record ties, then higher Points Against if PF is exactly tied. Current PF leads can change. A tie by Terrance or Blank leaves that team ahead of a seven-win team. These are conditional paths, not probabilities.').className='subtext';
  add('p','Mike leads the four contenders in PF; Ryan leads the league. Rhea must outscore Mike by more than 59.52 this week to pass him on PF alone. That is a comparison of their team scores, not either matchup’s winning margin.').className='subtext';
  const details=add('details','');add('summary','Week 13: What Needed to Happen / What Actually Happened',details);
  add('p','Entering-Week-13 scenarios transcribed from the owner-supplied Sleeper screenshot. These are separate from the calculated Week 14 paths above.',details).className='subtext';
  for(const entry of d.entries){add('h3',entry.manager,details);add('p',`Needed: ${entry.plainLanguage}`,details);add('p',`Result: ${entry.whatHappened} ${entry.outcome}`,details);add('p',entry.banter,details)}
  const link=add('a','Sleeper’s Default Tiebreaker Rules');link.href='https://support.sleeper.com/en/articles/4238872-can-i-set-tiebreakers';link.target='_blank';link.rel='noopener';
  section.hidden=false;
 }catch{section.hidden=true}
}
