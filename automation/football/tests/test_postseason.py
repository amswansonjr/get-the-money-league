import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
sys.path[:0]=[str(BASE/'website'),str(BASE/'workbook')]
import postseason_export as ps
from postseason_flow import build
class BracketExportTests(unittest.TestCase):
 def fixture(self,folder,through):
  root=Path(folder);raw=root/'raw';site=root/'site';raw.mkdir();site.mkdir();d=json.loads((ROOT/'fixtures/postseason-2026.json').read_text())
  for key,value in d.items():
   if key!='teams':(raw/(key+'.json')).write_text(json.dumps(value))
  stand={'throughWeek':min(through,14),'completedThroughWeek':through,'sourceUpdatedAt':'saved fixture','sourceSha256':'fixture-sha','standings':d['teams']};(site/'standings-2026.json').write_text(json.dumps(stand));games=build(d,d['teams'],through)['games'];(site/'h2h.json').write_text(json.dumps({'games':games}));return raw,site
 def test_early_assignments_remain_pending(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.fixture(f,13);s=ps.export(raw,site,2026)['seasons']['2026'];self.assertEqual(s['bracketStatus'],'PENDING_REGULAR_SEASON_FINAL');self.assertFalse(s['brackets']['championship'])
 def test_completed_results_match_workbook_export_and_keep_old_seasons(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.fixture(f,17);(site/'postseason-data.json').write_text(json.dumps({'seasons':{'2025':{'season':2025}}}));out=ps.export(raw,site,2026);self.assertIn('2025',out['seasons']);s=out['seasons']['2026'];self.assertEqual(s['bracketStatus'],'COMPLETE');self.assertEqual(len(s['finalPlacements']),12);self.assertEqual(s['throughRegularWeek'],14)
 def test_workbook_result_disagreement_stops_export(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.fixture(f,17);p=site/'h2h.json';d=json.loads(p.read_text());d['games'][0]['scoreA']+=1;p.write_text(json.dumps(d))
   with self.assertRaisesRegex(ValueError,'WORKBOOK_EXPORT_MISMATCH'):ps.export(raw,site,2026)
 def test_final_regular_week_can_wait_for_official_brackets(self):
  with tempfile.TemporaryDirectory() as f:
   raw,site=self.fixture(f,14);(raw/'winners_bracket.json').write_text('[]');s=ps.export(raw,site,2026)['seasons']['2026'];self.assertEqual(s['bracketStatus'],'AWAITING_BRACKET_CONFIRMATION');self.assertFalse(s['brackets']['championship'])
if __name__=='__main__':unittest.main()
