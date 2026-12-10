import importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
MODULE=Path(__file__).parent.parent/'website/playoff_export.py'
spec=importlib.util.spec_from_file_location('playoff_export',MODULE);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class PublishedHistoryTests(unittest.TestCase):
 def test_uses_pinned_commit_when_checkout_lacks_new_files(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);repo=root/'repo';repo.mkdir();site=root/'site';site.mkdir()
   def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL).decode().strip()
   git('init');(repo/'README').write_text('Older checkout');git('add','.');git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','old');old=git('rev-parse','HEAD')
   expected={'playoff-data.json':{'seasons':{'2025':{},'2026':{}}},'recap-clinch-scenarios.json':{'2026-13':{'status':'preserved'}}}
   for name,data in expected.items():(repo/name).write_text(json.dumps(data))
   git('add','.');git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','published');published=git('rev-parse','HEAD');git('checkout',old)
   self.assertFalse((repo/'playoff-data.json').exists());module.preserve_published(repo,site,published)
   for name,data in expected.items():self.assertEqual(json.loads((site/name).read_text()),data)
 def test_missing_history_stops_instead_of_silently_dropping_archives(self):
  with tempfile.TemporaryDirectory() as folder:
   with self.assertRaises(ValueError):module.preserve_published(Path(folder),Path(folder),'missing')
if __name__=='__main__':unittest.main()
