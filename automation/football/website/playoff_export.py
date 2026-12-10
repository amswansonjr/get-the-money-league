"""Export public, saved playoff inputs. Never writes the workbook or contacts a service."""
import json,math,statistics,argparse,subprocess
from pathlib import Path
def preserve_published(repo,site,commit):
    """Use the exact fetched revision, even when the checkout still points at an older release."""
    for name in ('playoff-data.json','recap-clinch-scenarios.json'):
        result=subprocess.run(['git','-C',str(repo),'show',commit+':'+name],capture_output=True)
        if result.returncode:raise ValueError('Published playoff history could not be read: '+name)
        json.loads(result.stdout)  # Reject corrupt history before writing a review candidate.
        (site/name).write_bytes(result.stdout)
def export(collected,site,season=None):
    league=json.loads((collected/'league.json').read_text());season=season or int(league['season']);settings=league['settings']
    if settings.get('divisions',0) or settings.get('league_average_match',0) or settings.get('best_ball',0):raise ValueError('Calculator needs reviewed rules for this league format')
    start=settings['playoff_week_start'];weeks=start-1;slots=settings['playoff_teams']
    if slots not in (4,6,8):raise ValueError('Review bye rules for this playoff size')
    rules={'weeks':weeks,'playoffTeams':slots,'byes':2 if slots==6 else 0,'teamCount':settings['num_teams'],'tiebreakers':['record','higherPF','higherPA','randomIfStillTied']}
    recaps=json.loads((site/'recaps.json').read_text());stand=json.loads((site/f'standings-{season}.json').read_text());directory={t['rosterId']:t for t in stand['standings']}
    schedule=[]
    for week in range(1,weeks+1):
        rows=json.loads((collected/f'week_{week}.json').read_text());matches={}
        for row in rows:matches.setdefault(row['matchup_id'],[]).append(row)
        if any(len(rows)!=2 for rows in matches.values()):raise ValueError('Incomplete schedule pairings')
        for key,rows in sorted(matches.items()):schedule.append({'key':f'{week}-{key}','week':week,'a':directory[rows[0]['roster_id']]['managerId'],'b':directory[rows[1]['roster_id']]['managerId']})
    snapshots=[{'throughWeek':0,'teams':[{**t,'rank':i+1,'wins':0,'losses':0,'ties':0,'pointsFor':0,'pointsAgainst':0} for i,t in enumerate(stand['standings'])]}]
    snapshots.extend({'throughWeek':r['week'],'teams':r['standings']} for r in recaps['recaps'] if r['season']==season and r['week']<=weeks)
    scores=[v for r in recaps['recaps'] if r['season']==season for g in r['games'] for v in (g['scoreA'],g['scoreB'])]
    mean=statistics.mean(scores) if scores else 100;sd=statistics.stdev(scores) if len(scores)>1 else 25
    # Calibrate only from information available at the selected snapshot, not later results.
    for snapshot in snapshots:
        past=[v for r in recaps['recaps'] if r['season']==season and r['week']<=snapshot['throughWeek'] for g in r['games'] for v in (g['scoreA'],g['scoreB'])]
        snapshot['mean']=round(statistics.mean(past),4) if past else 100
        snapshot['sd']=round(max(10,statistics.stdev(past)),4) if len(past)>1 else 25
    out=site/'playoff-data.json';data=json.loads(out.read_text()) if out.exists() else {'schemaVersion':1,'seasons':{}}
    data['latestSeason']=season;data['sourceUpdatedAt']=stand['sourceUpdatedAt'];data['liveRefresh']=False
    data['seasons'][str(season)]={'season':season,'rules':rules,'throughWeek':stand['throughWeek'],'sourceSha256':stand['sourceSha256'],'schedule':schedule,'snapshots':snapshots,'teams':[{'managerId':t['managerId'],'manager':t['manager']} for t in stand['standings']]}
    out.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n');return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--collected',type=Path,required=True);p.add_argument('--site',type=Path,required=True);a=p.parse_args();export(a.collected,a.site)
