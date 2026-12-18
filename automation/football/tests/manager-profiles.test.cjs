const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const crypto=require('node:crypto');
const root=path.resolve(__dirname,'../../..');
const source=fs.readFileSync(path.join(root,'managers.js'),'utf8');
const build=vm.runInNewContext(source.slice(0,source.indexOf('async function loadManagers'))+'\nbuildProfiles;');
const saved=()=>JSON.parse(fs.readFileSync(path.join(root,'history.json'),'utf8'));
const current=d=>d.seasons.find(s=>s.year===2026);
test('final regular-season assignments load without adding unfinished season to career totals',()=>{
 const d=saved(),profiles=build(d);
 assert.equal(current(d).throughWeek,14);
 assert.ok(profiles.length>=12);
 for(const p of profiles){assert.equal(p.completed,p.seasons.filter(s=>s.status==='Complete').length);assert.equal(p.playoffs+p.sacko,p.completed);assert.ok(!p.titles.some(t=>t.year===2026));}
 assert.equal(profiles.find(p=>p.id==='MGR-001').seasons.find(s=>s.year===2026).postseasonBracket,'Playoffs');
});
test('early-season pending brackets remain valid and premature classifications fail',()=>{
 const d=saved(),s=current(d);s.throughWeek=13;
 for(const t of s.teams){t.games=13;t.wins=Math.min(t.wins,13);t.losses=13-t.wins-t.ties;t.postseasonBracket=null;}
 assert.doesNotThrow(()=>build(d));s.teams[0].postseasonBracket='Playoffs';assert.throws(()=>build(d),/classification/);
});
test('final regular-season bracket cannot contradict qualification rank',()=>{
 const d=saved(),t=current(d).teams.find(t=>t.regularRank===1);t.postseasonBracket='Loser’s bracket';assert.throws(()=>build(d),/conflicts/);
});
test('completed current season can enter career totals only with final placement and champion',()=>{
 const d=saved(),s=current(d);s.status='Complete';s.throughWeek=null;s.champions=[s.teams.find(t=>t.regularRank===1).manager];for(const t of s.teams)t.finalRank=t.regularRank;
 const profiles=build(d);assert.ok(profiles.find(p=>p.name===s.champions[0]).titles.some(t=>t.year===2026));s.teams[0].finalRank=null;assert.throws(()=>build(d),/placement/);
});
test('weekly preparation retains the fixed profile code and recognizes its template hash',()=>{
 const folder=path.join(root,'automation/football/website/site-template');assert.equal(fs.readFileSync(path.join(folder,'managers.js'),'utf8'),source);
 assert.equal(JSON.parse(fs.readFileSync(path.join(folder,'baseline.json'),'utf8')).sourceHashes['managers.js'],crypto.createHash('sha256').update(source).digest('hex'));
});
