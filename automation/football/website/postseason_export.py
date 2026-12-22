"""Export saved bracket results; actual game winners differ from Loser's Bracket advancers."""
import json
from pathlib import Path
from postseason_flow import build

def export(raw,site,season,completed_week=None):
    raw,site=Path(raw),Path(site);stand=json.loads((site/f'standings-{season}.json').read_text());data={p.stem:json.loads(p.read_text()) for p in raw.glob('*.json') if p.stem in ('league','winners_bracket','losers_bracket') or p.stem.startswith('week_')}
    completed=completed_week if completed_week is not None else stand.get('completedThroughWeek',stand['throughWeek']);result=build(data,stand['standings'],completed)
    h2h=json.loads((site/'h2h.json').read_text());canonical=lambda g:(g['week'],g['managerA'],g['managerB'],g['scoreA'],g['scoreB'],g['winner'],g['awardedWinner'],g['championshipFinal'],g['sackoFinal'])
    if {canonical(g) for g in h2h['games'] if g['season']==season and g['week']>14}!={canonical(g) for g in result['games']}:raise ValueError('POSTSEASON_WORKBOOK_EXPORT_MISMATCH')
    path=site/'postseason-data.json';out=json.loads(path.read_text()) if path.exists() else {'schemaVersion':1,'seasons':{}}
    out.update(latestSeason=season,sourceUpdatedAt=stand['sourceUpdatedAt'],sourceSha256=stand['sourceSha256'],liveRefresh=False)
    out['seasons'][str(season)]={'season':season,'throughRegularWeek':stand['throughWeek'],'regularSeasonWeeks':14,'playoffStartWeek':15,'roundWeeks':[15,16,17],'playoffPlaces':6,'playoffByes':2,'losersBracketByes':[11,12],'bracketStatus':result['status'],'teams':stand['standings'],'brackets':result['brackets'],'completedThroughWeek':completed,'finalPlacements':result['placements'],'warnings':result.get('warnings',[])}
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n');return out
