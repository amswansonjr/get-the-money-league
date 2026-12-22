"""Validate saved six-team championship / loser-advances brackets and factual game results."""
import math
from collections import Counter

def cents(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:raise ValueError('INVALID_POSTSEASON_SCORE')
    return round(value*100)
def _build(data,teams,completed):
    settings=data['league']['settings'];start=settings['playoff_week_start'];regular=start-1
    if settings['playoff_teams']!=6 or settings['num_teams']!=12 or settings.get('playoff_round_type',0)!=0 or regular!=14:raise ValueError('POSTSEASON_FORMAT_REVIEW_REQUIRED')
    directory={t['rosterId']:t for t in teams};ordered=sorted(teams,key=lambda t:t['rank'])
    if len(directory)!=12 or sorted(t['rank'] for t in teams)!=list(range(1,13)):raise ValueError('FINAL_SEED_COVERAGE')
    result={'regularThroughWeek':min(completed,regular),'completedThroughWeek':min(completed,17),'games':[],'brackets':{'championship':[],'losers':[]},'placements':{},'byes':{},'status':'PENDING_REGULAR_SEASON_FINAL','warnings':[]}
    if completed<regular:return result
    for kind,key in [('championship','winners_bracket'),('losers','losers_bracket')]:
        rows=data.get(key);expected={t['rosterId'] for t in ordered[:6] if kind=='championship'} if kind=='championship' else {t['rosterId'] for t in ordered[6:]}
        if not isinstance(rows,list) or len(rows)!=7 or {r['m'] for r in rows}!=set(range(1,8)) or Counter(r['r'] for r in rows)!={1:2,2:3,3:2}:raise ValueError('BRACKET_MATCH_COVERAGE')
        by_id={r['m']:r for r in rows};participants={r['m']:[r.get('t1'),r.get('t2')] for r in rows}
        known={v for pair in participants.values() for v in pair if isinstance(v,int)}
        if known!=expected:raise ValueError('BRACKET_MEMBERSHIP_MISMATCH')
        first={v for r in rows if r['r']==1 for v in participants[r['m']] if isinstance(v,int)}
        byes=expected-first;expected_byes={t['rosterId'] for t in ordered[:2] if kind=='championship'} if kind=='championship' else {t['rosterId'] for t in ordered[-2:]}
        if byes!=expected_byes:raise ValueError('BRACKET_BYE_MISMATCH')
        result['byes'][kind]=sorted(byes)
        for r in sorted(rows,key=lambda r:(r['r'],r['m'])):
            week=start+r['r']-1;pair=participants[r['m']];resolved=[];slots=[]
            for side,value in zip(('t1','t2'),pair):
                ref=r.get(side+'_from') or (value if isinstance(value,dict) else None)
                if ref:
                    if len(ref)!=1 or next(iter(ref)) not in ('w','l') or next(iter(ref.values())) not in by_id:raise ValueError('INVALID_BRACKET_REFERENCE')
                    which,source=next(iter(ref.items()));prior=by_id[source]
                    if prior['r']>=r['r']:raise ValueError('CYCLIC_BRACKET_REFERENCE')
                    known_result=prior.get(which)
                    if week<=completed and known_result is not None and isinstance(value,int) and value!=known_result:raise ValueError('BRACKET_ADVANCEMENT_MISMATCH')
                    slots.append(('Winner' if (which=='w') == (kind=='championship') else 'Loser')+' of Match '+str(source))
                else:slots.append('To Be Determined')
                if r['r']>1 and week-1>completed and value not in (byes if r['r']==2 else set()):value=None
                resolved.append(value if isinstance(value,int) else None)
            row={'id':r['m'],'round':r['r'],'week':week,'placement':r.get('p'),'teams':resolved,'slots':slots,'scores':[None,None],'winner':None,'loser':None,'advancingTeam':None,'otherTeam':None,'awardedWinner':False,'kind':kind}
            row['label']=('Championship' if kind=='championship' else 'Sacko Final') if r.get('p')==1 else ((f"{r['p']}–{r['p']+1} Place" if kind=='championship' else f"{12-r['p']}–{13-r['p']} Place") if r.get('p') else 'Match '+str(r['m']))
            if week<=completed:
                a,b=resolved
                if a is None or b is None or a==b:raise ValueError('COMPLETED_BRACKET_PARTICIPANTS_MISSING')
                records=data.get('week_'+str(week),[]);index={x['roster_id']:x for x in records}
                if len(index)!=len(records) or a not in index or b not in index:raise ValueError('POSTSEASON_ROSTER_COVERAGE')
                if index[a].get('matchup_id') is None or index[a].get('matchup_id')!=index[b].get('matchup_id'):raise ValueError('BRACKET_SCORE_PAIRING_MISMATCH')
                pa,pb=[cents(index[v].get('custom_points') if index[v].get('custom_points') is not None else index[v].get('points')) for v in (a,b)]
                advancing,other=r.get('w'),r.get('l')
                calculated=advancing is None and other is None and pa!=pb
                if calculated:
                    score_winner,score_loser=(a,b) if pa>pb else (b,a)
                    advancing,other=(score_winner,score_loser) if kind=='championship' else (score_loser,score_winner)
                    result['warnings'].append(f'Week {week}, {kind} Match {r["m"]}: result calculated from final scores; Sleeper bracket confirmation pending. Future opponents remain unassigned.')
                if {advancing,other}!={a,b}:raise ValueError('BRACKET_RESULT_PENDING')
                winner,loser=(advancing,other) if kind=='championship' else (other,advancing)
                if pa!=pb and winner!=(a if pa>pb else b):raise ValueError('BRACKET_RESULT_SCORE_MISMATCH')
                row.update(scores=[pa/100,pb/100],winner=winner,loser=loser,advancingTeam=advancing,otherTeam=other,awardedWinner=pa==pb)
                result['games'].append({'season':int(data['league']['season']),'week':week,'phase':'Championship playoffs' if kind=='championship' else 'Loser’s bracket','managerA':directory[a]['managerId'],'managerB':directory[b]['managerId'],'scoreA':pa/100,'scoreB':pb/100,'winner':directory[winner]['managerId'],'awardedWinner':pa==pb,'championshipFinal':kind=='championship' and r.get('p')==1,'sackoFinal':kind=='losers' and r.get('p')==1,'source':'Sleeper final scores; bracket confirmation pending' if calculated else 'Sleeper saved bracket and scores','bracketMatchId':r['m'],'bracket':kind,'rosterA':a,'rosterB':b})
                if r.get('p'):
                    place=r['p'] if kind=='championship' else 13-r['p']
                    result['placements'][advancing]=place;result['placements'][other]=place+1 if kind=='championship' else place-1
            result['brackets'][kind].append(row)
        # Validate progression as sets: supports reseeding without inventing fixed semifinal pairings.
        for rnd in (2,3):
            if start+rnd-1>completed:continue
            previous=[r for r in rows if r['r']==rnd-1 and not r.get('p')]
            main=[r for r in rows if r['r']==rnd and (not r.get('p') or r.get('p')==1)]
            expected_main={r['w'] for r in previous}|(byes if rnd==2 else set())
            actual={v for r in main for v in participants[r['m']]}
            if actual!=expected_main:raise ValueError('BRACKET_ADVANCEMENT_MISMATCH')
            consolation=[r for r in rows if r['r']==rnd and r.get('p') in (3,5)]
            if {v for r in consolation for v in participants[r['m']]}!={r['l'] for r in previous}:raise ValueError('PLACEMENT_ADVANCEMENT_MISMATCH')
    games_by_week=Counter(g['week'] for g in result['games'])
    for week,count in ((15,4),(16,6),(17,4)):
        if week<=completed and games_by_week[week]!=count:raise ValueError('POSTSEASON_GAME_COVERAGE')
    for week in games_by_week:
        ids=[g[k] for g in result['games'] if g['week']==week for k in ('rosterA','rosterB')]
        if len(set(ids))!=len(ids):raise ValueError('DUPLICATE_POSTSEASON_PARTICIPANT')
    if completed>=17 and sorted(result['placements'].values())!=list(range(1,13)):raise ValueError('FINAL_PLACEMENT_COVERAGE')
    result['status']='COMPLETE' if completed>=17 else 'OFFICIAL_SAVED_BRACKET'
    return result

def build(data,teams,completed):
    try:return _build(data,teams,completed)
    except ValueError as error:
        pending={'BRACKET_MATCH_COVERAGE','BRACKET_MEMBERSHIP_MISMATCH','BRACKET_BYE_MISMATCH','INVALID_BRACKET_REFERENCE','CYCLIC_BRACKET_REFERENCE'}
        if completed!=14 or str(error) not in pending:raise
        # Final regular-season reporting may be ready before Sleeper has rebuilt its brackets.
        return {'regularThroughWeek':14,'completedThroughWeek':14,'games':[],'brackets':{'championship':[],'losers':[]},'placements':{},'byes':{'championship':[t['rosterId'] for t in teams if t['rank']<=2],'losers':[t['rosterId'] for t in teams if t['rank']>=11]},'status':'AWAITING_BRACKET_CONFIRMATION','warning':str(error)}

def apply(b,data,completed):
    """Extend the established workbook updater; preserve all existing sheet/package features."""
    import copy,re
    from refresh_league import data_rows,colname,q
    year=int(data['league']['season']);regular=min(completed,14);n='Season History Data';season_rows=[r for r in data_rows(b,n) if b.values.get((n,'A'+str(r)))==year]
    # Higher PA is Sleeper's next tiebreaker after record and PF. Exact unresolved ties remain a review error.
    for r in season_rows:
        a='M'+str(r);old=b.formulas[n,a]
        if '"\u003e"&I'+str(r) not in old:b.set(n,a,None,old+f'+COUNTIFS($A$2:$A$201,A{r},$R$2:$R$201,R{r},$H$2:$H$201,H{r},$I$2:$I$201,">"&I{r})')
    e=b.engine();teams=[{'rosterId':int(b.values[n,'B'+str(r)]),'managerId':b.values[n,'C'+str(r)],'manager':b.values[n,'D'+str(r)],'rank':int(e.cell(n,'M'+str(r)))} for r in season_rows];directory={t['rosterId']:t for t in teams}
    result=build(data,teams,completed)
    played={(g['week'],rid):(g,rid==g['rosterA']) for g in result['games'] for rid in (g['rosterA'],g['rosterB'])}
    for rr in data_rows(b,'PQ 2026 Matchups'):
        week=b.values.get(('PQ 2026 Matchups','B'+str(rr)));rid=b.values.get(('PQ 2026 Matchups','C'+str(rr)))
        if week and week>14:
            game=played.get((week,rid));state='Complete' if game else 'Bye' if completed>=15 and week==15 and rid in set().union(*map(set,result['byes'].values())) else 'No Matchup' if week<=completed else 'Incomplete'
            for sheet in ('PQ 2026 Matchups','2026 Live Source'):b.set(sheet,'G'+str(rr),state)
            if game:
                g,is_a=game;mid=directory[rid]['managerId'];b.set('PQ 2026 Matchups','J'+str(rr),int(g['winner']==mid));b.set('PQ 2026 Matchups','K'+str(rr),int(g['winner']!=mid))
    # Weekly Scores keeps only participants in actual played games; bye/ghost scores are excluded.
    rr=max(data_rows(b,'Weekly Scores'))+1
    for g in result['games']:
        for rid,score in ((g['rosterA'],g['scoreA']),(g['rosterB'],g['scoreB'])):
            t=directory[rid];source=next(x for x in data['week_'+str(g['week'])] if x['roster_id']==rid)
            vals=[year,g['week'],rid,t['managerId'],t['manager'],g['bracketMatchId'],score,len([v for v in source.get('starters',[]) if v!='0']),sum(source.get('players_points',{}).values()) if source.get('players_points') else None,'Played']
            for c,v in enumerate(vals,1):b.set('Weekly Scores',colname(c)+str(rr),v)
            rr+=1
    # Replace the existing 2026 bracket rows only; all older bracket evidence is retained.
    sheet='Playoff Brackets';existing=[r for r in data_rows(b,sheet) if b.values.get((sheet,'A'+str(r)))==year]
    bracket_start=min(existing) if existing else max(data_rows(b,sheet))+1
    for r in existing:
        for c in range(1,10):b.set(sheet,colname(c)+str(r),None)
    b.set(sheet,'G1','Bracket Advancer');b.set(sheet,'H1','Other Team')
    for i,row in enumerate(r for kind in ('championship','losers') for r in result['brackets'][kind]):
        vals=[year,'Championship Bracket' if row['kind']=='championship' else 'Loser’s Bracket',row['round'],row['id'],*[directory.get(v,{}).get('manager') for v in row['teams']],directory.get(row['advancingTeam'],{}).get('manager'),directory.get(row['otherTeam'],{}).get('manager'),row['placement']]
        for c,v in enumerate(vals,1):b.set(sheet,colname(c)+str(bracket_start+i),v)
    # Six existing live-table slots per week are capacity, not six games. Byes remain unplayed.
    base=min(int(a[1:]) for a in b.cells['Matchups'] if re.fullmatch(r'A\d+',a) and (b.values.get(('Matchups',a))==year or "'Live 2026 Games'!$K2" in b.formulas.get(('Matchups',a),'')))
    for week in (15,16,17,18):
        games=[g for g in result['games'] if g['week']==week]
        for slot in range(6):
            live_row=2+(week-1)*6+slot;match_row=base+(week-1)*6+slot;g=games[slot] if slot<len(games) else None
            if g:
                a,z=directory[g['rosterA']],directory[g['rosterB']];winner=next(t['manager'] for t in teams if t['managerId']==g['winner'])
                live=[year,week,slot+1,g['rosterA'],g['rosterB'],a['manager'],z['manager'],g['scoreA'],g['scoreB'],winner,'Complete']
                match=[year,week,g['phase'],slot+1,a['manager'],g['scoreA'],z['manager'],g['scoreB'],winner,abs(round(g['scoreA']-g['scoreB'],2)),g['managerA'],g['managerB'],int(g['championshipFinal']),int(g['sackoFinal']),g['source'],int(g['awardedWinner'])]
            else:live=[year,week,slot+1,None,None,None,None,None,None,None,'Incomplete'];match=[None]*16
            for c,v in enumerate(live,1):b.set('Live 2026 Games',colname(c)+str(live_row),v)
            for c,v in enumerate(match,1):b.set('Matchups',colname(c)+str(match_row),v)
    # Legacy phase labels are retained as historical source text. Extend affected aggregates to the new public label.
    for (sheet,a),formula in list(b.formulas.items()):
        if '"Sacko tournament"' in formula and '"Loser’s bracket"' not in formula:
            if sheet=='H2H Detail':b.set(sheet,a,None,'('+formula+')+('+formula.replace('"Sacko tournament"','"Loser’s bracket"')+')')
    for r in season_rows:
        rid=int(b.values[n,'B'+str(r)])
        b.set(n,'S'+str(r),int(directory[rid]['rank']<=6) if completed>=14 else None)
        if result['status']=='COMPLETE':b.set(n,'N'+str(r),result['placements'][rid]);b.set(n,'L'+str(r),'Complete');b.set(n,'T'+str(r),1)
        else:b.set(n,'N'+str(r),'TBD');b.set(n,'L'+str(r),'In progress')
    if result['status']=='COMPLETE':
        sheet='Finals & Titles';rows=data_rows(b,sheet);r=next((r for r in rows if b.values.get((sheet,'A'+str(r)))==year),max(rows)+1)
        names={t['managerId']:t['manager'] for t in teams}
        champ=next(g for g in result['games'] if g['championshipFinal']);sacko=next(g for g in result['games'] if g['sackoFinal'])
        def pair(g,loser=False):
            winner=g['winner'];other=g['managerB'] if winner==g['managerA'] else g['managerA'];first,second=(other,winner) if loser else (winner,other);scores={g['managerA']:g['scoreA'],g['managerB']:g['scoreB']};return [names[first],names[second],scores[first],scores[second]]
        c=pair(champ);s=pair(sacko,True)
        vals=[year,*c,17,'Saved bracket and matchup scores',abs(round(c[2]-c[3],2)),None,year,*s,abs(round(s[2]-s[3],2)),'Outright',None]
        import xml.etree.ElementTree as ET
        styles=ET.fromstring(b.files['xl/styles.xml']);fonts=styles.find(q('fonts'));xfs=styles.find(q('cellXfs'));font_map={};style_map={}
        original_fonts=len(fonts);original_xfs=len(xfs)
        for col,v in enumerate(vals,1):
            a=colname(col)+str(r);cell=b.ensure(sheet,a);seed=b.cells[sheet].get(colname(col)+'2');
            if seed is not None and seed.get('s'):
                old_style=int(seed.get('s'))
                if old_style not in style_map:
                    xf=copy.deepcopy(xfs[old_style]);font_id=int(xf.get('fontId','0'))
                    if font_id not in font_map:
                        font=copy.deepcopy(fonts[font_id]);color=font.find(q('color'))
                        if color is None:color=ET.SubElement(font,q('color'))
                        color.attrib.clear();color.set('rgb','FF111111');raw_font=ET.tostring(font)
                        found=next((i for i,node in enumerate(fonts) if ET.tostring(node)==raw_font),None)
                        if found is None:found=len(fonts);fonts.append(font)
                        font_map[font_id]=found
                    xf.set('fontId',str(font_map[font_id]));xf.set('applyFont','1');raw_style=ET.tostring(xf);found=next((i for i,node in enumerate(xfs) if ET.tostring(node)==raw_style),None)
                    if found is None:found=len(xfs);xfs.append(xf)
                    style_map[old_style]=found
                cell.set('s',str(style_map[old_style]))
            b.set(sheet,a,v)
        raw=b.files['xl/styles.xml'].decode('utf-8')
        for tag,nodes,old_count in [('fonts',fonts,original_fonts),('cellXfs',xfs,original_xfs)]:
            if len(nodes)>old_count:
                pattern=r'(<(?:\w+:)?'+tag+r'\b[^>]*count=")\d+("[^>]*>)(.*?)(</(?:\w+:)?'+tag+r'>)'
                raw,count=re.subn(pattern,lambda m:m[1]+str(len(nodes))+m[2]+m[3]+''.join(ET.tostring(n,encoding='unicode') for n in list(nodes)[old_count:])+m[4],raw,count=1,flags=re.S)
                if count!=1:raise ValueError('Workbook style extension needs review')
        b.files['xl/styles.xml']=raw.encode('utf-8')
        # Existing career/title aggregates used a fixed source end row; extend only that source's bounds.
        for (sheet,a),f in list(b.formulas.items()):
            if "'Finals & Titles'!" in f:
                updated=re.sub(r"('Finals & Titles'!\$[A-Z]+\$\d+:\$[A-Z]+\$)(\d+)",lambda m:m[1]+str(max(int(m[2]),r)),f)
                if updated!=f:b.set(sheet,a,None,updated)
    return result
