"""Saved postseason export. Public roster IDs only; no projections or live requests."""
import json
from pathlib import Path
def export(raw,site,season,completed_week=None):
    raw,site=Path(raw),Path(site);stand=json.loads((site/f'standings-{season}.json').read_text());league=json.loads((raw/'league.json').read_text());settings=league['settings'];start=settings['playoff_week_start'];regular=start-1
    if settings['playoff_teams']!=6 or settings['num_teams']!=12 or settings.get('playoff_round_type',0)!=0:raise ValueError('Postseason format needs annual review')
    through=min(stand['throughWeek'],regular);completed=completed_week if completed_week is not None else through
    teams=stand['standings'];directory={t['rosterId']:t for t in teams};brackets={'championship':[],'losers':[]};status='PENDING_REGULAR_SEASON_FINAL'
    if through==regular:
        for kind,name in [('championship','winners_bracket'),('losers','losers_bracket')]:
            path=raw/(name+'.json')
            if not path.exists():raise ValueError('Saved official brackets missing')
            rows=json.loads(path.read_text());ids={r['m'] for r in rows}
            if len(rows)!=7 or len(ids)!=7:raise ValueError('Expected complete six-team bracket')
            expected={t['rosterId'] for t in teams if (t['rank']<=6)==(kind=='championship')}
            seen={r[k] for r in rows for k in ('t1','t2') if isinstance(r.get(k),int)}
            if seen!=expected:raise ValueError('Bracket membership does not match final regular-season ranks')
            bye_rosters={r[k] for r in rows if r['r']==2 for k in ('t1','t2') if isinstance(r.get(k),int)}
            first_rosters={r[k] for r in rows if r['r']==1 for k in ('t1','t2') if isinstance(r.get(k),int)}
            expected_byes={t['rosterId'] for t in teams if t['rank'] in ([1,2] if kind=='championship' else [11,12])}
            if bye_rosters-first_rosters!=expected_byes:raise ValueError('Bracket bye assignments need review')
            for r in rows:
                round_no=r['r'];week=start+round_no-1
                if round_no not in (1,2,3):raise ValueError('Unexpected round')
                scores={x['roster_id']:x.get('custom_points') if x.get('custom_points') is not None else x['points'] for x in json.loads((raw/f'week_{week}.json').read_text())} if week<=completed else {}
                participants=[r.get('t1'),r.get('t2')];slots=[]
                for side in ('t1','t2'):
                    source=r.get(side+'_from') or (r.get(side) if isinstance(r.get(side),dict) else {})
                    slots.append('Advancing Team From Match '+str(next(iter(source.values()))) if source else 'To Be Determined')
                label=('Championship' if kind=='championship' else 'Sacko Final') if round_no==3 and r.get('p')==1 else ('Placement Match' if r.get('p') else 'Match '+str(r['m']))
                item={'id':r['m'],'round':round_no,'label':label,'teams':[v if isinstance(v,int) else None for v in participants],'slots':slots,'scores':[scores.get(v) if isinstance(v,int) else None for v in participants],'winner':r.get('w') if week<=completed else None,'loser':r.get('l') if week<=completed else None}
                if item['winner'] is not None and item['winner'] not in participants:raise ValueError('Bracket result identity mismatch')
                brackets[kind].append(item)
        status='OFFICIAL_SAVED_BRACKET'
    path=site/'postseason-data.json';data=json.loads(path.read_text()) if path.exists() else {'schemaVersion':1,'seasons':{}}
    data.update(latestSeason=season,sourceUpdatedAt=stand['sourceUpdatedAt'],liveRefresh=False)
    data['seasons'][str(season)]={'season':season,'throughRegularWeek':through,'regularSeasonWeeks':regular,'playoffStartWeek':start,'roundWeeks':[start,start+1,start+2],'playoffPlaces':6,'playoffByes':2,'losersBracketByes':[11,12],'bracketStatus':status,'teams':teams,'brackets':brackets,'completedThroughWeek':completed}
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n');return data
