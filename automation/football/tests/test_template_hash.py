import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parent.parent/'website')]
from weekly_prepare import template_hash
class TemplateTests(unittest.TestCase):
 def test_snapshot_changes_are_accepted_but_design_edits_are_not(self):
  a=b'<h1>Headquarters</h1><!-- THIS-WEEK-START -->Week 13<!-- THIS-WEEK-END -->';b=a.replace(b'13',b'14');self.assertEqual(template_hash('index.html',a),template_hash('index.html',b));self.assertNotEqual(template_hash('index.html',a),template_hash('index.html',a.replace(b'Headquarters',b'Changed')))
 def test_malformed_or_duplicated_markers_stop(self):
  for text in [b'<!-- SAVED-EDITION-START -->missing end',b'<!-- SAVED-EDITION-START --><!-- SAVED-EDITION-START --><!-- SAVED-EDITION-END -->']:
   with self.assertRaises(ValueError):template_hash('recaps.html',text)
if __name__=='__main__':unittest.main()
