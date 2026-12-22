import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
# Works in the staged test layout and in the repository automation/football/tests layout.
sys.path.insert(0,str(ROOT.parent/'src' if (ROOT.parent/'src').exists() else ROOT.parent/'workbook'))
from postseason_flow import build
from refresh_league import completed_week
class BracketFlowTests(unittest.TestCase):
 def fixture(self,year=2026):return json.loads((ROOT/f'fixtures/postseason-{year}.json').read_text())
 def test_actual_historical_toilet_bowl_w_is_the_score_loser(self):
  d=self.fixture(2025);r=build(d,d['teams'],17);self.assertEqual(len(r['games']),14);self.assertEqual(r['placements'][12],12);final=next(g for g in r['games'] if g['sackoFinal']);self.assertEqual(final['winner'],'MGR-013');self.assertGreater(max(final['scoreA'],final['scoreB']),min(final['scoreA'],final['scoreB']))
 def test_round_coverage_byes_and_final_placements(self):
  d=self.fixture();r=build(d,d['teams'],17);self.assertEqual([sum(g['week']==w for g in r['games']) for w in (15,16,17)],[4,6,4]);self.assertEqual(sorted(r['placements'].values()),list(range(1,13)));self.assertTrue(all(max(g['scoreA'],g['scoreB'])<1000 for g in r['games']));self.assertEqual(len([g for g in r['games'] if g['championshipFinal']]),1);self.assertEqual(len([g for g in r['games'] if g['sackoFinal']]),1)
 def test_partial_round_never_becomes_completed_or_exposes_future_winners(self):
  d=self.fixture();r=build(d,d['teams'],14);self.assertFalse(r['games']);self.assertTrue(all(g['winner'] is None for gs in r['brackets'].values() for g in gs));self.assertTrue(all(g['teams']==[None,None] for gs in r['brackets'].values() for g in gs if g['round']==3));self.assertEqual(len(build(d,d['teams'],15)['games']),4)
 def test_tied_score_needs_explicit_bracket_decision(self):
  d=self.fixture();match=d['winners_bracket'][0];rows={r['roster_id']:r for r in d['week_15']};rows[match['t1']]['points']=rows[match['t2']]['points'];r=build(d,d['teams'],15);self.assertTrue(next(g for g in r['games'] if g['bracket']=='championship' and g['bracketMatchId']==1)['awardedWinner']);match['w']=None;match['l']=None
  with self.assertRaisesRegex(ValueError,'RESULT_PENDING'):build(d,d['teams'],15)
 def test_delayed_bracket_results_use_final_scores_without_mutating_source(self):
  d=self.fixture()
  for key in ('winners_bracket','losers_bracket'):
   for row in d[key]:
    if row['r']==1:row['w']=row['l']=None
  original=copy.deepcopy(d);r=build(d,d['teams'],15)
  self.assertEqual(d,original);self.assertEqual(len(r['games']),4);self.assertEqual(len(r['warnings']),4)
  for g in r['games']:
   self.assertEqual(g['winner'],g['managerA'] if g['scoreA']>g['scoreB'] else g['managerB'])
   self.assertIn('confirmation pending',g['source'])
 def test_partial_bracket_decision_still_fails_closed(self):
  d=self.fixture();d['winners_bracket'][0]['l']=None
  with self.assertRaisesRegex(ValueError,'RESULT_PENDING'):build(d,d['teams'],15)
 def test_invalid_advancement_and_duplicate_pairings_fail_closed(self):
  d=self.fixture();d['losers_bracket'][2]['t2']=d['losers_bracket'][0]['l']
  with self.assertRaises(ValueError):build(d,d['teams'],17)
  d=self.fixture();d['week_15'].append(copy.deepcopy(d['week_15'][0]))
  with self.assertRaisesRegex(ValueError,'ROSTER_COVERAGE'):build(d,d['teams'],15)
 def test_custom_score_override_is_authoritative(self):
  d=self.fixture();g=d['winners_bracket'][0];row=next(r for r in d['week_15'] if r['roster_id']==g['w']);row['custom_points']=200;r=build(d,d['teams'],15);self.assertEqual(max(r['games'][0]['scoreA'],r['games'][0]['scoreB']),200)
 def test_regular_final_can_wait_for_brackets_without_inventing_participants(self):
  d=self.fixture();d['winners_bracket']=[];r=build(d,d['teams'],14);self.assertEqual(r['status'],'AWAITING_BRACKET_CONFIRMATION');self.assertFalse(r['games']);self.assertFalse(r['brackets']['championship'])
  with self.assertRaises(ValueError):build(d,d['teams'],15)
 def test_completion_calendar_covers_postseason_and_ends_at_week17(self):
  for current,final,expected in [(15,False,14),(15,True,15),(16,False,15),(17,True,17),(18,False,17),(18,True,17)]:self.assertEqual(completed_week({'season':'2026','season_type':'regular','week':current},{'week':{'number':current},'events':[{'status':{'type':{'completed':final}}}]}),expected)
if __name__=='__main__':unittest.main()
