const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.resolve(__dirname,'../../..');
const source=fs.readFileSync(path.join(root,'postseason.js'),'utf8');
const status=vm.runInNewContext(source.slice(0,source.indexOf('(async()'))+'\npostseasonTeamStatus;');
const season=JSON.parse(fs.readFileSync(path.join(root,'postseason-data.json'),'utf8')).seasons['2026'];
test('saved official final seeds identify both kinds of byes independently of calculator availability',()=>{
 for(const t of season.teams){
  const s=status(season,t);
  assert.equal(s.text.includes('Clinched Playoff Bye'),t.rank<=2);
  assert.equal(s.text.includes('Clinched Loser’s Bracket Bye'),t.rank>=11);
  if(t.rank>=11)assert.equal(s.className,'purple');
 }
});
test('unfinished regular-season ranks do not award speculative Loser bracket byes',()=>{
 const s={...season,throughRegularWeek:13};for(const t of s.teams)assert.equal(status(s,t).text,'In the Hunt');
});
test('championship and Sacko placement paths distinguish winners from losers',()=>{
 for(const [kind,b] of Object.entries(season.brackets)){
  const final=b.find(x=>x.round===3&&x.placement===1),placement=b.find(x=>x.round===3&&x.placement===3);
  assert.ok(final.slots.every(x=>x.startsWith(kind==='championship'?'Winner of':'Loser of')));
  assert.ok(placement.slots.every(x=>x.startsWith(kind==='championship'?'Loser of':'Winner of')));
 }
});
test('current-week page includes shared navigation now and in future exports',()=>{
 for(const file of ['in-progress.html','automation/football/website/weekly_prepare.py']){
  const text=fs.readFileSync(path.join(root,file),'utf8');assert.ok(text.includes('src="./navigation.js"'));assert.ok(text.includes('href="./navigation.css"'));
 }
});
