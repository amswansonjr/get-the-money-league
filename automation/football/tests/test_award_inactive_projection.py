import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'website'))
from calculated_awards import projection_total
class InactiveProjectionTests(unittest.TestCase):
 def setUp(self):
  self.row={'starters':['active','out'],'players_points':{'active':12,'out':0}}
  self.index={'active':{'stats':{'gp':1,'rec':4}},'out':{'stats':{'adp_dd_ppr':1000},'player':{'injury_status':'Out'}}}
 def test_present_out_zero_scoring_record_is_transparently_zero(self):
  notes=[];self.assertEqual(projection_total(self.row,self.index,{'rec':0.5},notes),200);self.assertEqual(notes,['out'])
 def test_absent_record_still_withheld(self):
  del self.index['out']
  with self.assertRaisesRegex(ValueError,'Missing'):projection_total(self.row,self.index,{'rec':0.5})
 def test_healthy_missing_projection_still_withheld(self):
  self.index['out']['player']['injury_status']=None
  with self.assertRaisesRegex(ValueError,'Missing'):projection_total(self.row,self.index,{'rec':0.5})
 def test_out_player_who_scored_is_not_assumed_inactive(self):
  self.row['players_points']['out']=1
  with self.assertRaisesRegex(ValueError,'Missing'):projection_total(self.row,self.index,{'rec':0.5})
 def test_partial_nonzero_projection_without_gp_still_withheld(self):
  self.index['out']['stats']['rec']=1
  with self.assertRaisesRegex(ValueError,'Missing'):projection_total(self.row,self.index,{'rec':0.5})
if __name__=='__main__':unittest.main()
