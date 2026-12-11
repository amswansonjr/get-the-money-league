import importlib.util,json,tempfile,unittest,shutil
from pathlib import Path
ROOT=Path(__file__).parent/'fixtures';spec=importlib.util.spec_from_file_location('ps',Path(__file__).parent.parent/'website/postseason_export.py');ps=importlib.util.module_from_spec(spec);spec.loader.exec_module(ps)
class BracketTests(unittest.TestCase):
 def setup_fixture(self,folder,through):
  root=Path(folder);raw=root/'raw';site=root/'site';raw.mkdir();site.mkdir();stand=json.loads((ROOT/'standings-2026.json').read_text());stand['throughWeek']=through;(site/'standings-2026.json').write_text(json.dumps(stand));(raw/'league.json').write_text(json.dumps({'settings':{'playoff_week_start':15,'playoff_teams':6,'num_teams':12,'playoff_round_type':0}}))
  for name in ['winners_bracket','losers_bracket']:shutil.copy2(ROOT/(name+'.json'),raw/(name+'.json'))
  return raw,site
 def test_early_bracket_assignments_are_not_published_as_final(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.setup_fixture(f,13);d=ps.export(raw,site,2026)['seasons']['2026'];self.assertEqual(d['bracketStatus'],'PENDING_REGULAR_SEASON_FINAL');self.assertEqual(d['brackets']['championship'],[])
 def test_final_ranks_and_byes_validate_saved_official_brackets(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.setup_fixture(f,14);d=ps.export(raw,site,2026)['seasons']['2026'];self.assertEqual(d['bracketStatus'],'OFFICIAL_SAVED_BRACKET');self.assertEqual(len(d['brackets']['losers']),7);self.assertEqual(sum(m['label']=='Sacko Final' for m in d['brackets']['losers']),1);self.assertTrue(all(m['scores']==[None,None] for m in d['brackets']['championship']))
 def test_mismatched_bracket_stops_instead_of_assigning_wrong_people(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.setup_fixture(f,14);p=raw/'winners_bracket.json';d=json.loads(p.read_text());d[0]['t1']=4;p.write_text(json.dumps(d))
   with self.assertRaisesRegex(ValueError,'membership'):ps.export(raw,site,2026)
 def test_old_seasons_survive_a_new_export(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.setup_fixture(f,13);(site/'postseason-data.json').write_text(json.dumps({'schemaVersion':1,'seasons':{'2025':{'season':2025}}}));self.assertIn('2025',ps.export(raw,site,2026)['seasons'])
if __name__=='__main__':unittest.main()
